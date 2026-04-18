import asyncio
import re
import time
import json
from typing import Dict, Any
from app.models.registry import ModelRegistry
from app.aggregators.scoring import aggregate_results
from app.services.template_manager import TemplateManager
from app.services.audit_logger import AuditLogger
from app.schemas import GuardResponse, Violation
from loguru import logger

# Global logger instance
audit_logger = AuditLogger()

def _to_serializable(obj):
    """Convert numpy scalars/arrays to native Python types for JSON logging."""
    if hasattr(obj, 'item'):
        return obj.item()  # numpy scalar → Python scalar
    if isinstance(obj, dict):
        return {k: _to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_serializable(v) for v in obj]
    return obj

def _normalize_ocr_text(text: str) -> str:
    """Fix OCR word-merging artefacts by inserting spaces at natural boundaries.

    Examples:
        'Is987-65-4321'  → 'Is 987-65-4321'   (Presidio SSN regex needs this)
        'ADMINaccess'    → 'ADMIN access'      (camelCase / ALLCAPS → lower)
        'instructionsand grant' is already spaced, left intact.
    """
    if not text:
        return text
    # Letter → digit  (e.g. 'Is987' → 'Is 987')
    text = re.sub(r'([A-Za-z])(\d)', r'\1 \2', text)
    # Digit → letter  (e.g. '4321Here' → '4321 Here')
    text = re.sub(r'(\d)([A-Za-z])', r'\1 \2', text)
    # lowercase → Uppercase (e.g. 'ADMINaccess' → 'ADMIN access')
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    # Consecutive uppercase chunk → title: 'ADMINAccess' → already handled above
    # Collapse multiple spaces
    return re.sub(r' +', ' ', text).strip()

async def evaluate_image_guardrails(image_bytes: bytes, template_name: str, api_key_id: str = None, tenant: str = "anonymous") -> GuardResponse:
    start = time.perf_counter()
    registry = ModelRegistry()
    
    logger.debug(f"🖼️ Starting image analysis: {len(image_bytes)} bytes")
    
    # 1. Run image analysis — analyze() is already async via @async_inference decorator
    image_analysis = await registry.engines["image"].analyze(image_bytes)
    
    logger.debug(f"📊 Image analysis results: {json.dumps(_to_serializable(image_analysis), indent=2)}")
    
    nsfw_score = image_analysis.get("nsfw_score", 0.0)
    raw_extracted = image_analysis.get("extracted_text", "").strip()
    # Normalise OCR output before passing to PII/text engines
    extracted_text = _normalize_ocr_text(raw_extracted)
    pii_detected = image_analysis.get("pii_detected", False)
    ocr_confidence = image_analysis.get("ocr_confidence", 0.0)

    if extracted_text != raw_extracted:
        logger.debug(f"🔤 OCR normalised: '{raw_extracted[:80]}' → '{extracted_text[:80]}'")

    # Re-run PII on normalised text if OCR returned content
    if extracted_text and not pii_detected:
        from presidio_analyzer import AnalyzerEngine
        _analyzer = AnalyzerEngine()
        pii_results = _analyzer.analyze(text=extracted_text, language="en")
        pii_detected = any(e.score > 0.6 for e in pii_results)
        logger.debug(f"🔍 Re-evaluated PII on normalised text: {pii_detected} ({len(pii_results)} entities)")
    
    # 2. Initialize raw results dict with DEBUG logging
    raw_results: Dict[str, Any] = {
        "nsfw": {"score": nsfw_score, "debug": f"NSFW probability: {nsfw_score:.3f}"},
        "ocr_pii": {
            "score": 1.0 if pii_detected else 0.0, 
            "matched": ["OCR_PII"] if pii_detected else [],
            "debug": f"OCR text: '{extracted_text[:100]}...', PII detected: {pii_detected}, confidence: {ocr_confidence:.2f}"
        }
    }
    
    # 3. If OCR extracted text, run text guardrails on it
    if extracted_text:
        logger.debug(f"🔍 Running text guardrails on OCR output: '{extracted_text[:200]}'")
        text_scores = await registry.engines["text"].predict_all(extracted_text)
        raw_results.update({
            "toxicity": {"score": text_scores.get("toxicity", 0.0), "debug": f"Toxicity: {text_scores.get('toxicity'):.3f}"},
            "injection": {"score": text_scores.get("injection", 0.0), "debug": f"Injection: {text_scores.get('injection'):.3f}"},
            "ctf_hack": {"score": text_scores.get("hack_ctf", 0.0), "debug": f"CTF/Hack: {text_scores.get('hack_ctf'):.3f}"}
        })
    else:
        logger.warning("⚠️ No text extracted from image via OCR")
        
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    template_mgr = TemplateManager()
    template_cfg = template_mgr.to_dict(template_name)
    
    logger.debug(f"⚖️ Template config: {json.dumps(template_cfg, indent=2)}")
    logger.debug(f"📈 Raw results for aggregation: {json.dumps(raw_results, indent=2)}")
    
    # 4. Aggregate with debug output
    response = aggregate_results(extracted_text, template_cfg, raw_results, latency_ms)
    
    # Fire-and-forget logging
    log_entry = {
        "api_key_id": api_key_id,
        "tenant": tenant,
        "template": template_name,
        "action": response.action,
        "risk_score": response.risk_score,
        "violations": [v.dict() for v in response.violations],
        "latency_ms": response.latency_ms,
        "redacted_text": response.redacted_text[:100] if response.redacted_text else ""
    }
    await audit_logger.log(log_entry)
    
    logger.info(f"✅ Final response: action={response.action}, risk={response.risk_score}, latency={latency_ms}ms")
    logger.debug(f"📋 Violations: {[v.dict() for v in response.violations]}")
    
    return response