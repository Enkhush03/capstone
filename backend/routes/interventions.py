"""
EarlySense — интервенцийн хяналт.
Багш дэмжлэгийн арга хэмжээ үүсгэж, статус/үр дүнг шинэчилнэ.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.deps import current_user
from backend.schemas import InterventionCreate, InterventionUpdate
from backend.services import db

router = APIRouter(prefix="/api/interventions", tags=["interventions"])


@router.get("")
def list_interventions(
    student_id: str = Query("", max_length=120),
    status: str = Query("", pattern="^(|planned|in_progress|completed|requires_follow_up)$"),
    user: dict = Depends(current_user),
) -> dict:
    """Багшийн интервенцүүд. Статус, сурагчаар шүүж болно."""
    items = db.list_interventions(user["id"], student_id=student_id, status=status)
    counts = {"planned": 0, "in_progress": 0, "completed": 0, "requires_follow_up": 0}
    for item in db.list_interventions(user["id"]):
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return {"items": items, "counts": counts}


@router.post("")
def create_intervention(payload: InterventionCreate, user: dict = Depends(current_user)) -> dict:
    """Шинэ интервенц үүсгэнэ. Сурагч тухайн багшийн эрхэд байх ёстой."""
    student = db.get_student(payload.student_id, user["id"])
    if student is None:
        raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")
    try:
        created = db.create_intervention(
            teacher_id=user["id"],
            student_id=payload.student_id,
            intervention_type=payload.intervention_type.strip(),
            description=payload.description.strip(),
            status=payload.status,
            follow_up_date=payload.follow_up_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"ok": True, "intervention": created}


@router.patch("/{intervention_id}")
def update_intervention(
    intervention_id: str,
    payload: InterventionUpdate,
    user: dict = Depends(current_user),
) -> dict:
    """Төлөв, тайлбар, follow-up огноо, үр дүнг шинэчилнэ."""
    updated = db.update_intervention(
        intervention_id=intervention_id,
        teacher_id=user["id"],
        status=payload.status,
        description=payload.description.strip() if payload.description else None,
        follow_up_date=payload.follow_up_date,
        outcome=payload.outcome,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Интервенц олдсонгүй.")
    return {"ok": True, "intervention": updated}
