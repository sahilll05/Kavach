import asyncio
import functools
from transformers import AutoTokenizer
from loguru import logger

# Shared tokenizer instances (cached, lightweight)
toxic_tokenizer = AutoTokenizer.from_pretrained("unitary/toxic-bert")
inject_tokenizer = AutoTokenizer.from_pretrained("cross-encoder/nli-deberta-v3-small", use_fast=False)
hack_tokenizer = AutoTokenizer.from_pretrained("microsoft/deberta-v3-xsmall", use_fast=False)

def async_inference(func):
    """Wrap blocking sync inference in asyncio thread pool."""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        return await asyncio.to_thread(func, *args, **kwargs)
    return wrapper
