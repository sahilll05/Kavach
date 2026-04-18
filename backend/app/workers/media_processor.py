import asyncio
import time
import json
import uuid
import tempfile
import os
from typing import Dict, Any, Optional
from loguru import logger
import redis.asyncio as redis
from app.models.registry import ModelRegistry
from app.engines.guardrail import evaluate_guardrails
from app.engines.image_guardrail import evaluate_image_guardrails
from app.schemas import GuardResponse, TaskStatus
from app.config import settings

class MediaProcessor:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.registry = ModelRegistry()

    async def process_audio(self, task_id: str, audio_bytes: bytes, template: str):
        await self._update_task(task_id, TaskStatus.PROCESSING)
        start = time.perf_counter()
        
        try:
            # 1. Write to temp file for faster-whisper
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name
            
            # 2. Transcribe via faster-whisper (CPU, int8)
            transcript = await asyncio.to_thread(
                self.registry.engines["audio"].transcribe, audio_bytes
            )
            
            # 3. Run text guardrails on transcript
            if transcript.strip():
                result = await evaluate_guardrails(transcript, template)
            else:
                result = GuardResponse(
                    allowed=True, risk_score=0.0, action="allow",
                    violations=[], redacted_text="", latency_ms=0.0, template_applied=template
                )
            
            # 4. Store result in Redis with TTL
            await self._complete_task(task_id, result, time.perf_counter() - start)
            
        except Exception as e:
            logger.error(f"❌ Audio processing failed: {e}")
            await self._fail_task(task_id, str(e))
        finally:
            if 'tmp_path' in locals() and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    async def process_video(self, task_id: str, video_bytes: bytes, template: str):
        await self._update_task(task_id, TaskStatus.PROCESSING)
        start = time.perf_counter()
        
        try:
            import cv2
            import numpy as np
            
            # 1. Write video to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                tmp.write(video_bytes)
                video_path = tmp.name
            
            # 2. Extract first frame + audio track (simplified for hackathon)
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                raise ValueError("Failed to extract video frame")
            
            # Encode frame to JPEG bytes for image pipeline
            _, img_bytes = cv2.imencode('.jpg', frame)
            img_bytes = img_bytes.tobytes()
            
            # 3. Run image guardrails on first frame
            image_result = await evaluate_image_guardrails(img_bytes, template)
            
            # 4. Extract audio via ffmpeg (hackathon: skip if complex)
            # For demo: assume video has no audio or skip audio analysis
            # Production: use `ffmpeg-python` to extract audio → run audio pipeline
            
            # 5. Aggregate: use image result as primary (video = image + optional audio)
            await self._complete_task(task_id, image_result, time.perf_counter() - start)
            
        except Exception as e:
            logger.error(f"❌ Video processing failed: {e}")
            await self._fail_task(task_id, str(e))
        finally:
            if 'video_path' in locals() and os.path.exists(video_path):
                os.unlink(video_path)

    async def _update_task(self, task_id: str, status: TaskStatus, **extra):
        data = {"status": status.value, "updated_at": time.time()}
        data.update(extra)
        await self.redis.hset(f"task:{task_id}", mapping={k: json.dumps(v) if isinstance(v, (dict,list)) else str(v) for k,v in data.items()})
        await self.redis.expire(f"task:{task_id}", settings.TASK_TTL_SECONDS)

    async def _complete_task(self, task_id: str, result: GuardResponse, duration_sec: float):
        await self.redis.hset(f"task:{task_id}", mapping={
            "status": TaskStatus.COMPLETED.value,
            "result": result.model_dump_json(),
            "completed_at": time.time(),
            "processing_time_sec": round(duration_sec, 2)
        })
        await self.redis.expire(f"task:{task_id}", settings.TASK_TTL_SECONDS)

    async def _fail_task(self, task_id: str, error: str):
        await self.redis.hset(f"task:{task_id}", mapping={
            "status": TaskStatus.FAILED.value,
            "error": error,
            "completed_at": time.time()
        })
        await self.redis.expire(f"task:{task_id}", settings.TASK_TTL_SECONDS)