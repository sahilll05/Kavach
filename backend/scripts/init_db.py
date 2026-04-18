import asyncio
import asyncpg
from app.config import settings
from loguru import logger

async def init_tables():
    logger.info(f"Connecting to database...")
    db_url = settings.DB_URL.replace("+asyncpg", "")
    
    try:
        conn = await asyncpg.connect(db_url)
        logger.info("✅ Connected to PostgreSQL")
        
        logger.info("Creating tables if they do not exist...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                key_hash VARCHAR(64) UNIQUE NOT NULL,
                tenant VARCHAR(50) NOT NULL,
                rate_limit INT DEFAULT 100,
                status VARCHAR(10) DEFAULT 'active',
                created_at TIMESTAMPTZ DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS usage_records (
                id BIGSERIAL PRIMARY KEY,
                api_key_id UUID REFERENCES api_keys(id) ON DELETE CASCADE,
                template VARCHAR(20),
                action VARCHAR(10),
                latency_ms FLOAT,
                violations_count INT,
                recorded_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)
        logger.info("✅ Database tables successfully created!")
        await conn.close()
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize database tables: {e}")

if __name__ == "__main__":
    asyncio.run(init_tables())
