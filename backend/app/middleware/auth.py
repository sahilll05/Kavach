from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader
from app.services.api_keys import APIKeyService
from app.dependencies import get_db_pool, get_redis_client
from app.config import settings
from loguru import logger

API_KEY_HEADER = APIKeyHeader(name="X-AEGIS-KEY", auto_error=False)

DEV_KEY = "dev-key"
DEV_KEY_INFO = {"id": "dev-00000000-0000-0000-0000-000000000000", "tenant": "dev", "rate_limit": 1000}

async def get_api_key_service(
    db_pool = Depends(get_db_pool),
    redis_client = Depends(get_redis_client)
) -> APIKeyService:
    return APIKeyService(db_pool, redis_client)

async def require_api_key(
    request: Request,
    key_service: APIKeyService = Depends(get_api_key_service),
    api_key: str = Depends(API_KEY_HEADER)
) -> dict:
    """Validate API key and inject tenant context."""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-AEGIS-KEY header",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # DEV-ONLY bypass: allows 'dev-key' when DEBUG=true
    if settings.DEBUG and api_key == DEV_KEY:
        logger.debug("🔓 Dev key bypass active")
        request.state.tenant = DEV_KEY_INFO["tenant"]
        request.state.rate_limit = DEV_KEY_INFO["rate_limit"]
        request.state.api_key_id = DEV_KEY_INFO["id"]
        return DEV_KEY_INFO
    
    key_info = await key_service.validate_key(api_key)
    if not key_info:
        logger.warning(f"❌ Invalid API key attempt from {request.client.host}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or revoked API key",
        )
    
    # Inject tenant into request state for downstream use
    request.state.tenant = key_info["tenant"]
    request.state.rate_limit = key_info["rate_limit"]
    request.state.api_key_id = key_info["id"]
    
    return key_info