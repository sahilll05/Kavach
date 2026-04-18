from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.schemas import TaskResponse, TaskStatus, GuardResponse
from app.config import settings
from app.workers.media_processor import MediaProcessor
from app.dependencies import get_redis
from loguru import logger
import json
import time

router = APIRouter(prefix="/v1/tasks", tags=["Async Tasks"])

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    redis_client = None
    try:
        async for r in get_redis():
            redis_client = r
            break
        if not redis_client:
            raise HTTPException(503, "Redis unavailable")
        
        data = await redis_client.hgetall(f"task:{task_id}")
        if not data:
            raise HTTPException(404, "Task not found or expired")
        
        # Parse stored values
        status = TaskStatus(data.get(b"status", b"unknown").decode())
        result_json = data.get(b"result")
        error = data.get(b"error", b"").decode() if data.get(b"error") else None
        
        response = TaskResponse(
            task_id=task_id,
            status=status,
            message="Processing" if status == TaskStatus.PROCESSING else "Completed" if status == TaskStatus.COMPLETED else "Failed",
            result=GuardResponse.model_validate_json(result_json) if result_json and status == TaskStatus.COMPLETED else None,
            error=error if status == TaskStatus.FAILED else None,
            created_at=float(data.get(b"created_at", 0)),
            completed_at=float(data.get(b"completed_at", 0))
        )
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Task fetch failed: {e}")
        raise HTTPException(500, "Internal server error")