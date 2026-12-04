"""
EarlySense — Dashboard болон meta route.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends

from backend.deps import current_user
from backend.services import db
from config import settings
from ml.predict import prediction_service

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
def get_dashboard(user: dict = Depends(current_user)) -> dict:
    """
    Нүүр хуудасны KPI, эрсдэлийн хуваарь, долоо хоногийн чиг хандлага,
    анхааруулга, интервенцийн статус, сүүлийн таамаг.
    """
    return db.dashboard(user["id"])


@router.get("/meta")
def get_meta(user: dict = Depends(current_user)) -> dict:
    """
    UI-д хэрэгтэй системийн мэдээлэл: демо эсэх, загварын нэр, өгөгдлийн эх,
    GenAI provider. Эдгээрийг UI дээр тодорхой харуулна.
    """
    data = db.meta()
    model = {}
    if prediction_service.ready:
        meta = prediction_service.metadata
        selected = meta.get("models", {}).get(meta.get("selected_model"), {})
        holdout = selected.get("holdout", {}).get("selected_threshold", {})
        model = {
            "name": meta.get("selected_model_name"),
            "trained_at": meta.get("trained_at"),
            "threshold": meta.get("threshold"),
            "roc_auc": holdout.get("roc_auc"),
            "recall": holdout.get("recall"),
            "precision": holdout.get("precision"),
            "f1": holdout.get("f1"),
            "features": len(meta.get("features", [])),
            "dataset_rows": meta.get("dataset", {}).get("rows"),
            "dataset": "OULAD (CC BY 4.0)",
        }
    return {
        **data,
        "app": "EarlySense",
        "environment": settings.environment,
        "model": model,
        "genai": {
            "mode": "live" if settings.secret_flags.get("gemini") or settings.secret_flags.get("openai") else "offline",
            "provider": settings.genai_provider,
        },
        "risk_bands": {
            "moderate_at": settings.risk_moderate_at,
            "high_at": settings.risk_high_at,
        },
    }
