"""Cache, few-shot, rubric болон шинэ feature-ийн тест."""
from __future__ import annotations

import csv

import numpy as np
import pandas as pd

from genai import rubric
from genai.assistant import AssistantService
from genai.prompts import build_prompt, minimal_context
from ml.feature_engineering import FEATURE_COLUMNS, KEY, _vle_features

STUDENT = {
    "student_code": "DEMO-000",
    "course_name": "Тест",
    "weekly_activity": [],
    "features": {},
    "prediction": {"risk_score": 0.5, "risk_category": "moderate", "contributing_features": []},
}


def test_few_shot_adds_fictional_example():
    ctx = minimal_context(STUDENT)
    zero = build_prompt("draft_email", "имэйл", ctx)
    few = build_prompt("draft_email", "имэйл", ctx, few_shot=True)
    assert "ЖИШЭЭ ХАРИУЛТ" not in zero
    assert "ЖИШЭЭ ХАРИУЛТ" in few and "ЗОХИОМОЛ" in few


def test_live_reply_is_cached_per_student_and_question(monkeypatch):
    service = AssistantService()
    calls = []
    monkeypatch.setattr(AssistantService, "provider", property(lambda self: "gemini"))

    def fake(prompt, history):
        calls.append(prompt)
        return "**Товч дүгнэлт** Багш та шалгана уу."

    monkeypatch.setattr(service, "_call_gemini", fake)
    first = service.chat("Яагаад эрсдэлтэй вэ?", [], STUDENT)
    second = service.chat("яагаад   эрсдэлтэй вэ?", [], STUDENT)
    assert len(calls) == 1
    assert first["cached"] is False and second["cached"] is True
    # Түүхтэй яриа cache-д орохгүй.
    service.chat("Яагаад эрсдэлтэй вэ?", [{"role": "user", "content": "сайн уу"}], STUDENT)
    assert len(calls) == 2
    # Few-shot нь өөр prompt тул тусдаа cache.
    service.chat("Яагаад эрсдэлтэй вэ?", [], STUDENT, few_shot=True)
    assert len(calls) == 3


def test_max_gap_and_slope_match_reference():
    rows = [("M", "P", 1, d, 1) for d in (2, 3, 10)] + [("M", "P", 2, d, c) for d, c in ((0, 5), (8, 4), (15, 3), (22, 2))]
    vle = pd.DataFrame(rows, columns=KEY + ["date", "total_clicks"])
    out = _vle_features(vle, 28).set_index("id_student")
    # id=1: идэвхтэй 2,3,10 → завсар [2,0,6,17] → 17
    assert out.loc[1, "max_gap_days"] == 17
    # id=2: 0,8,15,22 → завсар [0,7,6,5,5] → 7
    assert out.loc[2, "max_gap_days"] == 7
    weeks = [out.loc[2, f"week_{w}_clicks"] for w in range(1, 5)]
    assert np.isclose(out.loc[2, "click_trend_slope"], np.polyfit(range(4), weeks, 1)[0])
    assert {"max_gap_days", "click_trend_slope"} <= set(FEATURE_COLUMNS)


def test_rubric_summary(tmp_path):
    sheet, key = tmp_path / "s.csv", tmp_path / "k.csv"
    cols = ["item_id", "capability", "teacher_request", "response"] + [
        f"{r}_{c}" for r in rubric.RATERS for c in rubric.CRITERIA
    ]
    with sheet.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerow(["R01", "x", "q", "a"] + [5] * 5 + [4] * 5)   # zero_shot
        w.writerow(["R02", "x", "q", "a"] + [3] * 5 + [3] * 5)   # few_shot
        w.writerow(["R03", "x", "q", "a"] + [""] * 10)           # үнэлээгүй
    with key.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "case_id", "style", "provider"])
        w.writerows([["R01", "G1", "zero_shot", "gemini"], ["R02", "G2", "few_shot", "gemini"], ["R03", "G3", "few_shot", "gemini"]])
    text = rubric.summarize(sheet, key, tmp_path / "r.md")
    assert "Үнэлсэн хариулт: **2/3**" in text
    assert "**4.50**" in text and "**3.00**" in text   # zero_shot 4.5, few_shot 3.0
    assert "0.50" in text                              # дундаж зөрүү: (1 + 0) / 2


def test_offline_reply_uses_percent_and_actionable_suggestions(monkeypatch):
    """Offline хариулт нь оноог хувиар харуулж, дараагийн алхмын санал өгнө."""
    from genai.assistant import AssistantService, OfflineAssistant
    from genai.prompts import minimal_context

    student = {
        "student_code": "DEMO-000",
        "course_name": "Тест",
        "weekly_activity": [
            {"week_number": 1, "activity_count": 50, "login_count": 4,
             "completed_assessments": 1, "missed_assessments": 0},
            {"week_number": 2, "activity_count": 20, "login_count": 2,
             "completed_assessments": 0, "missed_assessments": 1},
        ],
        "features": {"n_due_28": 3, "n_submitted_28": 2, "avg_score_28": 0.75},
        "prediction": {"risk_score": 0.62, "risk_category": "moderate",
                       "contributing_features": []},
    }
    context = minimal_context(student)
    text = OfflineAssistant().reply("explain_prediction", "тайлбарла", context)
    assert "62%" in text and "0.62" not in text
    assert "1 хоцорсон" in text

    service = AssistantService()
    monkeypatch.setattr(AssistantService, "provider", property(lambda self: "offline"))
    result = service.chat("Энэ сурагчтай холбоо тогтоох мессеж бич", [], student)
    assert len(result["suggestions"]) >= 3
    # Загварын anonym код нь мессежийн хүлээн авагчийн нэр болж орохгүй.
    draft = result["reply"].split("**Санал болгож буй арга**", 1)[1]
    assert "DEMO-000" not in draft
    assert "Сайн байна уу" in draft

    plan = service.chat("7 хоногийн дэмжлэгийн төлөвлөгөө гарга", [], student)
    assert "Хоцорсон 1 үнэлгээний" in plan["reply"]
    assert plan["capability"] == "intervention_plan"


def test_xgb_contrib_explainer_matches_shap():
    """Serverless-д shap-гүй ажиллах орлуулагч нь shap.TreeExplainer-тэй ижил утга өгөх ёстой."""
    import json

    import pytest

    shap = pytest.importorskip("shap")
    from config import settings
    from ml.explainability import XGBContribExplainer
    from ml.predict import prediction_service

    prediction_service.load()
    demo = json.loads((settings.data_processed_dir / "demo_students.json").read_text(encoding="utf-8"))
    X = pd.DataFrame([{c: float(demo[0]["features"][c]) for c in FEATURE_COLUMNS}])
    model = prediction_service._model
    expected = np.asarray(shap.TreeExplainer(model).shap_values(X))
    actual = XGBContribExplainer(model).shap_values(X)
    assert np.allclose(np.squeeze(expected), np.squeeze(actual), atol=1e-4)
