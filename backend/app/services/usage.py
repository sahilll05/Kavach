import asyncpg
import time
from collections import defaultdict
from loguru import logger
from app.config import settings

class UsageTracker:
    def __init__(self, db_pool: asyncpg.Pool):
        self.db = db_pool
        self._buffer = defaultdict(list)
        self._last_flush = time.time()

    async def record_request(self, api_key_id: str, template: str, action: str, latency_ms: float, violations: list):
        """Buffer usage record for batch insert."""
        self._buffer[api_key_id].append({
            "template": template,
            "action": action,
            "latency_ms": latency_ms,
            "violations_count": len(violations),
            "timestamp": time.time()
        })
        
        # Flush if buffer full or interval elapsed
        if len(self._buffer) >= 100 or time.time() - self._last_flush > settings.USAGE_FLUSH_INTERVAL_SEC:
            await self._flush()

    async def _flush(self):
        """Batch insert buffered usage records."""
        if not self._buffer:
            return
            
        async with self.db.acquire() as conn:
            for api_key_id, records in self._buffer.items():
                await conn.executemany(
                    """INSERT INTO usage_records (api_key_id, template, action, latency_ms, violations_count, recorded_at)
                       VALUES ($1, $2, $3, $4, $5, to_timestamp($6))""",
                    [(api_key_id, r["template"], r["action"], r["latency_ms"], r["violations_count"], r["timestamp"]) for r in records]
                )
        
        self._buffer.clear()
        self._last_flush = time.time()
        logger.debug(f"✅ Flushed {sum(len(v) for v in self._buffer.values())} usage records")

    async def get_usage(self, api_key_id: str, hours: int = 24) -> dict:
        """Get usage stats for tenant dashboard."""
        async with self.db.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT 
                       count(*) as total_requests,
                       count(*) filter (where action = 'block') as blocked_requests,
                       avg(latency_ms) as avg_latency_ms,
                       max(recorded_at) as last_request
                   FROM usage_records 
                   WHERE api_key_id = $1 AND recorded_at >= NOW() - INTERVAL '1 hour' * $2""",
                api_key_id, hours
            )
        return dict(row) if row else {}