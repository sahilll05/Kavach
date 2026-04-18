import base64
import io
from PIL import Image
from fastapi import HTTPException
from app.config import settings

def decode_base64_image(b64_string: str) -> bytes:
    # Strip data URI prefix if present
    if b64_string.startswith("data:"):
        try:
            header, b64_string = b64_string.split(",", 1)
            mime = header.split(";")[0].split(":")[1]
        except (ValueError, IndexError):
            raise HTTPException(400, "Malformed data URI")
        if mime not in settings.ALLOWED_IMAGE_MIMES:
            raise HTTPException(400, f"Unsupported MIME type: {mime}")

    try:
        img_bytes = base64.b64decode(b64_string)
    except Exception:
        raise HTTPException(400, "Invalid base64 encoding")

    if len(img_bytes) > settings.MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"Image exceeds {settings.MAX_IMAGE_SIZE_MB}MB limit")

    # verify() exhausts the stream, so we pass a fresh BytesIO each time
    try:
        Image.open(io.BytesIO(img_bytes)).verify()
    except Exception:
        raise HTTPException(400, "Corrupted or unsupported image format")

    return img_bytes
