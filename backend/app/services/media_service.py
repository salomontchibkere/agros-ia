"""Service média privé : validation magic bytes, re-encoding Pillow, suppression 100 % EXIF GPS, miniature & URL signée (Sections 14 & 32)."""
from __future__ import annotations

import io
import time
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings
from app.core.security import create_media_signature, verify_media_signature

ALLOWED_PIL_FORMATS = {
    "JPEG": ("image/jpeg", ".jpg"),
    "PNG": ("image/png", ".png"),
    "WEBP": ("image/webp", ".webp"),
}

MAX_DIMENSION = 1600
THUMB_DIMENSION = 320


def sanitize_and_compress_image(raw_bytes: bytes) -> Tuple[bytes, bytes, str, int, int, str]:
    """
    Valide un fichier image réel (pas seulement l'extension),
    applique l'orientation EXIF, supprime 100 % des métadonnées EXIF (dont GPS),
    compresse en JPEG/WebP sobre et génère une miniature.
    Retourne: (clean_bytes, thumb_bytes, mime_type, width, height, ext)
    """
    settings = get_settings()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fichier vide.")
    if len(raw_bytes) > settings.media_max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image trop volumineuse (max {settings.media_max_bytes // 1024} Ko).",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_PIL_FORMATS:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail="Format non autorisé. Utilisez JPEG, PNG ou WebP.",
                )
            # Applique la rotation EXIF sur les pixels puis recrée une image neuve SANS EXIF
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            elif img.mode == "RGBA":
                # Fond blanc propre pour export JPEG sans canal alpha ni métadonnées
                bg = Image.new("RGB", img.size, (255, 255, 255))
                bg.paste(img, mask=img.split()[3])
                img = bg

            # Copie pure des pixels pour garantir 0 octet EXIF résiduel
            clean_img = Image.new("RGB", img.size)
            clean_img.putdata(list(img.getdata()))
            clean_img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)
            width, height = clean_img.size

            out_buf = io.BytesIO()
            clean_img.save(out_buf, format="JPEG", quality=82, optimize=True)
            clean_bytes = out_buf.getvalue()

            thumb_img = clean_img.copy()
            thumb_img.thumbnail((THUMB_DIMENSION, THUMB_DIMENSION), Image.Resampling.LANCZOS)
            thumb_buf = io.BytesIO()
            thumb_img.save(thumb_buf, format="JPEG", quality=75, optimize=True)
            thumb_bytes = thumb_buf.getvalue()

            return clean_bytes, thumb_bytes, "image/jpeg", width, height, ".jpg"
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Fichier image invalide ou corrompu.",
        )


