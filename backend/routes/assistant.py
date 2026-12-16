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

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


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

    student = db.get_student(payload.student_id, user["id"])
    if student is None:
        raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")

    history = [{"role": m.role, "content": m.content} for m in payload.history]
    try:
        result = assistant_service.chat(
            payload.message,
            history,
            _assistant_student(student),
            capability=payload.capability,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GenAIError as exc:
        # Провайдерын алдааны дэлгэрэнгүй мэдээллийг browser-т бүү илгээ.
        raise HTTPException(
            status_code=502,
            detail="AI үйлчилгээ түр ажиллахгүй байна. Дараа дахин оролдоно уу.",
        ) from exc
    result["student_id"] = student["id"]
    return result
