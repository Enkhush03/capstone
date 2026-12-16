"""
EarlySense — API-ийн оролтын схемүүд (Pydantic).

Pydantic нь ирсэн JSON-ыг шалгаж, буруу төрөл/хэт урт утгыг автоматаар
422 алдаа болгоно. Ингэснээр SQL injection, хэт том хүсэлт, буруу өгөгдөл
API давхаргад зогсоно.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

RiskCategory = Literal["low", "moderate", "high"]
InterventionStatus = Literal["planned", "in_progress", "completed", "requires_follow_up"]


class DemoLogin(BaseModel):
    email: str = Field(min_length=3, max_length=200)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)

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
