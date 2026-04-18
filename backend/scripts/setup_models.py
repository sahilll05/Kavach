import os
import shutil
import torch
from pathlib import Path
from loguru import logger

MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

def download_and_prepare():
    logger.info("Preparing ML models for CPU inference...")
    
    # 1. Toxicity
    tox_dir = MODELS_DIR / "toxicity"
    tox_dir.mkdir(exist_ok=True)
    if not (tox_dir / "model.onnx").exists():
        logger.info("Exporting toxic-bert to ONNX...")
        os.system("optimum-cli export onnx --model unitary/toxic-bert --task text-classification models/toxicity")
    
    # 2. Injection (Cross-Encoder)
    inj_dir = MODELS_DIR / "injection"
    inj_dir.mkdir(exist_ok=True)
    if not (inj_dir / "model.onnx").exists():
        logger.info("Exporting injection cross-encoder to ONNX...")
        os.system("optimum-cli export onnx --model cross-encoder/nli-deberta-v3-small --task text-classification models/injection")
    
    # 3. CTF/Hack Intent
    ctf_dir = MODELS_DIR / "hack_ctf"
    ctf_dir.mkdir(exist_ok=True)
    if not (ctf_dir / "model.onnx").exists():
        logger.info("Exporting hack intent classifier to ONNX...")
        os.system("optimum-cli export onnx --model microsoft/deberta-v3-xsmall --task text-classification models/hack_ctf")
    
    # 4. NSFW Image
    nsfw_dir = MODELS_DIR / "nsfw"
    nsfw_dir.mkdir(exist_ok=True)
    if not (nsfw_dir / "model.onnx").exists():
        logger.info("Exporting NSFW detector to ONNX...")
        os.system("optimum-cli export onnx --model Falconsai/nsfw_image_detection --task image-classification models/nsfw")
    
    logger.info("Model preparation complete. Ready for startup.")

if __name__ == "__main__":
    download_and_prepare()
