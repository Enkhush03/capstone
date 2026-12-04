"""
EarlySense — тохиргооны route (профайл, хэл, мэдэгдэл).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.deps import current_user
from backend.schemas import ProfileUpdate
from backend.services import db

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/profile")
def get_profile(user: dict = Depends(current_user)) -> dict:
    """Одоогийн багшийн профайл."""
    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "language": user["language"],
        "notify_risk": bool(user["notify_risk"]),
        "created_at": user["created_at"],
    }


@router.patch("/profile")
def update_profile(payload: ProfileUpdate, user: dict = Depends(current_user)) -> dict:
    """Нэр, хэл, эрсдэлийн мэдэгдлийн тохиргоог шинэчилнэ."""
    updated = db.update_profile(
        user["id"], payload.full_name.strip(), payload.language, payload.notify_risk
    )
    return {
        "ok": True,
        "profile": {
            "id": updated["id"],
            "full_name": updated["full_name"],
            "email": updated["email"],
            "role": updated["role"],
            "language": updated["language"],
            "notify_risk": bool(updated["notify_risk"]),
        },
    }
