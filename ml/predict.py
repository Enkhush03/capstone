"""
EarlySense — prediction service.

Аппликейшн загварыг энэ модулиар дамжуулж ашиглана. Хардкод таамаг БАЙХГҮЙ:
бүх risk_score нь `models/earlysense_model.joblib` файлаас тооцогдоно.

Гол функцууд:
- load_model(): загвар болон metadata-г дискээс уншина.
- predict(features): 0–1 эрсдэлийн score, категори, SHAP тайлбар буцаана.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

from config import settings
from ml.explainability import explanation_note_mn, top_contributions
from ml.feature_engineering import FEATURE_COLUMNS

# Эдгээр feature нь хоёр үеийн зөрүү (чиг хандлага) тул сөрөг утгатай
# байх нь ХЭВИЙН. Жишээ: 2 дахь долоо хоногт 149, 3 дахь долоо хоногт
# 68 үйлдэл байвал `click_trend_w3_w4 = -67` байна. Үүнийг 0 болгож
# хайчлах нь загварын оролтыг гуйвуулж, score/SHAP-ыг буруу болгоно.
SIGNED_FEATURES = frozenset(
    {
        "click_trend_w1_w2",
        "click_trend_w3_w4",
        "week34_vs_week12",
        "click_trend_slope",
    }
)


class ModelNotReadyError(RuntimeError):
    """Загвар хараахан сурагдаагүй үед гарна."""


class PredictionService:
    """Загварыг нэг удаа ачаалж, бүх хүсэлтэд дахин ашиглана."""

    def __init__(self) -> None:
        self._model = None
        self._metadata: dict | None = None
        self._defaults: dict = {}
        self._explainer = None
        self._lock = threading.Lock()

    @property
    def ready(self) -> bool:
        return settings.model_path.exists() and settings.metadata_path.exists()

    def load(self) -> None:
        """Загвар, metadata, SHAP explainer-ийг ачаална (thread-safe)."""
        if not self.ready:
            raise ModelNotReadyError(
                "Загвар олдсонгүй. Эхлээд `python -m ml.train_model` ажиллуулна уу."
            )
        with self._lock:
            if self._model is not None:
                return
            self._model = joblib.load(settings.model_path)
            self._metadata = json.loads(settings.metadata_path.read_text(encoding="utf-8"))
            defaults_path = settings.model_dir / "feature_defaults.json"
            if defaults_path.exists():
                self._defaults = json.loads(defaults_path.read_text(encoding="utf-8"))

            # SHAP TreeExplainer-ийг нэг удаа үүсгэнэ. Дараагийн хүсэлтүүд хурдан.
            try:
                import shap
                self._explainer = shap.TreeExplainer(self._model)
            except ImportError:
                # shap (numba) нь serverless-д хэт том. XGBoost нь ижил TreeSHAP утгыг өөрөө тооцдог.
                from ml.explainability import XGBContribExplainer
                self._explainer = XGBContribExplainer(self._model)

    @property
    def metadata(self) -> dict:
        self.load()
        return self._metadata or {}

    @property
    def defaults(self) -> dict:
        """Сургалтын медиан утгууд — багшийн form-ы анхны утга болгон ашиглана."""
        try:
            self.load()
        except ModelNotReadyError:
            pass
        return dict(self._defaults)

    def _prepare(self, features: dict) -> dict:
        """
        Оролтын утгыг шалгаж, дутууг медианаар дүүргэнэ.
        Зөвхөн сөрөг байх ёсгүй feature-ийг 0 болгож, хэт том утгыг хязгаарлана.
        """
        clean = {}
        for col in FEATURE_COLUMNS:
            value = features.get(col, self._defaults.get(col, 0.0))
            try:
                number = float(value)
            except (TypeError, ValueError):
                number = float(self._defaults.get(col, 0.0))
            if not np.isfinite(number):
                number = float(self._defaults.get(col, 0.0))
            # Тоо хэмжээ, оноо, хоног зэрэг нь сөрөг байж болохгүй.
            # Харин чиг хандлагын зөрүү (SIGNED_FEATURES) сөрөг байж болно.
            if number < 0 and col not in SIGNED_FEATURES:
                number = 0.0
            # Маш том outlier-оос хамгаалж 1 саяар хязгаарлана.
            clean[col] = min(number, 1_000_000.0)
        return clean

    def predict(self, features: dict, with_explanation: bool = True) -> dict:
        """
        Оролт: feature dict (28 хоногийн өгөгдлөөс).
        Гаралт: score, category, threshold, SHAP топ feature, model info.
        """
        self.load()
        assert self._model is not None and self._metadata is not None
        clean = self._prepare(features)
        row = np.array([[clean[c] for c in FEATURE_COLUMNS]], dtype=float)
        score = float(self._model.predict_proba(row)[0, 1])

        moderate_at, high_at = settings.risk_cutoffs()
        if score >= high_at:
            category = "high"
        elif score >= moderate_at:
            category = "moderate"
        else:
            category = "low"

        result = {
            "risk_score": round(score, 4),
            "risk_category": category,
            "at_risk": bool(score >= float(self._metadata.get("threshold", 0.5))),
            "threshold": self._metadata.get("threshold"),
            "model_name": self._metadata.get("selected_model_name", "Unknown"),
            "model_version": self._metadata.get("trained_at"),
            "prediction_date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "features_used": clean,
            "explanation_note_mn": explanation_note_mn(),
        }
        if with_explanation and self._explainer is not None:
            result["contributing_features"] = top_contributions(self._explainer, clean)
        return result


# Апп даяар нэг service instance.
prediction_service = PredictionService()
