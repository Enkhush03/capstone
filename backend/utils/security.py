"""
EarlySense — нэвтрэлт болон аюулгүй байдлын туслах функцууд.

Демо горимд HMAC-SHA256 гарын үсэгтэй token ашиглана. Энэ нь production
Auth биш боловч:
- токеныг өөрчлөх боломжгүй (гарын үсэг шалгана),
- хугацаа дуусдаг,
- API түлхүүр browser руу ГАРАХГҮЙ.

Production-д Supabase Auth JWT ашиглана (AUTH_MODE=supabase).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from config import settings


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_token(user_id: str, role: str, email: str, hours: int = 12) -> str:
    """
    Демо нэвтрэлтийн токен үүсгэнэ.
    payload нь base64(JSON).signature хэлбэртэй.
    """
    payload = {
        "sub": user_id,
        "role": role,
        "email": email,
        "exp": int(time.time()) + hours * 3600,
        "iat": int(time.time()),
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(
        settings.demo_secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{body}.{_b64encode(signature)}"


def verify_token(token: str) -> dict[str, Any] | None:
    """Токенын гарын үсэг, хугацааг шалгаж, payload буцаана. Буруу бол None."""
    try:
        body, signature = token.split(".", 1)
        expected = hmac.new(
            settings.demo_secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(_b64decode(signature), expected):
            return None
        payload = json.loads(_b64decode(body))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


# ------------------------------------------------------------------
# Энгийн in-memory rate limit. Нэг процесс дээр ажиллана.
# Production-д Redis эсвэл Supabase-ийн edge function ашиглана.
# ------------------------------------------------------------------
_RATE_LOG: dict[str, list[float]] = {}


def check_rate_limit(key: str, limit: int, window_seconds: int) -> bool:
    """
    Түлхүүр (жишээ: teacher id + endpoint) тус бүрээр цонхны дотор
    хэдэн удаа дуудсаныг шалгана. Хэтэрсэн бол False.
    """
    now = time.time()
    history = [t for t in _RATE_LOG.get(key, []) if now - t < window_seconds]
    if len(history) >= limit:
        _RATE_LOG[key] = history
        return False
    _RATE_LOG[key] = history + [now]
    return True
