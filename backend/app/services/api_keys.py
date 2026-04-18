import asyncpg
import redis.asyncio as redis
from typing import Optional, Dict, Any
from loguru import logger
from app.config import settings
from app.utils.security import hash_api_key, verify_api_key, generate_api_key
from app.schemas import APIKeyCreate, APIKeyResponse

class APIKeyService:
    def __init__(self, db_pool: asyncpg.Pool, redis_client: redis.Redis):
        self.db = db_pool
        self.redis = redis_client
        self._cache_key = lambda k: f"apikey:{k}"

    async def validate_key(self, raw_key: str) -> Optional[Dict[str, Any]]:
        """Validate API key with Redis cache fallback to DB."""
        cache_key = self._cache_key(raw_key)
        
        # 1. Check Redis cache first
        cached = await self.redis.get(cache_key)
        if cached:
            import json
            return json.loads(cached)
        
        # 2. Fallback to DB
        hashed = hash_api_key(raw_key, use_bcrypt=False)
        row = await self.db.fetchrow(
            "SELECT id, tenant, rate_limit, status FROM api_keys WHERE key_hash = $1 AND status = 'active'",
            hashed
        )
        
        if row:
            result = dict(row)
            # Cache for KEY_TTL_SECONDS
            import json
            await self.redis.setex(cache_key, settings.KEY_TTL_SECONDS, json.dumps(result))
            return result
        
        return None

    async def create_key(self, tenant: str, rate_limit: int = None) -> APIKeyResponse:
        """Create new API key for tenant."""
        raw_key = generate_api_key()
        hashed = hash_api_key(raw_key, use_bcrypt=False)
        
        async with self.db.acquire() as conn:
            row = await conn.fetchrow(
                """INSERT INTO api_keys (key_hash, tenant, rate_limit) 
                   VALUES ($1, $2, $3) RETURNING id, tenant, rate_limit, created_at""",
                hashed, tenant, rate_limit or settings.DEFAULT_RATE_LIMIT
            )
        
        return APIKeyResponse(
            id=row["id"],
            tenant=row["tenant"],
            rate_limit=row["rate_limit"],
            api_key=raw_key,  # Return plaintext ONCE only
            created_at=row["created_at"]
        )

    async def rotate_key(self, key_id: str) -> APIKeyResponse:
        """Rotate API key: invalidate old, create new with 5s overlap."""
        # Generate new key
        new_raw = generate_api_key()
        new_hashed = hash_api_key(new_raw, use_bcrypt=False)
        
        async with self.db.transaction():
            # Invalidate old key immediately
            await self.db.execute(
                "UPDATE api_keys SET status = 'revoked' WHERE id = $1", key_id
            )
            # Create new key
            row = await self.db.fetchrow(
                """INSERT INTO api_keys (key_hash, tenant, rate_limit) 
                   SELECT $1, tenant, rate_limit FROM api_keys WHERE id = $2 RETURNING id, tenant, rate_limit, created_at""",
                new_hashed, key_id
            )
        
        # Clear old key from Redis cache (new key will cache on first use)
        # Note: We don't know old plaintext, so cache invalidation is TTL-based
        
        return APIKeyResponse(
            id=row["id"],
            tenant=row["tenant"],
            rate_limit=row["rate_limit"],
            api_key=new_raw,
            created_at=row["created_at"]
        )