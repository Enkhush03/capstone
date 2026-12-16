"""
EarlySense — AI Insights болон /api/predict route.

/ api/predict нь ЗААВАЛ бодит joblib загвараар таамаглана.
Хэрэв загвар ачаалагдаагүй бол 503 буцаана; хуурамч score үүсгэхгүй.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.deps import current_user
from backend.schemas import PredictRequest
from backend.services import db
from backend.utils.security import check_rate_limit
from config import settings
from ml.feature_engineering import FEATURE_COLUMNS, FEATURE_LABELS_MN
from ml.predict import ModelNotReadyError, prediction_service

router = APIRouter(prefix="/api", tags=["insights"])

# Таамаглалын form-ы бүлгүүд. FEATURE_COLUMNS-ийн бүх шинжийг хамарна.
PREDICT_GROUPS = [
    {
        "title": "Ерөнхий идэвх",
        "hint": "Эхний 28 хоногийн нийт идэвх, өдрийн хуваарилалт.",
        "keys": ["total_clicks", "active_days", "inactive_days",
                 "mean_daily_clicks", "max_daily_clicks", "click_std"],
    },
    {
        "title": "Долоо хоногийн идэвх",
        "hint": "Долоо хоног тус бүрийн үйлдэл ба чиг хандлага. Сөрөг утга = буурсан.",
        "keys": ["week_1_clicks", "week_2_clicks", "week_3_clicks", "week_4_clicks",
                 "click_trend_w1_w2", "click_trend_w3_w4", "week34_vs_week12",
                 "activity_decline_ratio"],
    },
    {
        "title": "Сүүлийн 14 хоног",
        "hint": "Сүүлийн хоёр долоо хоногийн идэвх, завсарлага.",
        "keys": ["active_days_last14", "inactive_last14", "last_activity_day",
                 "days_since_last_activity", "max_gap_days", "click_trend_slope"],
    },
    {
        "title": "Үнэлгээ",
        "hint": "28 хоногт дуусах/илгээсэн үнэлгээ, оноо, хоцролт.",
        "keys": ["n_due_28", "n_submitted_28", "missed_28", "submit_rate_28",
                 "avg_score_28", "min_score_28", "weighted_score_28",
                 "late_days_mean", "has_score"],
    },
    {
        "title": "Сургалтын ачаалал",
        "hint": "Кредит ба өмнөх оролдлогын тоо.",
        "keys": ["studied_credits", "num_of_prev_attempts"],
    },
]


def _model_block() -> dict:
    """Загварын үнэлгээ, хязгаарлалтыг UI-д өгөх хэлбэрээр бэлтгэнэ."""
    if not prediction_service.ready:
        return {"available": False, "message": "Загвар ачаалагдаагүй байна."}
    meta = prediction_service.metadata
    selected_key = meta.get("selected_model")
    selected = meta.get("models", {}).get(selected_key, {})
    holdout = selected.get("holdout", {}).get("selected_threshold", {})
    return {
        "available": True,
        "name": meta.get("selected_model_name"),
        "trained_at": meta.get("trained_at"),
        "threshold": meta.get("threshold"),
        "roc_auc": holdout.get("roc_auc"),
        "precision": holdout.get("precision"),
        "recall": holdout.get("recall"),
        "f1": holdout.get("f1"),
        "accuracy": holdout.get("accuracy"),
        "confusion_matrix": holdout.get("confusion_matrix"),
        "dataset_rows": meta.get("dataset", {}).get("rows"),
        "feature_count": len(meta.get("features", [])),
        "global_shap_top": meta.get("global_shap_top", [])[:10],
        "risk_bands": meta.get("risk_bands"),
        "limitations": meta.get("limitations", []),
        "target_definition": meta.get("target_definition"),
        "window_days": meta.get("window_days"),
        "comparison": {
            name: {
                "cv_roc_auc": value.get("cv_roc_auc_mean"),
                "roc_auc": value.get("holdout", {}).get("selected_threshold", {}).get("roc_auc"),
                "recall": value.get("holdout", {}).get("selected_threshold", {}).get("recall"),
                "precision": value.get("holdout", {}).get("selected_threshold", {}).get("precision"),
                "f1": value.get("holdout", {}).get("selected_threshold", {}).get("f1"),
            }
            for name, value in meta.get("models", {}).items()
        },
    }


@router.get("/insights")
def insights(
    student_id: str = Query("", max_length=120),
    user: dict = Depends(current_user),
) -> dict:
    """
    student_id өгвөл тухайн сурагчийн эрсдэл + SHAP + загварын үнэлгээ.
    Өгөхгүй бол зөвхөн загварын ерөнхий мэдээлэл.
    """
    result: dict = {
        "model": _model_block(),
        "risk_bands": {
            "low": f"< {settings.risk_cutoffs()[0]}",
            "moderate": f"{settings.risk_cutoffs()[0]} – {settings.risk_cutoffs()[1]}",
            "high": f"≥ {settings.risk_cutoffs()[1]}",
        },
        "risk_cutoffs": dict(zip(("moderate_at", "high_at"), settings.risk_cutoffs())),
        "risk_band_stats": prediction_service.metadata.get("risk_band_stats") if prediction_service.ready else None,
        "explanation_note_mn": (
            "SHAP утга нь загвар ямар шинжийг хэрхэн жинлэснийг харуулна. "
            "Энэ нь шалтгаан эсвэл онош биш; багш нэмэлт мэдээлэлтэй хамт үнэлнэ."
        ),
    }
    if not student_id:
        return result

    student = db.get_student(student_id, user["id"])
    if student is None:
        raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")
    risk = db.get_latest_risk(student_id)
    result["student"] = {
        "id": student["id"],
        "student_code": student["student_code"],
        "display_name": student["full_name"],
        "course_code": student["course_code"],
        "course_name": student["course_name"],
    }
    result["risk"] = risk
    result["weekly_activity"] = student["weekly_activity"]
    return result


@router.get("/predict/defaults")
def predict_defaults(user: dict = Depends(current_user)) -> dict:
    """
    Багшийн гараар оруулах form-д зориулсан шинжүүд:
    монгол нэршил, сургалтын медиан (анхны утга) болон бүлэглэл.
    """
    defaults = prediction_service.defaults
    return {
        "available": prediction_service.ready,
        "features": [
            {
                "key": key,
                "label_mn": FEATURE_LABELS_MN.get(key, key),
                "default": defaults.get(key, 0.0),
            }
            for key in FEATURE_COLUMNS
        ],
        "groups": PREDICT_GROUPS,
        "risk_cutoffs": dict(zip(("moderate_at", "high_at"), settings.risk_cutoffs())),
        "note": (
            "Утгууд нь сурагчийн эхний 28 хоногийн нэгтгэсэн үзүүлэлт байна. "
            "Оноо нь статистик дохио, онош биш."
        ),
    }


@router.post("/predict")
def predict(payload: PredictRequest, user: dict = Depends(current_user)) -> dict:
    """
    Бодит загвараар эрсдэл тооцно.
    - student_id өгвөл DB-д хадгалсан feature snapshot-ыг ашиглана.
    - features өгвөл шууд feature-ээр тооцно.
    """
    if not check_rate_limit(f"predict:{user['id']}", limit=40, window_seconds=60):
        raise HTTPException(status_code=429, detail="Хэт олон хүсэлт. Түр хүлээнэ үү.")

    if not prediction_service.ready:
        raise HTTPException(
            status_code=503,
            detail="Загвар ачаалагдаагүй. Админ `python -m ml.train_model` ажиллуулна уу.",
        )

    features = payload.features
    student = None
    if payload.student_id:
        student = db.get_student(payload.student_id, user["id"])
        if student is None:
            raise HTTPException(status_code=404, detail="Сурагч олдсонгүй.")
        if not features:
            latest = db.get_latest_risk(payload.student_id)
            features = (latest or {}).get("feature_snapshot") or {}
        if not features:
            raise HTTPException(
                status_code=422,
                detail="Энэ сурагчийн 28 хоногийн feature өгөгдөл олдсонгүй.",
            )
    if not features:
        raise HTTPException(status_code=422, detail="features эсвэл student_id шаардлагатай.")

    try:
        result = prediction_service.predict(features, with_explanation=True)
    except ModelNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if payload.student_id:
        # Түүхий feature-ийг хадгална — цэвэрлэсэн утгыг биш (feedback loop-оос сэргийлнэ).
        saved = db.save_prediction(payload.student_id, result, feature_snapshot=features)
        result["saved_id"] = saved["id"]
        result["student_id"] = payload.student_id
        result["student_code"] = student["student_code"] if student else None
    return result
