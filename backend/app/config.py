import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "AegisGuard API"
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"
    REDIS_URL: str = "redis://localhost:6379/0"
    DB_URL: str = "postgresql+asyncpg://aegis:aegis@localhost:5432/aegisguard"
    GROQ_API_KEY: str | None = None
    MODEL_CACHE_DIR: str = "./models"
    TEMPLATE_DIR: str = "./app/templates"
    API_KEY_PREFIX: str = "aegis_"
    DEFAULT_TEMPLATE: str = "generic"
    MAX_TEXT_LENGTH: int = 4096
    REQUEST_TIMEOUT: float = 1.0
    MAX_IMAGE_SIZE_MB: int = 5
    MAX_AUDIO_SIZE_MB: int = 10
    MAX_VIDEO_SIZE_MB: int = 50
    MAX_AUDIO_DURATION_SEC: int = 30
    MAX_VIDEO_DURATION_SEC: int = 15
    ALLOWED_IMAGE_MIMES: list = ["image/jpeg", "image/png", "image/webp"]
    ALLOWED_AUDIO_MIMES: list = ["audio/wav", "audio/mp3", "audio/mpeg", "audio/ogg"]
    ALLOWED_VIDEO_MIMES: list = ["video/mp4", "video/webm", "video/quicktime"]
    TASK_TTL_SECONDS: int = 3600
    API_KEY_HASH_ALGO: str = "sha256"
    DEFAULT_RATE_LIMIT: int = 100
    RATE_LIMIT_REFILL_RATE: float = 1.67
    KEY_TTL_SECONDS: int = 3600
    USAGE_FLUSH_INTERVAL_SEC: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

settings = Settings()