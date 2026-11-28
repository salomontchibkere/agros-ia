"""Journalisation JSON structurée sans fuite de données sensibles (Section 35)."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict

SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "approx_lat",
    "approx_lon",
    "phone",
    "email",
}


def redact_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Masque récursivement les clés sensibles avant écriture dans les logs."""
    cleaned: Dict[str, Any] = {}
    for k, v in data.items():
        if k.lower() in SENSITIVE_KEYS:
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, dict):
            cleaned[k] = redact_dict(v)
        else:
            cleaned[k] = v
    return cleaned


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            payload.update(redact_dict(extra_fields))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("agrosmart")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger

