import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from app.config import settings
from app.utils.logger import setup_logger
from app.models.registry import ModelRegistry
from app.routers import health, guard, auth, templates, audit
from loguru import logger
from app.middleware.auth import require_api_key, API_KEY_HEADER
from app.middleware.rate_limiter import create_rate_limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from app.services.template_manager import TemplateManager
from app.services.audit_logger import AuditLogger
from app.dependencies import init_db_pool, init_redis


# Init logging
setup_logger(level=settings.LOG_LEVEL, is_prod=not settings.DEBUG)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting AegisGuard API...")
    
    # Init DB/Redis
    pool = await init_db_pool()
    await init_redis()
    
    # Init Logger
    audit_logger = AuditLogger()
    audit_logger.initialize(pool)
    
    # Registry & Manager
    registry = ModelRegistry()
    registry.initialize(settings.MODEL_CACHE_DIR)
    TemplateManager().initialize(settings.TEMPLATE_DIR)
    
    logger.info("✅ Startup complete.")
    yield
    
    # Shutdown
    await audit_logger.shutdown()
    if pool:
        await pool.close()
    logger.info("🛑 Shutting down AegisGuard API...")

app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

# Setup rate limiter
limiter = create_rate_limiter(settings.REDIS_URL)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics
Instrumentator().instrument(app).expose(app, endpoint="/metrics")

# Apply auth to guard routes
guard.router.dependencies.append(Depends(require_api_key))

# Routers
app.include_router(health.router, prefix="/v1", tags=["System"])
app.include_router(auth.router)
app.include_router(guard.router)
app.include_router(templates.router)
app.include_router(audit.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
