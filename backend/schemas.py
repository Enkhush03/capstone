"""
EarlySense — API-ийн оролтын схемүүд (Pydantic).

Pydantic нь ирсэн JSON-ыг шалгаж, буруу төрөл/хэт урт утгыг автоматаар
422 алдаа болгоно. Ингэснээр SQL injection, хэт том хүсэлт, буруу өгөгдөл
API давхаргад зогсоно.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

RiskCategory = Literal["low", "moderate", "high"]
InterventionStatus = Literal["planned", "in_progress", "completed", "requires_follow_up"]


class DemoLogin(BaseModel):
    email: str = Field(min_length=3, max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Имэйл хаягаа оруулна уу.")
        return cleaned


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Нэрээ дор хаяж 2 тэмдэгтээр бичнэ үү.")
        return cleaned

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        local, sep, domain = cleaned.partition("@")
        if not sep or not local or "." not in domain or " " in cleaned:
            raise ValueError("Имэйл хаяг буруу байна.")
        return cleaned

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Нууц үг дор хаяж нэг үсэг, нэг тоо агуулна.")
        return value


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    # Хоосон бол бүх ангийн түвшинд (сурагч сонгоогүй) асууна.
    student_id: Optional[str] = Field(default=None, max_length=120)
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    # UI дээр сонгосон даалгавар; байхгүй бол мессежээс нь тодорхойлно.
    capability: Optional[Literal[
        "answer", "explain_prediction", "draft_message", "draft_email",
        "conversation_questions", "intervention_plan", "follow_up",
        "summarize_activity", "revise", "class_overview",
    ]] = None

    @field_validator("student_id")
    @classmethod
    def blank_student_is_none(cls, value: Optional[str]) -> Optional[str]:
        value = (value or "").strip()
        return value or None

    @field_validator("message")
    @classmethod
    def no_blank_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Мессеж хоосон байна.")
        return value.strip()


class PredictRequest(BaseModel):
    """Сурагчийн ID эсвэл шууд feature илгээж таамаглал авна."""
    student_id: str | None = Field(default=None, max_length=120)
    features: dict[str, float] | None = None


class InterventionCreate(BaseModel):
    student_id: str = Field(min_length=1, max_length=120)
    intervention_type: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5, max_length=4000)
    status: InterventionStatus = "planned"
    follow_up_date: str | None = Field(default=None, max_length=20)


class InterventionUpdate(BaseModel):
    status: InterventionStatus | None = None
    description: str | None = Field(default=None, min_length=5, max_length=4000)
    follow_up_date: str | None = Field(default=None, max_length=20)
    outcome: str | None = Field(default=None, max_length=4000)


class NoteCreate(BaseModel):
    note: str = Field(min_length=2, max_length=4000)


class StudentCreate(BaseModel):
    """Багш шинэ сурагч нэмэхэд шаардагдах талбарууд."""

    student_code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=120)
    course_id: str = Field(min_length=1, max_length=120)
    enrollment_date: str | None = Field(default=None, max_length=40)

    @field_validator("student_code", "full_name")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Утга хоосон байна.")
        return cleaned


class StudentUpdate(BaseModel):
    """Сурагчийн мэдээллийг хэсэгчлэн шинэчлэх (None = өөрчлөхгүй)."""

    student_code: str | None = Field(
        default=None, min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$"
    )
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    course_id: str | None = Field(default=None, min_length=1, max_length=120)
    enrollment_date: str | None = Field(default=None, max_length=40)

    @field_validator("student_code", "full_name")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Утга хоосон байна.")
        return cleaned


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    language: Literal["mn", "en"] = "mn"
    notify_risk: bool = True


# ------------------------------------------------------------------
# Демо сэргээлт: serverless /tmp DB шинэчлэгдэхэд багшийн өөрчлөлтийг
# browser-т хадгалсан хуулбараас буцааж оруулна.
# ------------------------------------------------------------------
_ID = Field(min_length=1, max_length=120)


class RestoreStudent(BaseModel):
    id: str = _ID
    student_code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=120)
    course_id: str = _ID
    enrollment_date: str | None = Field(default=None, max_length=40)
    created_at: str | None = Field(default=None, max_length=40)


class RestoreIntervention(BaseModel):
    id: str = _ID
    student_id: str = _ID
    intervention_type: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=1, max_length=4000)
    status: InterventionStatus = "planned"
    follow_up_date: str | None = Field(default=None, max_length=20)
    outcome: str | None = Field(default=None, max_length=4000)
    created_at: str | None = Field(default=None, max_length=40)


class RestoreNote(BaseModel):
    id: str = _ID
    student_id: str = _ID
    note: str = Field(min_length=1, max_length=4000)
    created_at: str | None = Field(default=None, max_length=40)


class RestoreProfile(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    language: Literal["mn", "en"] = "mn"
    notify_risk: bool = True


class RestoreRequest(BaseModel):
    profile: RestoreProfile | None = None
    students: list[RestoreStudent] = Field(default_factory=list, max_length=300)
    interventions: list[RestoreIntervention] = Field(default_factory=list, max_length=300)
    notes: list[RestoreNote] = Field(default_factory=list, max_length=300)
