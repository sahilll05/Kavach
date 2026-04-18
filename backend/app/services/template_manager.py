import json
import threading
from pathlib import Path
from typing import Dict
from cachetools import TTLCache
from pydantic import ValidationError
from app.schemas import TemplateConfig
from app.config import settings
from loguru import logger

class TemplateManager:
    _instance = None
    _lock = threading.Lock()
    _cache: TTLCache
    _loaded: Dict[str, TemplateConfig]
    _template_dir: Path

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._cache = TTLCache(maxsize=50, ttl=300)  # 5 min TTL
            cls._loaded = {}
        return cls._instance

    def initialize(self, template_dir: str = None):
        with self._lock:
            self._template_dir = Path(template_dir or settings.TEMPLATE_DIR)
            if not self._template_dir.exists():
                self._template_dir.mkdir(parents=True, exist_ok=True)
                logger.warning("📁 Created missing templates directory")
            self._load_all()
            logger.info(f"✅ Template Manager initialized: {len(self._loaded)} configs loaded")

    def _load_all(self):
        """Parse, validate, and cache all JSON templates from disk."""
        self._cache.clear()
        self._loaded.clear()
        
        for file_path in self._template_dir.glob("*.json"):
            try:
                with open(file_path) as f:
                    raw = json.load(f)
                config = TemplateConfig(**raw)
                self._loaded[config.name] = config
                logger.debug(f"📄 Validated template: {config.name}")
            except (json.JSONDecodeError, ValidationError, IOError) as e:
                logger.error(f"❌ Failed to load {file_path.name}: {e}")

    def get(self, name: str) -> TemplateConfig:
        """Thread-safe retrieval with LRU fallback to 'generic'."""
        with self._lock:
            if name in self._cache:
                return self._cache[name]
            if name in self._loaded:
                config = self._loaded[name]
                self._cache[name] = config
                return config
            if "generic" in self._loaded:
                logger.warning(f"🔍 Template '{name}' not found. Falling back to 'generic'.")
                return self._loaded["generic"]
            raise RuntimeError("No 'generic' template available. Check templates/ directory.")

    def reload(self) -> dict:
        """Hot-reload all templates from disk. Clears cache."""
        with self._lock:
            prev_count = len(self._loaded)
            self._load_all()
            return {
                "status": "success",
                "loaded_configs": len(self._loaded),
                "previous_configs": prev_count,
                "cache_cleared": True
            }

    def to_dict(self, name: str) -> dict:
        return self.get(name).model_dump()