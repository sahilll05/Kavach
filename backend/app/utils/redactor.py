from typing import List, Tuple

def apply_redaction(text: str, pii_spans: List[Tuple[int, int]], violations: dict) -> str:
    if not pii_spans and not any(v.get("matched") for v in violations.values()):
        return text
    
    spans = list(pii_spans)
    # Add CTF/Injection matched keyword spans
    for v in violations.values():
        if v.get("matched") and isinstance(v["matched"], list):
            for kw in v["matched"]:
                start = text.find(kw)
                if start != -1:
                    spans.append((start, start + len(kw)))
    
    # Sort descending to preserve indices during replacement
    spans.sort(key=lambda x: x[0], reverse=True)
    
    # Deduplicate/merge overlapping spans
    cleaned_spans = []
    last_end = len(text) + 1
    for start, end in spans:
        if end <= last_end:
            cleaned_spans.append((start, end))
            last_end = start
            
    redacted = text
    for start, end in cleaned_spans:
        redacted = redacted[:start] + "[REDACTED]" + redacted[end:]
        
    return redacted
