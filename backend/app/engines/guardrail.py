import asyncio
import time
from typing import Dict, Any
from presidio_analyzer import AnalyzerEngine
from app.models.registry import ModelRegistry
from app.detectors.ctf_hack import detect_ctf_hack
from app.aggregators.scoring import aggregate_results
from app.services.template_manager import TemplateManager
from app.services.audit_logger import AuditLogger
from app.schemas import GuardResponse
from loguru import logger

# Global logger instance
audit_logger = AuditLogger()

pii_analyzer = AnalyzerEngine()

async def evaluate_guardrails(text: str, template_name: str, api_key_id: str = None, tenant: str = "anonymous") -> GuardResponse:
    start = time.perf_counter()
    registry = ModelRegistry()
    
    # Parallel async execution
    tox_task = registry.engines["text"].predict_all(text)
    ctf_task = detect_ctf_hack(text, registry)
    pii_task = asyncio.to_thread(pii_analyzer.analyze, text=text, language="en")
    
    results = await asyncio.gather(tox_task, ctf_task, pii_task, return_exceptions=True)
    
    # Graceful fallback on failure
    if isinstance(results[0], Exception): results[0] = {"toxicity": 0.0, "injection": 0.0, "hack_ctf": 0.0}
    if isinstance(results[1], Exception): results[1] = {"score": 0.0, "matched": []}
    if isinstance(results[2], Exception): results[2] = []
    
    # Extract PII spans with high confidence
    pii_entities = results[2]
    pii_spans = [(e.start, e.end) for e in pii_entities if getattr(e, 'score', 0) > 0.7]
    
    raw_results = {
        "toxicity": {"score": results[0].get("toxicity", 0.0)},
        "injection": {"score": results[0].get("injection", 0.0)},
        "ctf_hack": results[1],
        "pii": {"score": 1.0 if pii_entities else 0.0, "spans": pii_spans, "matched": [e.entity_type for e in pii_entities]}
    }
    
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    template_mgr = TemplateManager()
    template_cfg = template_mgr.to_dict(template_name)
    
    response = aggregate_results(text, template_cfg, raw_results, latency_ms)
    
    # Fire-and-forget logging
    log_entry = {
        "api_key_id": api_key_id,
        "tenant": tenant,
        "template": template_name,
        "action": response.action,
        "risk_score": response.risk_score,
        "violations": [v.dict() for v in response.violations],
        "latency_ms": response.latency_ms,
        "redacted_text": response.redacted_text[:100]  # Truncate for storage efficiency
    }
    await audit_logger.log(log_entry)
    
    return response
