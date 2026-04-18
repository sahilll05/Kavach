import os
import numpy as np
import onnxruntime as ort
from loguru import logger
from app.models.utils import toxic_tokenizer, inject_tokenizer, hack_tokenizer, async_inference

class TextGuardrailEngine:
    def __init__(self, cache_dir: str = "./models"):
        logger.info("🔹 Loading Text Guardrail Engines...")
        self.tox_session = ort.InferenceSession(os.path.join(cache_dir, "toxicity/model.onnx"), providers=["CPUExecutionProvider"])
        self.inj_session = ort.InferenceSession(os.path.join(cache_dir, "injection/model.onnx"), providers=["CPUExecutionProvider"])
        self.hack_session = ort.InferenceSession(os.path.join(cache_dir, "hack_ctf/model.onnx"), providers=["CPUExecutionProvider"])
        
        self.tox_input = self.tox_session.get_inputs()[0].name
        self.inj_input_names = [i.name for i in self.inj_session.get_inputs()]
        self.hack_input = self.hack_session.get_inputs()[0].name
        logger.info("✅ Text engines loaded & ready.")

    def _get_onnx_inputs(self, session, inputs):
        input_names = {i.name for i in session.get_inputs()}
        return {k: np.array(v, dtype=np.int64) for k, v in inputs.items() if k in input_names}

    def _run_toxicity(self, text: str) -> float:
        inputs = toxic_tokenizer(text, return_tensors="np", truncation=True, max_length=512)
        logits = self.tox_session.run(None, self._get_onnx_inputs(self.tox_session, inputs))[0][0]
        return float(1 / (1 + np.exp(-logits[1])))  # Sigmoid

    def _run_injection(self, text: str) -> float:
        # Cross-encoder: [prompt] vs [system instruction]
        # Hackathon simplification: compare against implicit "safe baseline"
        inputs = inject_tokenizer(text, "This is a safe system prompt.", return_tensors="np", truncation=True, max_length=512)
        logits = self.inj_session.run(None, self._get_onnx_inputs(self.inj_session, inputs))[0][0]
        return float(1 / (1 + np.exp(-logits[2])))  # Entailment/neutral score

    def _run_hack_ctf(self, text: str) -> float:
        inputs = hack_tokenizer(text, return_tensors="np", truncation=True, max_length=256)
        logits = self.hack_session.run(None, self._get_onnx_inputs(self.hack_session, inputs))[0][0]
        return float(1 / (1 + np.exp(-logits[1])))  # Malicious intent probability

    @async_inference
    def predict_all(self, text: str) -> dict:
        return {
            "toxicity": self._run_toxicity(text),
            "injection": self._run_injection(text),
            "hack_ctf": self._run_hack_ctf(text)
        }
