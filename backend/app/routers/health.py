from fastapi import APIRouter
from app.schemas import HealthResponse
from app.models.registry import ModelRegistry
from app.dependencies import get_redis, get_db
from loguru import logger
import time

router = APIRouter()
START_TIME = time.time()

@router.get("/health", response_model=HealthResponse)
async def health_check():
    registry = ModelRegistry()
    redis_conn = None
    db_conn = None

    try:
        async for r in get_redis():
            redis_conn = r
            break
    except Exception:
        pass

    try:
        async for d in get_db():
            db_conn = d
            break
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if registry.is_ready() else "initializing",
        uptime_seconds=round(time.time() - START_TIME, 2),
        models=registry.get_status(),
        redis_connected=redis_conn is not None,
        db_connected=db_conn is not None
    )
