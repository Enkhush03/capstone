"""
EarlySense — GenAI assistant route.

AI нь зөвхөн санал өгнө. Эцсийн шийдвэрийг багш гаргана.
Сервер талд API түлхүүр ашиглана; browser руу түлхүүр ГАРАХГҮЙ.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from backend.deps import current_user
from backend.schemas import ChatRequest
from backend.services import db
from backend.utils.security import check_rate_limit
from genai.assistant import GenAIError, assistant_service
from genai.prompts import detect_capability, minimal_class_context

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

# Ангийн тоймд дэлгэрэнгүй (feature, SHAP) өгөх хамгийн эрсдэлтэй сурагчдын тоо.
CLASS_TOP = 8
ACTIVE_SUPPORT = {"planned", "in_progress", "requires_follow_up"}


def _class_context(user_id: str) -> dict:
    """
    Багшийн бүх сурагчийн хураангуй. Жагсаалтыг эрсдэлээр эрэмбэлж авна;
    зөвхөн эхний CLASS_TOP сурагчийн дэлгэрэнгүйг (feature, SHAP) нэмнэ.
    """
    items: list[dict] = []
    page = 1
    while page <= 10:  # 50 × 10 = 500 сурагч хүртэл
        result = db.list_students(user_id, sort="risk_desc", page=page, page_size=50)
        items += result["items"]
        if page >= result["pages"]:
            break
        page += 1
    supported = {
        iv["student_id"] for iv in db.list_interventions(user_id)
        if iv.get("status") in ACTIVE_SUPPORT
    }
    rows = []
    for index, item in enumerate(items):
        row = {
            "student_code": item.get("student_code"),
            "course_code": item.get("course_code"),
            "risk_score": item.get("risk_score"),
            "risk_category": item.get("risk_category"),
            "trend": item.get("trend"),
            "spark": item.get("spark"),
            "activity_only": item.get("activity_only"),
            "supported": item["id"] in supported,
        }
        if index < CLASS_TOP:
            full = db.get_student(item["id"], user_id) or {}
            row["features"] = full.get("features", {})
            row["contributing_features"] = full.get("contributing_features", [])
        rows.append(row)
    return minimal_class_context(rows, top=CLASS_TOP)


def _assistant_student(student: dict) -> dict:
    """DB-ийн профайлыг GenAI-д өгөх минимал хэлбэрт шилжүүлнэ."""
    return {
        "student_code": student["student_code"],
        "course_name": student["course_name"],
        "weekly_activity": student["weekly_activity"],
        "features": student.get("features", {}),
        "prediction": {
            "risk_score": student.get("risk_score"),
            "risk_category": student.get("risk_category"),
            "model_name": student.get("model_name"),
            "threshold": student.get("threshold"),
            "contributing_features": student.get("contributing_features", []),
            "prediction_date": student.get("prediction_date"),
        },
    }


@router.post("/chat")
def chat(payload: ChatRequest, user: dict = Depends(current_user)) -> dict:
    """
    Багшийн мессежид хариулна. 10 минутад 20 хүсэлтээр хязгаарлана
    (API зардал болон abuse-аас хамгаалах).
    """
    if not check_rate_limit(f"chat:{user['id']}", limit=20, window_seconds=600):
        raise HTTPException(
            status_code=429,
            detail="Богино хугацаанд хэт олон асуулт илгээлээ. 10 минутын дараа дахин оролдоно уу.",
        )

    student = None
    if payload.student_id:
        student = db.get_student(payload.student_id, user["id"])
        if student is None:
            raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")

    history = [{"role": m.role, "content": m.content} for m in payload.history]
    capability = payload.capability or detect_capability(
        payload.message,
        has_previous=any(m["role"] == "assistant" for m in history),
        has_student=student is not None,
    )
    # Ангийн хураангуйг зөвхөн хэрэгтэй үед DB-ээс уншина.
    class_context = (
        _class_context(user["id"])
        if student is None or capability == "class_overview" else None
    )
    try:
        result = assistant_service.chat(
            payload.message,
            history,
            _assistant_student(student) if student else None,
            capability=capability,
            class_context=class_context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GenAIError as exc:
        # Провайдерын алдааны дэлгэрэнгүй мэдээллийг browser-т бүү илгээ.
        raise HTTPException(
            status_code=502,
            detail="AI үйлчилгээ түр ажиллахгүй байна. Дараа дахин оролдоно уу.",
        ) from exc
    result["student_id"] = student["id"] if student else None
    return result
