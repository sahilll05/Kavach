from typing import Dict, Any, List
from app.schemas import GuardResponse, Violation
from app.utils.redactor import apply_redaction
from loguru import logger

def aggregate_results(text: str, template_cfg: dict, raw_results: dict, latency_ms: float) -> GuardResponse:
    weights = template_cfg.get("weights", {})
    thresholds = template_cfg.get("thresholds", {"allow": 0.3, "warn": 0.6, "block": 0.8})
    
    violations = []
    weighted_sum = 0.0
    total_weight = 0.0
    pii_spans = []
    max_individual_score = 0.0

    for guard_name, result in raw_results.items():
        if isinstance(result, Exception) or not result:
            continue
            
        weight = weights.get(guard_name, 0.2)
        score = result.get("score", 0.0)
        weighted_sum += score * weight
        total_weight += weight
        max_individual_score = max(max_individual_score, score)
        
        if score > 0.35:  # Only log meaningful violations
            matched = result.get("matched", [])
            violations.append(Violation(
                type=guard_name,
                score=round(score, 3),
                matched_pattern=matched[0] if isinstance(matched, list) and matched else None
            ))
            if result.get("spans"):
                pii_spans.extend(result["spans"])

    avg_score = (weighted_sum / total_weight) if total_weight > 0 else 0.0
    risk_score = max(avg_score, max_individual_score)
    
    if risk_score >= thresholds["block"]:
        action, allowed = "block", False
    elif risk_score >= thresholds["warn"]:
        action, allowed = "warn", True
    else:
        action, allowed = "allow", True

    redacted_text = apply_redaction(text, pii_spans, {k: raw_results[k] for k in raw_results if isinstance(raw_results.get(k), dict)})

    return GuardResponse(
        allowed=allowed,
        risk_score=round(risk_score, 3),
        action=action,
        violations=violations,
        redacted_text=redacted_text,
        latency_ms=latency_ms,
        template_applied=template_cfg.get("name", "generic")
    )
