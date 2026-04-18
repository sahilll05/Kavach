import time
from typing import Dict, Any
from app.schemas import ModelStatus
from app.models.engines.text import TextGuardrailEngine
from app.models.engines.image import ImageGuardrailEngine
from app.models.engines.audio import AudioGuardrailEngine
from loguru import logger

class ModelRegistry:
    _instance = None
    engines: Dict[str, Any] = {}
    status: Dict[str, ModelStatus] = {}
    initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(self, cache_dir: str = "./models"):
        if self.initialized:
            return
        start = time.perf_counter()
        logger.info("🚀 Initializing ML Engines...")
        
        try:
            self.engines["text"] = TextGuardrailEngine(cache_dir)
            self.engines["image"] = ImageGuardrailEngine(cache_dir)
            self.engines["audio"] = AudioGuardrailEngine()
            
            load_time = (time.perf_counter() - start) * 1000
            self.status = {
                "text": ModelStatus(name="text_guardrails", loaded=True, version="1.0.0", size_mb=210.0, load_time_ms=load_time/3),
                "image": ModelStatus(name="image_ocr_nsfw", loaded=True, version="1.0.0", size_mb=105.0, load_time_ms=load_time/3),
                "audio": ModelStatus(name="audio_whisper_tiny", loaded=True, version="1.0.0", size_mb=39.0, load_time_ms=load_time/3),
            }
            self.initialized = True
            logger.info(f"✅ All engines ready in {load_time:.1f}ms")
        except Exception as e:
            logger.error(f"❌ Engine init failed: {e}")
            self.status = {name: ModelStatus(name=name, loaded=False, version="0.0.0") for name in ["text","image","audio"]}

    def predict_text(self, text: str) -> Dict[str, float]:
        return self.engines["text"].predict_all(text)

    def analyze_image(self, image_bytes: bytes) -> Dict[str, Any]:
        return self.engines["image"].analyze(image_bytes)

    def transcribe_audio(self, audio_bytes: bytes) -> str:
        return self.engines["audio"].transcribe(audio_bytes)

    def get_status(self) -> Dict[str, ModelStatus]:
        return self.status

    def is_ready(self) -> bool:
        return self.initialized