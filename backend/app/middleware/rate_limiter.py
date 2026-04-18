from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import redis.asyncio as redis
from app.config import settings
from loguru import logger

def get_rate_limit_key(request) -> str:
    """Use API key as rate limit key if present, fallback to IP."""
    api_key = request.headers.get("X-AEGIS-KEY")
    if api_key:
        return f"key:{api_key}"
    return get_remote_address(request)

def create_rate_limiter(redis_url: str) -> Limiter:
    """Create slowapi Limiter with Redis backend."""
    
    # Custom Redis adapter for async slowapi
    class AsyncRedisAdapter:
        def __init__(self, url: str):
            self.url = url
            self._client = None
        
        async def get_client(self):
            if self._client is None:
                self._client = redis.from_url(self.url, decode_responses=True)
            return self._client
        
        async def incr(self, key: str, expiry: int):
            client = await self.get_client()
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, expiry)
            results = await pipe.execute()
            return results[0]
        
        async def get(self, key: str):
            client = await self.get_client()
            return await client.get(key)
    
    limiter = Limiter(
        key_func=get_rate_limit_key,
        default_limits=[f"{settings.DEFAULT_RATE_LIMIT}/minute"],
        storage_uri=redis_url,  # slowapi accepts redis:// URLs directly
        strategy="fixed-window",  # simpler than token-bucket for hackathon
        retry_after="http-date"  # RFC-compliant Retry-After header
    )
    
    # Filter moved to key_func logic for better compatibility with slowapi 0.1.9
    
    return limiter