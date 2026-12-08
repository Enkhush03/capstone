"""
EarlySense — SHAP тайлбарлах туслах модуль.
Энэ файл нь загварын шийдвэрт аль feature хэрхэн нөлөөлснийг
багшид ойлгомжтой хэлбэрээр тайлбарлана.

АНХААР: SHAP нь статистик холбоо харуулна. Энэ нь шалтгаан (causation)
эсвэл онош биш. UI болон API-д энэ ялгааг үргэлж тодорхой бичнэ.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.feature_engineering import FEATURE_COLUMNS, FEATURE_LABELS_MN


class XGBContribExplainer:
    """
    `shap.TreeExplainer`-ийн орлуулагч: XGBoost-ийн `pred_contribs=True` нь яг ижил
    TreeSHAP утгыг (log-odds) буцаадаг. Сүүлийн багана нь bias тул хасна.
    """

    def __init__(self, model) -> None:
        self._booster = model.get_booster()

    def shap_values(self, X: pd.DataFrame) -> np.ndarray:
        import xgboost as xgb

        return self._booster.predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]


def shap_vector(explainer, row: pd.DataFrame) -> np.ndarray:
    """
    Нэг мөрийн SHAP утгыг нэг хэмжээст массив болгож буцаана.
    shap хувилбараас хамаарч list эсвэл 3 хэмжээст массив ирж болно.
    """
    values = explainer.shap_values(row)
    if isinstance(values, list):
        values = values[1]
    values = np.asarray(values)
    if values.ndim == 3:
        values = values[:, :, 1]
    if values.ndim == 2:
        values = values[0]
    return values


def top_contributions(explainer, features: dict, limit: int = 8) -> list[dict]:
    """
    Оролт: feature-ийн dict.
    Гаралт: |SHAP| утгаар эрэмбэлсэн топ feature-үүд.
    `direction=increase` бол эрсдэлийг нэмэгдүүлж, `decrease` бол бууруулж байна.
    """
    row = pd.DataFrame([{c: float(features.get(c, 0.0)) for c in FEATURE_COLUMNS}])
    values = shap_vector(explainer, row)
    order = np.argsort(np.abs(values))[::-1][:limit]
    items = []
    for i in order:
        feature = FEATURE_COLUMNS[i]
        contribution = float(values[i])
        items.append({
            "feature": feature,
            "label_mn": FEATURE_LABELS_MN.get(feature, feature),
            "value": round(float(row.iloc[0][feature]), 4),
            "shap": round(contribution, 4),
            "direction": "increase" if contribution >= 0 else "decrease",
            "impact_mn": "Эрсдэлийг нэмэгдүүлж байна" if contribution >= 0 else "Эрсдэлийг бууруулж байна",
        })
    return items


def explanation_note_mn() -> str:
    """
    UI-д харуулах заавал хамт явах тайлбар.
    """
    return (
        "Эдгээр утга нь загвар энэ сурагчийн өгөгдлийг хэрхэн жинлэснийг "
        "харуулна. Энэ нь шалтгаан, онош эсвэл ирээдүйн баталгаа биш. "
        "Багш өөрийн мэргэжлийн үнэлгээгээр шийдвэр гаргана."
    )
