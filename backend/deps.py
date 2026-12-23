"""
EarlySense — FastAPI dependencies.
Нэвтрэлтийн токеныг шалгаж, одоогийн багшийн профайлыг буцаана.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.services import db
from backend.utils.security import verify_token

bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict:
    """
    Authorization: Bearer <token> толгойг шалгана.
    Токен дутуу/буруу/хугацаа дууссан бол 401 буцаана.
    """
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Нэвтрэх шаардлагатай.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = verify_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Нэвтрэлтийн хугацаа дууссан эсвэл токен буруу байна.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    profile = db.get_profile(payload["sub"])
    if profile is None:
        # Демо DB шинэчлэгдсэн (serverless cold start): token хүчинтэй тул профайлыг сэргээнэ.
        profile = db.ensure_profile_from_token(
            payload["sub"], payload.get("email", ""), payload.get("role", "teacher")
        )
    if profile is None:
        raise HTTPException(status_code=401, detail="Хэрэглэгч олдсонгүй.")
    # Нууц үгийн hash-ыг route-ууд руу дамжуулахгүй (defense in depth).
    profile.pop("password_hash", None)
    return profile
