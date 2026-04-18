import hashlib
import secrets
import bcrypt
from app.config import settings

def hash_api_key(key: str, use_bcrypt: bool = False) -> str:
    """Hash API key for secure storage."""
    if use_bcrypt:
        return bcrypt.hashpw(key.encode(), bcrypt.gensalt(rounds=12)).decode()
    return hashlib.sha256(key.encode()).hexdigest()

def verify_api_key(key: str, hashed: str, use_bcrypt: bool = False) -> bool:
    """Verify plaintext key against stored hash."""
    if use_bcrypt:
        return bcrypt.checkpw(key.encode(), hashed.encode())
    return hashlib.sha256(key.encode()).hexdigest() == hashed

def generate_api_key(prefix: str = None) -> str:
    """Generate cryptographically secure API key."""
    prefix = prefix or settings.API_KEY_PREFIX
    token = secrets.token_urlsafe(32)  # 256-bit entropy
    return f"{prefix}{token}"