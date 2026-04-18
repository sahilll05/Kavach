from fastapi import APIRouter, HTTPException, BackgroundTasks, Request, File, UploadFile, Form
import base64
from typing import Union
from app.schemas import GuardRequest, GuardResponse, TaskResponse, TaskStatus
from app.config import settings
from app.engines.guardrail import evaluate_guardrails
from app.engines.image_guardrail import evaluate_image_guardrails
from app.utils.validators import decode_base64_image
from app.utils.media_validators import decode_base64_media, quick_duration_check
from app.workers.media_processor import MediaProcessor
from app.dependencies import get_redis
from loguru import logger
import uuid
import time

router = APIRouter(prefix="/v1/guard", tags=["Guardrails"])

@router.post("", response_model=Union[GuardResponse, TaskResponse])
async def evaluate_guard(
    request: GuardRequest, 
    background_tasks: BackgroundTasks,
    fastapi_request: Request
):
    api_key_id = getattr(fastapi_request.state, "api_key_id", None)
    tenant = getattr(fastapi_request.state, "tenant", "anonymous")
    
    try:
        # TEXT & IMAGE: Sync path (Phases 3-4)
        if request.modality in ["text", "image"]:
            if request.modality == "text":
                if len(request.text) > settings.MAX_TEXT_LENGTH:
                    raise HTTPException(400, f"Text exceeds max length")
                return await evaluate_guardrails(request.text, request.template, api_key_id, tenant)
            elif request.modality == "image":
                img_bytes = decode_base64_image(request.image_base64)
                return await evaluate_image_guardrails(img_bytes, request.template, api_key_id, tenant)
        
        # AUDIO & VIDEO: Async path (Phase 5)
        elif request.modality in ["audio", "video"]:
            redis_client = None
            async for r in get_redis():
                redis_client = r
                break
            if not redis_client:
                raise HTTPException(503, "Redis unavailable for async processing")
            
            # Validate & decode
            media_bytes = decode_base64_media(
                request.audio_base64 if request.modality == "audio" else request.video_base64,
                request.modality
            )
            if not quick_duration_check(media_bytes, request.modality):
                raise HTTPException(400, f"{request.modality} exceeds duration limit")
            
            # Create task
            task_id = str(uuid.uuid4())
            created_at = time.time()
            
            # Store initial task state
            await redis_client.hset(f"task:{task_id}", mapping={
                "status": TaskStatus.QUEUED.value,
                "created_at": created_at,
                "modality": request.modality,
                "template": request.template
            })
            await redis_client.expire(f"task:{task_id}", settings.TASK_TTL_SECONDS)
            
            # Queue background processing
            processor = MediaProcessor(redis_client)
            if request.modality == "audio":
                background_tasks.add_task(processor.process_audio, task_id, media_bytes, request.template)
            else:
                background_tasks.add_task(processor.process_video, task_id, media_bytes, request.template)
            
            # Return immediate task_id
            return TaskResponse(
                task_id=task_id,
                status=TaskStatus.QUEUED,
                message=f"{request.modality} queued for async processing. Poll /v1/tasks/{task_id}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Guardrail pipeline failed: {e}")
        return GuardResponse(
            allowed=True, risk_score=0.0, action="allow", violations=[],
            redacted_text="error_fallback", latency_ms=0.0, template_applied=request.template
        )

@router.post("/upload", response_model=Union[GuardResponse, TaskResponse], tags=["Testing"])
async def evaluate_guard_upload(
    background_tasks: BackgroundTasks,
    fastapi_request: Request,
    modality: str = Form(..., description="text, image, audio, or video"),
    text: str = Form(None, description="Text to analyze (if modality=text)"),
    template: str = Form("generic", description="Template to apply"),
    direction: str = Form("input", description="input or output"),
    file: Union[UploadFile, str, None] = File(None, description="Upload image, audio, or video file here")
):
    """
    🛠️ **Convenience Endpoint for Swagger UI Testing** 🛠️
    Allows you to test the guardrail by uploading an actual file instead of pasting a massive base64 string.
    """
    request_data = {
        "modality": modality,
        "template": template,
        "direction": direction,
    }
    if text:
        request_data["text"] = text
        
    if file:
        file_bytes = await file.read()
        base64_data = base64.b64encode(file_bytes).decode('utf-8')
        
        if modality == "image":
            request_data["image_base64"] = base64_data
        elif modality == "audio":
            request_data["audio_base64"] = base64_data
        elif modality == "video":
            request_data["video_base64"] = base64_data

    # Construct the original schema and pass it to the main logic
    try:
        guard_req = GuardRequest(**request_data)
        return await evaluate_guard(guard_req, background_tasks, fastapi_request)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))