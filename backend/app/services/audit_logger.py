import asyncio
import asyncpg
import json
import time
from datetime import datetime, timezone
from typing import List, Dict, Any
from loguru import logger

class AuditLogger:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._queue = None
            cls._instance._task = None
            cls._instance.pool = None
            cls._instance._running = False
        return cls._instance

    def initialize(self, db_pool: asyncpg.Pool):
        self.pool = db_pool
        self._queue = asyncio.Queue(maxsize=5000)  # Bounded queue to prevent OOM
        self._running = True
        self._batch_size = 50
        self._flush_interval = 5.0  # Seconds
        
        # Start background writer
        self._task = asyncio.create_task(self._background_writer())
        logger.info("✅ Audit Logger initialized (Async Batch Writer)")

    async def log(self, log_entry: Dict[str, Any]):
        """Non-blocking log submission. Raises if queue full."""
        if not self._running:
            return
        try:
            self._queue.put_nowait(log_entry)
        except asyncio.QueueFull:
            logger.warning("⚠️ Audit log queue full. Dropping oldest log.")
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(log_entry)
            except asyncio.QueueEmpty:
                pass

    async def _background_writer(self):
        """Continuous loop: wait for items, batch insert."""
        while self._running:
            try:
                batch = []
                # Wait for first item
                try:
                    # Use wait_for to allow checking self._running periodically if queue is empty
                    first = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                    batch.append(first)
                except asyncio.TimeoutError:
                    continue
                
                # Pull remaining available items up to batch_size
                for _ in range(self._batch_size - 1):
                    try:
                        item = self._queue.get_nowait()
                        batch.append(item)
                    except asyncio.QueueEmpty:
                        break
                
                if batch:
                    await self._insert_batch(batch)
                
            except Exception as e:
                logger.error(f"❌ Audit Writer Error: {e}")
            finally:
                # Small yield to prevent CPU hogging
                await asyncio.sleep(0.1)

    async def _insert_batch(self, batch: List[Dict[str, Any]]):
        """Bulk insert using asyncpg.copy_records_to_table for max speed."""
        if not self.pool:
            return

        async with self.pool.acquire() as conn:
            try:
                # Prepare data for copy_records
                records = [
                    (
                        e.get("api_key_id"),
                        e.get("tenant", "unknown"),
                        e.get("template", "generic"),
                        e.get("direction", "input"),
                        e.get("action", "allow"),
                        e.get("risk_score", 0.0),
                        json.dumps(e.get("violations", [])),
                        e.get("redacted_text", ""),
                        e.get("latency_ms", 0.0),
                        datetime.now(timezone.utc)
                    )
                    for e in batch
                ]
                
                # Ultra-fast bulk insert
                await conn.copy_records_to_table(
                    'guardrail_logs',
                    records=records,
                    columns=['api_key_id', 'tenant', 'template', 'direction', 'action', 'risk_score', 'violations', 'redacted_text', 'latency_ms', 'created_at']
                )
                logger.debug(f"📝 Flushed {len(records)} audit logs to DB")
                
            except Exception as e:
                logger.error(f"❌ DB Batch Insert failed: {e}")

    async def shutdown(self):
        """Graceful shutdown: flush remaining items."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        # Flush remaining
        remaining = []
        while not self._queue.empty():
            remaining.append(self._queue.get_nowait())
        if remaining:
            logger.info(f"💾 Flushing final {len(remaining)} audit logs...")
            await self._insert_batch(remaining)
        logger.info("🛑 Audit Logger shut down. Final batch flushed.")
