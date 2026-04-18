import os
from faster_whisper import WhisperModel
from loguru import logger
from app.models.utils import async_inference

class AudioGuardrailEngine:
    def __init__(self, model_size: str = "tiny"):
        logger.info("🔹 Loading Audio STT Engine (faster-whisper)...")
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
        logger.info("✅ Audio engine loaded & ready.")

    @async_inference
    def transcribe(self, file_bytes: bytes) -> str:
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(file_bytes)
            tmp.flush()
            segments, _ = self.model.transcribe(tmp.name, beam_size=1, language="en", task="transcribe")
            return " ".join([seg.text.strip() for seg in segments])