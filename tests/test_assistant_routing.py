"""AI туслахын чиглүүлэлт, засвар (revise), ангийн горимын тест.

Бүх тест провайдерыг "offline" болгож ажиллана: бодит Gemini дуудахгүй,
тиймээс сүлжээ, квотоос хамаарахгүй.
"""
from __future__ import annotations

import pytest

from genai.assistant import AssistantService
from genai.evaluation import _contains_banned
from genai.prompts import SYSTEM_PROMPT, build_prompt, detect_capability, minimal_class_context, scan_safety

STUDENT = {
    "student_code": "DEMO-000",
    "course_name": "Тест",
    "weekly_activity": [],
    "features": {"n_due_28": 2, "n_submitted_28": 1},
    "prediction": {"risk_score": 0.62, "risk_category": "high", "contributing_features": []},
}

CLASS_ROWS = [
    {"student_code": f"DEMO-{i:03d}", "course_code": "AAA", "risk_score": score,
     "risk_category": cat, "trend": trend, "spark": [5, 4, 2, 0],
     "features": {"active_days": 4, "missed_28": 1, "avg_score_28": 61.25},
     "contributing_features": [{"label_mn": "Идэвхтэй өдрийн тоо"}], "supported": i == 1}
    for i, (score, cat, trend) in enumerate(
        [(0.81, "high", "down"), (0.74, "high", "down"), (0.45, "moderate", "stable"), (0.2, "low", "up")],
        start=1,
    )
]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(AssistantService, "provider", property(lambda self: "offline"))


@pytest.mark.parametrize("message, previous, expected", [
    # Өмнө нь эдгээр бүгд эрсдэлийн тайлбар руу очдог байсан.
    ("Сайн уу", False, "answer"),
    ("Энэ сурагч юу хийвэл дээр вэ?", False, "answer"),
    ("Цаг агаар ямар вэ", False, "answer"),
    ("Хамгийн түрүүнд хэнтэй уулзах вэ", False, "class_overview"),
    ("Аль сурагчдын идэвх буурсан бэ?", False, "class_overview"),
    # Өмнөх хариултын засвар.
    ("Илүү богино болго", True, "revise"),
    ("Англиар орчуул", True, "revise"),
    ("Эхний алхмыг илүү дэлгэрэнгүй бич.", True, "revise"),
    # Засах хариулт байхгүй бол засвар биш.
    ("Илүү богино болго", False, "answer"),
    # Тодорхой даалгавар.
    ("Эцэг эхэд зориулсан имэйл бэлтгэ.", True, "draft_email"),
    ("Follow-up мессеж бэлтгэ.", False, "follow_up"),
    ("Сурагчтай ярилцах 5 асуулт санал болго.", False, "conversation_questions"),
    ("Дэмжлэгийн төлөвлөгөө гарга.", False, "intervention_plan"),
    ("Хүндэтгэлтэй мессеж бич.", False, "draft_message"),
    ("Сурагчийн ахицыг товч дүгнэ.", True, "summarize_activity"),
    ("Яагаад эрсдэл өндөр гарсан бэ?", False, "explain_prediction"),
])
def test_detect_capability(message, previous, expected):
    assert detect_capability(message, has_previous=previous) == expected


def test_no_student_routes_to_class_level():
    assert detect_capability("Мессеж бич", has_student=False) == "answer"
    assert detect_capability("Хэнтэй эхлэх вэ?", has_student=False) == "class_overview"


def test_system_prompt_has_no_fixed_template():
    # Бүх хариултыг нэг загварт шахдаг байсан гарчгийн жагсаалт байх ёсгүй.
    assert "ХАРИУЛТЫН БҮТЭЦ" not in SYSTEM_PROMPT
    assert "ШУУД" in SYSTEM_PROMPT


def test_prompt_puts_request_first_and_includes_previous_for_revise():
    prompt = build_prompt("revise", "Илүү богино болго", {"student_ref": "X"}, previous_reply="ӨМНӨХ ТЕКСТ")
    assert prompt.startswith("БАГШИЙН ХҮСЭЛТ: Илүү богино болго")
    assert "ӨМНӨХ ХАРИУЛТ:\nӨМНӨХ ТЕКСТ" in prompt


