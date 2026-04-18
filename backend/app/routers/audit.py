from fastapi import APIRouter, Depends, Query, HTTPException
from app.dependencies import get_db_pool
import asyncpg
import json
from typing import List, Optional
from loguru import logger

router = APIRouter(prefix="/v1/audit", tags=["Audit & Compliance"])

@router.get("/search")
async def search_logs(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    action: Optional[str] = Query(None, description="Filter by action: allow/warn/block"),
    template: Optional[str] = Query(None, description="Filter by template"),
    start_date: Optional[str] = Query(None, description="ISO8601 start"),
    end_date: Optional[str] = Query(None, description="ISO8601 end"),
    violation_type: Optional[str] = Query(None, description="Search JSONB violations key"),
    pool: asyncpg.Pool = Depends(get_db_pool)
):
    """Search audit logs with pagination and filtering."""
    
    if not pool:
        raise HTTPException(503, "Database unavailable")

    # Dynamic WHERE clause construction
    conditions = []
    params = []
    param_idx = 1

    if action:
        conditions.append(f"action = ${param_idx}")
        params.append(action)
        param_idx += 1
    if template:
        conditions.append(f"template = ${param_idx}")
        params.append(template)
        param_idx += 1
    if start_date:
        conditions.append(f"created_at >= ${param_idx}")
        params.append(start_date)
        param_idx += 1
    if end_date:
        conditions.append(f"created_at <= ${param_idx}")
        params.append(end_date)
        param_idx += 1
    if violation_type:
        # JSONB contains operator: @> '[{"type": "..."}]'
        # Note: postgres expects a JSON string or literal
        conditions.append(f"violations @> ${param_idx}")
        params.append(json.dumps([{"type": violation_type}]))
        param_idx += 1

    where_clause = " AND ".join(conditions) if conditions else "TRUE"
    
    query = f"""
        SELECT id, api_key_id, tenant, template, action, risk_score, 
               violations, redacted_text, latency_ms, created_at
        FROM guardrail_logs 
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT ${param_idx} OFFSET ${param_idx + 1}
    """
    params.extend([limit, offset])

    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            
            # Convert Record to Dict
            results = [dict(row) for row in rows]
            
            # Total count for pagination (approximate via separate query)
            count_query = f"SELECT COUNT(*) FROM guardrail_logs WHERE {where_clause}"
            total = await conn.fetchval(count_query, *params[:-2])
            
            return {
                "total": total,
                "limit": limit,
                "offset": offset,
                "logs": results
            }
    except Exception as e:
        logger.error(f"❌ Audit search failed: {e}")
        raise HTTPException(500, f"Audit search failed: {str(e)}")
