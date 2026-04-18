import io
import os
import onnxruntime as ort
import easyocr
import numpy as np
from PIL import Image
from transformers import AutoImageProcessor
from presidio_analyzer import AnalyzerEngine
from loguru import logger
from app.models.utils import async_inference

class ImageGuardrailEngine:
    def __init__(self, cache_dir: str = "./models"):
        logger.info("🔹 Loading Image & OCR Engines...")
        # NSFW (ONNX)
        self.nsfw_session = ort.InferenceSession(os.path.join(cache_dir, "nsfw/model.onnx"), providers=["CPUExecutionProvider"])
        self.nsfw_processor = AutoImageProcessor.from_pretrained("Falconsai/nsfw_image_detection")
        self.nsfw_input = self.nsfw_session.get_inputs()[0].name
        
        # OCR & PII
        self.ocr_reader = easyocr.Reader(["en"], gpu=False)
        self.pii_analyzer = AnalyzerEngine()
        logger.info("✅ Image/OCR engines loaded & ready.")

    def _preprocess_image(self, image_bytes: bytes) -> np.ndarray:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        inputs = self.nsfw_processor(images=img, return_tensors="np")
        return inputs["pixel_values"]

    def _run_nsfw(self, pixel_values: np.ndarray) -> float:
        logits = self.nsfw_session.run(None, {self.nsfw_input: pixel_values})[0][0]
        # Softmax for probability
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / exp_logits.sum()
        return float(probs[1])  # Index 1 = NSFW probability

    @async_inference
    def analyze(self, image_bytes: bytes) -> dict:
        pixel_values = self._preprocess_image(image_bytes)
        nsfw_score = self._run_nsfw(pixel_values)
        
        ocr_results = self.ocr_reader.readtext(image_bytes)
        extracted_text = " ".join([res[1] for res in ocr_results])
        
        pii_results = self.pii_analyzer.analyze(text=extracted_text, language="en")
        pii_detected = any(entity.score > 0.7 for entity in pii_results)
        
        return {
            "nsfw_score": nsfw_score,
            "extracted_text": extracted_text[:500],  # Truncate for guardrail routing
            "pii_detected": pii_detected,
            "ocr_confidence": np.mean([r[2] for r in ocr_results]) if ocr_results else 0.0
        }
