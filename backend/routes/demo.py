"""
EarlySense — демо өгөгдлийн сэргээлт.

Vercel дээр SQLite нь /tmp-д байдаг тул сервер шинээр асах (cold start) бүрд
демо өгөгдөл анхны байдалдаа буцна. Browser нь багшийн хийсэн өөрчлөлтийн
хуулбарыг хадгалж, DB шинэчлэгдсэнийг (`X-Demo-Seed` толгой) мэдмэгц энд
илгээн сэргээнэ. Production (Supabase) горимд энэ endpoint хэрэггүй.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from backend.deps import current_user
from backend.schemas import RestoreRequest
from backend.services import db
from backend.utils.security import check_rate_limit
from config import settings

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.post("/restore")
def restore(payload: RestoreRequest, user: dict = Depends(current_user)) -> dict:
    """Багшийн өөрийн өөрчлөлтийг id-гаар upsert хийнэ (давтан дуудахад аюулгүй)."""
    if settings.database_mode != "sqlite":
        raise HTTPException(status_code=404, detail="Демо горимд л ажиллана.")
    if not check_rate_limit(f"restore:{user['id']}", limit=20, window_seconds=600):
        raise HTTPException(status_code=429, detail="Хэт олон хүсэлт. Түр хүлээнэ үү.")
    counts = db.restore_demo(user["id"], payload.model_dump())
    return {"ok": True, "restored": counts, "seed": db.seed_stamp()}