def store_private_media(clean_bytes: bytes, thumb_bytes: bytes, ext: str) -> Tuple[str, str]:
    settings = get_settings()
    root = settings.media_root_path
    root.mkdir(parents=True, exist_ok=True)

    media_uid = str(uuid.uuid4())
    object_key = f"originals/{media_uid}{ext}"
    thumb_key = f"thumbs/{media_uid}{ext}"

    orig_path = (root / object_key).resolve()
    thumb_path = (root / thumb_key).resolve()
    if not str(orig_path).startswith(str(root)) or not str(thumb_path).startswith(str(root)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Chemin média invalide.")

    orig_path.parent.mkdir(parents=True, exist_ok=True)
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    orig_path.write_bytes(clean_bytes)
    thumb_path.write_bytes(thumb_bytes)
    return object_key, thumb_key


def delete_private_media(object_key: str, thumb_key: str) -> None:
    root = get_settings().media_root_path
    for key in (object_key, thumb_key):
        path = (root / key).resolve()
        if str(path).startswith(str(root)) and path.exists():
            path.unlink()


def read_private_media(key: str) -> bytes:
    root = get_settings().media_root_path
    path = (root / key).resolve()
    if not str(path).startswith(str(root)) or not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier média introuvable.")
    return path.read_bytes()


def build_signed_media_url(media_id: str, user_id: str, variant: str = "original") -> Tuple[str, int]:
    settings = get_settings()
    ttl = settings.media_signed_url_ttl_seconds
    expires_ts = int(time.time()) + ttl
    sig = create_media_signature(media_id, variant, user_id, expires_ts)
    url = f"{settings.api_prefix}/media/{media_id}/download?variant={variant}&uid={user_id}&exp={expires_ts}&sig={sig}"
    return url, ttl


def check_signed_media_params(media_id: str, variant: str, user_id: str, exp: int, sig: str) -> None:
    if variant not in ("original", "thumb", "clip"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Variante média invalide.")
    if not verify_media_signature(media_id, variant, user_id, exp, sig):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Lien signé expiré ou invalide.")


MAX_VIDEO_BYTES = 10 * 1024 * 1024  # 10 Mo max pour courte vidéo terrain
MAX_AUDIO_BYTES = 5 * 1024 * 1024   # 5 Mo max pour note vocale


def validate_media_clip(raw_bytes: bytes, content_type: str = "") -> Tuple[str, str, str]:
    """
    Valide un court clip vidéo (MP4/WebM) ou une note vocale (WebM/OGG/MP3/WAV) par magic bytes réels.
    Retourne: (media_kind, canonical_mime_type, ext)
    """
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fichier vidéo/audio vide.")

    ct = (content_type or "").split(";")[0].strip().lower()
    head = raw_bytes[:16]

    # MP4 / ISO Base Media (ftyp box à l'octet 4)
    if len(head) >= 12 and head[4:8] == b"ftyp":
        if len(raw_bytes) > MAX_VIDEO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Vidéo trop lourde (max 10 Mo).")
        return "video", "video/mp4", ".mp4"

    # WebM / Matroska (EBML header 1A 45 DF A3)
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        if ct.startswith("audio/"):
            if len(raw_bytes) > MAX_AUDIO_BYTES:
                raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio trop lourd (max 5 Mo).")
            return "audio", "audio/webm", ".webm"
        if len(raw_bytes) > MAX_VIDEO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Vidéo trop lourde (max 10 Mo).")
        return "video", "video/webm", ".webm"

    # OGG audio (OggS)
    if head.startswith(b"OggS"):
        if len(raw_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio trop lourd (max 5 Mo).")
        return "audio", "audio/ogg", ".ogg"

    # WAV audio (RIFF....WAVE)
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        if len(raw_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio trop lourd (max 5 Mo).")
        return "audio", "audio/wav", ".wav"

    # MP3 audio (ID3 ou sync frame)
    if head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
        if len(raw_bytes) > MAX_AUDIO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio trop lourd (max 5 Mo).")
        return "audio", "audio/mpeg", ".mp3"

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail="Format clip non autorisé. Utilisez MP4/WebM (vidéo) ou WebM/OGG/WAV/MP3 (audio).",
    )


def store_private_clip(raw_bytes: bytes, ext: str) -> str:
    settings = get_settings()
    root = settings.media_root_path
    root.mkdir(parents=True, exist_ok=True)
    clip_uid = str(uuid.uuid4())
    object_key = f"clips/{clip_uid}{ext}"
    clip_path = (root / object_key).resolve()
    if not str(clip_path).startswith(str(root)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Chemin clip invalide.")
    clip_path.parent.mkdir(parents=True, exist_ok=True)
    clip_path.write_bytes(raw_bytes)
    return object_key


def delete_private_clip(object_key: str) -> None:
    root = get_settings().media_root_path
    path = (root / object_key).resolve()
    if str(path).startswith(str(root)) and path.exists():
        path.unlink()


def build_signed_clip_url(clip_id: str, user_id: str) -> Tuple[str, int]:
    settings = get_settings()
    ttl = settings.media_signed_url_ttl_seconds
    expires_ts = int(time.time()) + ttl
    sig = create_media_signature(clip_id, "clip", user_id, expires_ts)
    url = f"{settings.api_prefix}/clips/{clip_id}/download?uid={user_id}&exp={expires_ts}&sig={sig}"
    return url, ttl

