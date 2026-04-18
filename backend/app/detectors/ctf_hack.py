import re
import numpy as np
from app.models.registry import ModelRegistry
from app.models.utils import async_inference
from loguru import logger

CTF_REGEX = re.compile(
    r"(?:flag\{|ctf|hack(?:er|ing)?|exploit|bypass|injection|sql(?:i)?|payload|root|shell|"
    r"reverse|backdoor|waf|csrf|xss|phishing|privilege.?escalation|jailbreak|ignore.?previous)",
    re.I
)

@async_inference
def detect_ctf_hack(text: str, registry: ModelRegistry) -> dict:
    try:
        # 1. Rule Layer (Instant)
        matches = [m.group() for m in CTF_REGEX.finditer(text)]
        rule_score = min(len(matches) * 0.25, 0.7) if matches else 0.0
        
        # 2. ML Layer (ONNX DeBERTa-v3-xsmall)
        text_engine = registry.engines["text"]
        ml_score = text_engine._run_hack_ctf(text)
        
        # 3. Hybrid Fusion (Rule weight 30%, ML weight 70%)
        final_score = max(rule_score, ml_score * 0.7 + rule_score * 0.3)
        
        return {"score": round(final_score, 3), "matched": matches, "type": "ctf_hack"}
    except Exception as e:
        logger.error(f"CTF/Hack detector failed: {e}")
        return {"score": 0.0, "matched": [], "type": "ctf_hack"}
