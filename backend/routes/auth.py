"""
EarlySense — нэвтрэлтийн route.

Демо горимд имэйлээр нэвтэрнэ (нууц үггүй) — зөвхөн демо.
Production-д Supabase Auth (magic link / OAuth / password) ашиглана.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from backend.deps import current_user
from backend.schemas import DemoLogin
from backend.services import db
from backend.utils.security import create_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/demo-login")
def demo_login(payload: DemoLogin) -> dict:
    """
    Демо багшийн имэйлээр токен олгоно.
    Хэрэглэгч олдохгүй бол 401 — ямар имэйл байгааг задруулахгүй.
    """
    profile = db.get_teacher(payload.email.strip().lower())
    if profile is None:
        raise HTTPException(status_code=401, detail="Энэ демо имэйл бүртгэлгүй байна.")
    token = create_token(profile["id"], profile["role"], profile["email"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 12 * 3600,
        "user": {
            "id": profile["id"],
            "full_name": profile["full_name"],
            "email": profile["email"],
            "role": profile["role"],
            "language": profile["language"],
            "notify_risk": bool(profile["notify_risk"]),
        },
        "mode": "demo",
    }


@router.get("/me")
def me(user: dict = Depends(current_user)) -> dict:
    """Одоогийн нэвтэрсэн хэрэглэгчийн профайл."""
    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "language": user["language"],
        "notify_risk": bool(user["notify_risk"]),
    }


@router.post("/logout")
def logout(user: dict = Depends(current_user)) -> dict:
    """
    Сервер талд token хадгалахгүй (stateless) тул logout нь клиент дээр
    localStorage-ийг устгана. Энэ endpoint зөвхөн баталгаажуулалт.
    """
    return {"ok": True}
