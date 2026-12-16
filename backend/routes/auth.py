"""
EarlySense — нэвтрэлт, бүртгэлийн route.

- `POST /api/auth/register` — шинэ багшийн бүртгэл (имэйл + нууц үг).
- `POST /api/auth/login` — имэйл, нууц үгээр нэвтрэх.
- `POST /api/auth/demo-login` — зөвхөн демо горимд (AUTH_MODE=demo) seeded
  демо багшийн имэйлээр нэвтрэх. Нууц үгтэй бүртгэлд ажиллахгүй.
  Production-д `AUTH_MODE=supabase` (эсвэл demo биш) болгож унтраана.

Нууц үг нь PBKDF2-HMAC-SHA256 (600k iteration, санамсаргүй salt) hash-аар
хадгалагдана; нээлттэй нууц үг DB эсвэл логт хэзээ ч орохгүй.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.deps import current_user
from backend.schemas import DemoLogin, LoginRequest, RegisterRequest
from backend.services import db
from backend.utils.security import (
    check_rate_limit,
    create_token,
    hash_password,
    verify_password,
    verify_password_dummy,
)
from config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _client_key(request: Request) -> str:
    """Rate limit-ийн түлхүүр (client IP)."""
    return request.client.host if request.client else "unknown"


def _auth_response(profile: dict, mode: str) -> dict:
    """Токен болон хэрэглэгчийн аюулгүй талбаруудыг буцаана."""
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
        "mode": mode,
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request) -> dict:
    """
    Шинэ багшийн бүртгэл үүсгэж, шууд нэвтэрнэ.
    Имэйл аль хэдийн бүртгэлтэй бол 409.
    """
    if not check_rate_limit(f"register:{_client_key(request)}", 10, 600):
        raise HTTPException(
            status_code=429, detail="Хэт олон бүртгэлийн оролдлого. Түр хүлээгээд дахин оролдоно уу."
        )
    try:
        profile = db.create_teacher(
            payload.full_name, payload.email, hash_password(payload.password)
        )
    except db.DuplicateEmail:
        raise HTTPException(
            status_code=409, detail="Энэ имэйл аль хэдийн бүртгэлтэй байна."
        )
    return _auth_response(profile, mode="password")


@router.post("/login")
def login(payload: LoginRequest, request: Request) -> dict:
    """Имэйл, нууц үгээр нэвтэрнэ. Бүртгэлгүй/нууц үг буруу бол ижил 401."""
    if not check_rate_limit(f"login:{_client_key(request)}", 20, 300):
        raise HTTPException(
            status_code=429, detail="Хэт олон нэвтрэх оролдлого. Түр хүлээгээд дахин оролдоно уу."
        )
    profile = db.get_teacher(payload.email)
    if profile is None:
        verify_password_dummy(payload.password)
        raise HTTPException(status_code=401, detail="Имэйл эсвэл нууц үг буруу байна.")
    if not verify_password(payload.password, profile.get("password_hash")):
        raise HTTPException(status_code=401, detail="Имэйл эсвэл нууц үг буруу байна.")
    return _auth_response(profile, mode="password")


@router.post("/demo-login")
def demo_login(payload: DemoLogin, request: Request) -> dict:
    """
    Демо багшийн имэйлээр токен олгоно (зөвхөн AUTH_MODE=demo үед).
    Хэрэглэгч олдохгүй бол 401 — ямар имэйл байгааг задруулахгүй.
    Нууц үгтэй бүртгэлд demo-login ажиллахгүй (имэйлээр тойрч орохоос сэргийлнэ).
    """
    if settings.auth_mode.strip().lower() != "demo":
        raise HTTPException(
            status_code=403,
            detail="Демо нэвтрэлт идэвхгүй байна. Имэйл, нууц үгээр нэвтэрнэ үү.",
        )
    if not check_rate_limit(f"demo-login:{_client_key(request)}", 30, 300):
        raise HTTPException(
            status_code=429, detail="Хэт олон оролдлого. Түр хүлээгээд дахин оролдоно уу."
        )
    profile = db.get_teacher(payload.email.strip().lower())
    if profile is None:
        raise HTTPException(status_code=401, detail="Энэ демо имэйл бүртгэлгүй байна.")
    if profile.get("password_hash"):
        raise HTTPException(
            status_code=401,
            detail="Энэ бүртгэл нууц үгтэй. Имэйл, нууц үгээр нэвтэрнэ үү.",
        )
    return _auth_response(profile, mode="demo")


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
