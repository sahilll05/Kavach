from fastapi import APIRouter, Depends, HTTPException, Request
from app.schemas import APIKeyCreate, APIKeyResponse, UsageResponse
from app.services.api_keys import APIKeyService
from app.services.usage import UsageTracker
from app.middleware.auth import require_api_key, get_api_key_service
from app.dependencies import get_db_pool, get_redis_client
from loguru import logger

router = APIRouter(prefix="/v1/auth", tags=["Authentication"])

@router.post("/keys", response_model=APIKeyResponse)
async def create_api_key(
    payload: APIKeyCreate,
    key_service: APIKeyService = Depends(get_api_key_service)
):
    """Create new API key for tenant (admin-only in production)."""
    # Hackathon: skip admin check; production: add OAuth2/JWT dependency
    return await key_service.create_key(payload.tenant, payload.rate_limit)

@router.post("/keys/rotate", response_model=APIKeyResponse)
async def rotate_api_key(
    request: Request,
    key_service: APIKeyService = Depends(get_api_key_service),
    _ = Depends(require_api_key)  # Require valid key to rotate
):
    """Rotate current API key. Returns new key (old invalidated)."""
    api_key_id = request.state.api_key_id
    return await key_service.rotate_key(api_key_id)

@router.get("/usage", response_model=UsageResponse)
async def get_usage(
    request: Request,
    hours: int = 24,
    usage_tracker: UsageTracker = Depends(lambda: UsageTracker(get_db_pool())),
    _ = Depends(require_api_key)
):
    """Get usage stats for authenticated tenant."""
    stats = await usage_tracker.get_usage(request.state.api_key_id, hours)
    return UsageResponse(
        tenant=request.state.tenant,
        period_hours=hours,
        **stats
    )