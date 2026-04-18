import base64
import io
import tempfile
from fastapi import HTTPException
from app.config import settings

def decode_base64_media(b64_string: str, modality: str) -> bytes:
    try:
        if b64_string.startswith("data:"):
            header, b64_string = b64_string.split(",", 1)
            mime = header.split(";")[0].split(":")[1]
            if modality == "audio" and mime not in settings.ALLOWED_AUDIO_MIMES:
                raise HTTPException(400, f"Unsupported audio MIME: {mime}")
            if modality == "video" and mime not in settings.ALLOWED_VIDEO_MIMES:
                raise HTTPException(400, f"Unsupported video MIME: {mime}")
                
        media_bytes = base64.b64decode(b64_string)
    except Exception as e:
        raise HTTPException(400, f"Invalid base64 {modality}: {str(e)}")

    size_limit = settings.MAX_AUDIO_SIZE_MB if modality == "audio" else settings.MAX_VIDEO_SIZE_MB
    if len(media_bytes) > size_limit * 1024 * 1024:
        raise HTTPException(413, f"{modality.upper()} exceeds {size_limit}MB limit")
        
    return media_bytes

def quick_duration_check(media_bytes: bytes, modality: str) -> bool:
    """Hackathon shortcut: skip ffprobe, assume base64 length ≈ duration.
    For production: use `ffmpeg-python` or `ffprobe` subprocess."""
    # Rough estimate: 1 sec WAV ≈ 176KB (16-bit mono 44.1kHz)
    # 1 sec MP4 video ≈ 500KB-2MB depending on codec
    if modality == "audio":
        max_bytes = settings.MAX_AUDIO_DURATION_SEC * 176 * 1024
        return len(media_bytes) <= max_bytes
    else:  # video
        max_bytes = settings.MAX_VIDEO_DURATION_SEC * 2 * 1024 * 1024  # 2MB/sec conservative
        return len(media_bytes) <= max_bytes