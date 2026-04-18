-- 1. Main Partitioned Table
CREATE TABLE IF NOT EXISTS guardrail_logs (
    id BIGSERIAL,
    api_key_id UUID,
    tenant VARCHAR(50),
    template VARCHAR(20),
    direction VARCHAR(10),
    action VARCHAR(10),
    risk_score FLOAT,
    violations JSONB,
    redacted_text TEXT,
    latency_ms FLOAT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, created_at) -- Partition key must be part of PK
) PARTITION BY RANGE (created_at);

-- 2. Partitions (Create manually for current/next month)
-- April 2026
CREATE TABLE IF NOT EXISTS guardrail_logs_2026_04 PARTITION OF guardrail_logs
    FOR VALUES FROM ('2026-04-01') TO ('2026-05-01');
-- May 2026
CREATE TABLE IF NOT EXISTS guardrail_logs_2026_05 PARTITION OF guardrail_logs
    FOR VALUES FROM ('2026-05-01') TO ('2026-06-01');

-- 3. Default Partition (Catch-all for unpartitioned data)
CREATE TABLE IF NOT EXISTS guardrail_logs_default PARTITION OF guardrail_logs DEFAULT;

-- 4. Indexes
CREATE INDEX IF NOT EXISTS idx_logs_created_at ON guardrail_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_logs_action ON guardrail_logs(action);
CREATE INDEX IF NOT EXISTS idx_logs_tenant ON guardrail_logs(tenant);

-- 5. GIN Index for JSONB Violations Search
CREATE INDEX IF NOT EXISTS idx_violations_gin ON guardrail_logs USING GIN (violations);
