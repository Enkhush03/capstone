"""
EarlySense — сурагчийн жагсаалт, профайл, идэвх, эрсдэл, тэмдэглэл.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.deps import current_user
from backend.schemas import NoteCreate, StudentCreate, StudentUpdate
from backend.services import db
from backend.services.db import DuplicateStudentCode

router = APIRouter(prefix="/api/students", tags=["students"])
courses_router = APIRouter(prefix="/api/courses", tags=["courses"])


def _require_student(student_id: str, user: dict) -> dict:
    """Сурагч байгаа эсэх, тухайн багшийн эрх хүрэх эсэхийг шалгана."""
    student = db.get_student(student_id, user["id"])
    if student is None:
        raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")
    return student


def _decorate(student: dict) -> dict:
    """
    UI-д хялбар болгох нэмэлт талбарууд:
    - prediction: хамгийн сүүлийн таамаг
    - assessment_summary: 4 долоо хоногийн үнэлгээний нэгтгэл
    - trend: идэвхийн чиглэл
    """
    activity = student.get("weekly_activity", [])
    completed = sum(int(w.get("completed_assessments", 0)) for w in activity)
    missed = sum(int(w.get("missed_assessments", 0)) for w in activity)
    total_clicks = sum(int(w.get("activity_count", 0)) for w in activity)
    first = int(activity[0]["activity_count"]) if activity else 0
    last = int(activity[-1]["activity_count"]) if activity else 0
    student["assessment_summary"] = {
        "completed": completed,
        "missed": missed,
        "total": completed + missed,
        "completion_rate": round(completed / (completed + missed) * 100, 1) if completed + missed else 0,
    }
    student["trend"] = "down" if last < first else "up" if last > first else "stable"
    student["total_activity"] = total_clicks
    student["prediction"] = {
        "risk_score": student.pop("risk_score", None),
        "risk_category": student.pop("risk_category", None),
        "model_name": student.pop("model_name", None),
        "model_version": student.pop("model_version", None),
        "threshold": student.pop("threshold", None),
        "prediction_date": student.pop("prediction_date", None),
        "contributing_features": student.get("contributing_features", []),
    }
    # Ирцийн proxy-г тодорхой тайлбарлана.
    student["attendance_note"] = (
        "OULAD-д жинхэнэ ирцийн мэдээлэл байхгүй. Энд идэвхтэй өдрийн хувийг "
        "ирцийн ойролцоо үзүүлэлт (proxy) болгон харуулсан."
    )
    return student


@router.get("")
def list_students(
    search: str = Query("", max_length=100),
    course_id: str = Query("", max_length=120),
    risk: str = Query("", pattern="^(|low|moderate|high)$"),
    sort: str = Query("risk_desc", pattern="^(risk_desc|risk_asc|activity_desc|activity_asc|name_asc|last_activity)$"),
    page: int = Query(1, ge=1, le=999),
    page_size: int = Query(12, ge=1, le=50),
    user: dict = Depends(current_user),
) -> dict:
    """Хайлт, курс, эрсдэл, эрэмбэ, хуудаслалттай сурагчийн жагсаалт."""
    result = db.list_students(
        user["id"], search=search, course_id=course_id, risk=risk,
        sort=sort, page=page, page_size=page_size,
    )
    result["courses"] = db.list_courses(user["id"])
    return result


@router.post("", status_code=201)
def create_student(payload: StudentCreate, user: dict = Depends(current_user)) -> dict:
    """Багш шинэ сурагч нэмнэ (data_source=manual)."""
    try:
        student = db.create_student(
            user["id"], payload.student_code, payload.full_name,
            payload.course_id, payload.enrollment_date,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Хичээл олдсонгүй.") from exc
    except DuplicateStudentCode as exc:
        raise HTTPException(
            status_code=409, detail=f"«{payload.student_code}» код аль хэдийн бүртгэгдсэн байна."
        ) from exc
    return {"ok": True, "student": student}


@router.patch("/{student_id}")
def update_student(
    student_id: str, payload: StudentUpdate, user: dict = Depends(current_user)
) -> dict:
    """Сурагчийн мэдээллийг шинэчилнэ (илгээсэн талбарууд л өөрчлөгдөнө)."""
    if not payload.model_dump(exclude_unset=True):
        raise HTTPException(status_code=422, detail="Өөрчлөх талбар илгээгээгүй байна.")
    try:
        student = db.update_student(
            user["id"], student_id,
            student_code=payload.student_code,
            full_name=payload.full_name,
            course_id=payload.course_id,
            enrollment_date=payload.enrollment_date,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Хичээл олдсонгүй.") from exc
    except DuplicateStudentCode as exc:
        raise HTTPException(
            status_code=409, detail="Энэ сурагчийн код өөр сурагчид бүртгэгдсэн байна."
        ) from exc
    if student is None:
        raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")
    return {"ok": True, "student": student}


@courses_router.get("")
def list_courses(user: dict = Depends(current_user)) -> dict:
    """Багшийн харьяа курсууд (form-ын select-д ашиглана)."""
    return {"items": db.list_courses(user["id"])}


@router.get("/{student_id}")
def get_student(student_id: str, user: dict = Depends(current_user)) -> dict:
    """Сурагчийн бүрэн профайл."""
    return _decorate(_require_student(student_id, user))


@router.get("/{student_id}/activity")
def get_activity(student_id: str, user: dict = Depends(current_user)) -> dict:
    _require_student(student_id, user)
    return {"items": db.get_activity(student_id)}


@router.get("/{student_id}/risk")
def get_risk(student_id: str, user: dict = Depends(current_user)) -> dict:
    """Хамгийн сүүлийн эрсдэлийн таамаг + SHAP тайлбар."""
    _require_student(student_id, user)
    risk = db.get_latest_risk(student_id)
    if risk is None:
        raise HTTPException(status_code=404, detail="Энэ сурагчид эрсдэлийн таамаг байхгүй.")
    return risk


@router.get("/{student_id}/notes")
def get_notes(student_id: str, user: dict = Depends(current_user)) -> dict:
    student = _require_student(student_id, user)
    return {"items": student.get("notes", [])}


@router.post("/{student_id}/notes")
def add_note(student_id: str, payload: NoteCreate, user: dict = Depends(current_user)) -> dict:
    """Багшийн тэмдэглэл нэмнэ. 4000 тэмдэгтээс хэтрэхгүй."""
    _require_student(student_id, user)
    note = db.add_note(user["id"], student_id, payload.note.strip())
    return {"ok": True, "note": note}
