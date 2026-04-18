import asyncpg
import redis.asyncio as redis
from typing import AsyncGenerator
from app.config import settings
from loguru import logger

_db_pool = None
_redis_client = None

async def init_db_pool():
    global _db_pool
    if _db_pool is None:
        _db_pool = await asyncpg.create_pool(
            settings.DB_URL,
            min_size=2,
            max_size=10,
            command_timeout=30
        )
        logger.info("✅ PostgreSQL pool initialized")
    return _db_pool

async def init_redis():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        await _redis_client.ping()
        logger.info("✅ Redis client initialized")
    return _redis_client

async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    client = await init_redis()
    yield client

async def get_db() -> AsyncGenerator[asyncpg.Pool, None]:
    pool = await init_db_pool()
    yield pool

async def get_db_pool() -> AsyncGenerator[asyncpg.Pool, None]:
    pool = await init_db_pool()
    yield pool

async def get_redis_client() -> AsyncGenerator[redis.Redis, None]:
    client = await init_redis()
    yield client