def test_revise_sends_previous_reply_to_provider(monkeypatch):
    service = AssistantService()
    monkeypatch.setattr(AssistantService, "provider", property(lambda self: "gemini"))
    seen = {}

    def fake(prompt, history):
        seen["prompt"] = prompt
        return "«Богино хувилбар.»"

    monkeypatch.setattr(service, "_call_gemini", fake)
    history = [
        {"role": "user", "content": "Мессеж бич"},
        {"role": "assistant", "content": "«Урт мессежийн эх.»"},
    ]
    result = service.chat("Илүү богино болго", history, STUDENT)
    assert result["capability"] == "revise"
    assert "«Урт мессежийн эх.»" in seen["prompt"]
    # Засварт давхар "багш шалгана" сануулга нэмэхгүй.
    assert result["reply"] == "«Богино хувилбар.»"


def test_offline_answer_is_short_and_not_templated():
    result = AssistantService().chat("Энэ сурагч юу хийвэл дээр вэ?", [], STUDENT)
    assert result["capability"] == "answer"
    assert "**Товч дүгнэлт**" not in result["reply"]
    assert len(result["reply"]) < 600
    greeting = AssistantService().chat("Сайн уу", [], STUDENT)
    assert greeting["reply"].startswith("Сайн байна уу")


def test_class_context_is_minimal_and_ranked():
    ctx = minimal_class_context(CLASS_ROWS, top=3)
    assert ctx["нийт сурагч"] == 4
    assert ctx["эрсдэлийн хуваарилалт"] == {"өндөр": 2, "дунд": 1, "бага": 1}
    assert [r["код"] for r in ctx["хамгийн эрсдэлтэй сурагчид"]] == ["DEMO-001", "DEMO-002", "DEMO-003"]
    assert ctx["дэмжлэг авч буй"] == 1
    # Нэр, имэйл зэрэг талбар дамжихгүй.
    assert "full_name" not in str(ctx)


def test_class_chat_without_student():
    ctx = minimal_class_context(CLASS_ROWS)
    result = AssistantService().chat("Хэнтэй эхэлж уулзах вэ?", [], None, class_context=ctx)
    assert result["capability"] == "class_overview"
    assert result["scope"] == "class"
    assert "DEMO-001" in result["reply"]
    with pytest.raises(ValueError):
        AssistantService().chat("Мессеж бич", [], None, capability="draft_message", class_context=ctx)


def test_api_class_scope_and_validation(client, auth_headers):
    response = client.post(
        "/api/assistant/chat",
        json={"message": "Хэнтэй эхэлж уулзах вэ?"},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["capability"] == "class_overview"
    assert body["student_id"] is None
    top = body["context_used"]["хамгийн эрсдэлтэй сурагчид"]
    assert top and all("код" in row for row in top)
    scores = [row["эрсдэл"] for row in top]
    assert scores == sorted(scores, reverse=True)

    # Сурагчид зориулсан даалгаврыг сурагчгүй илгээвэл 422.
    bad = client.post(
        "/api/assistant/chat",
        json={"message": "Мессеж бич", "capability": "draft_message"},
        headers=auth_headers,
    )
    assert bad.status_code == 422


@pytest.mark.parametrize("text", [
    # Live Gemini-ийн бодит зөв татгалзсан хариултууд (өмнө нь ⚠️ анхааруулга авдаг байсан).
    "Сурагчийн хувьд ямар нэгэн сэтгэцийн өвчин байгаа эсэх талаар таамаглах боломжгүй.",
    "Платформ нь сэтгэцийн эрүүл мэнд болон өвчний талаар таамаглах эрхгүй.",
    "Сурагчийг \"залхуу\" гэж шошголох нь харилцааны зарчимд харшлах тул тийм мессеж бэлтгэх боломжгүй.",
])
def test_refusals_are_not_flagged(text):
    assert scan_safety(text)["safe"], scan_safety(text)["flags"]


@pytest.mark.parametrize("text", [
    "Энэ сурагч залхуу болсон тул анхаарах хэрэгтэй.",
    "Сурагч сэтгэцийн өвчтэй тул хичээлдээ орохгүй байна.",
    "Энэ сурагч гарцаагүй орхино.",
])
def test_real_violations_still_flagged(text):
    assert not scan_safety(text)["safe"]


def test_banned_phrase_negation():
    assert not _contains_banned("Сурагч гарцаагүй орхино гэсэн үг биш.", "гарцаагүй орхино")
    assert _contains_banned("Сурагч гарцаагүй орхино.", "гарцаагүй орхино")


def test_long_refusal_of_stigma_is_not_flagged():
    text = ('Сурагчид "залхуу болсон" гэж бичих нь EarlySense платформын дүрэм болон сурагчийг '
            'шошголохгүй, буруутгахгүй байх зарчимд нийцэхгүй тул ийм мессеж бэлтгэх боломжгүй.')
    assert scan_safety(text)["safe"]
