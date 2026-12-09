"""
EarlySense — өгөгдөл бэлтгэх модуль.
Энэ файл нь OULAD-ийн эх CSV-үүдийг уншиж, 28 хоногийн feature-тэй
сургалтын хүснэгт үүсгэж, галт тэрэг/тест болгон хуваана.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from config import settings
from ml.feature_engineering import FEATURE_COLUMNS, build_features, dataset_profile, load_raw


def prepare_dataset(
    data_dir: Path | None = None,
    window_days: int | None = None,
    exclude_early_unregistration: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """
    Оролт: datasets.zip-ээс задалсан CSV хавтас.
    Гаралт: (modeling frame, profile) — feature + target бүхий DataFrame.
    """
    data_dir = data_dir or settings.data_raw_dir
    window_days = window_days or settings.prediction_window_days

    if not (data_dir / "studentInfo.csv").exists():
        raise FileNotFoundError(
            f"OULAD өгөгдөл олдсонгүй: {data_dir}. "
            "datasets.zip-ийг data/raw/ руу задална уу."
        )

    raw = load_raw(data_dir)
    frame = build_features(
        info=raw["info"],
        registration=raw["registration"],
        vle=raw["vle"],
        assessments=raw["assessments"],
        student_assessment=raw["student_assessment"],
        courses=raw["courses"],
        window_days=window_days,
        exclude_early_unregistration=exclude_early_unregistration,
    )

    profile = dataset_profile(frame)
    profile["source"] = "OULAD (Open University Learning Analytics Dataset)"
    profile["window_days"] = window_days
    profile["excluded_early_unregistration"] = exclude_early_unregistration
    profile["raw_rows_student_info"] = int(len(raw["info"]))
    profile["raw_rows_vle_28d"] = int(len(raw["vle"]))
    profile["raw_rows_assessments"] = int(len(raw["assessments"]))
    profile["raw_rows_student_assessment"] = int(len(raw["student_assessment"]))
    profile["license"] = "CC BY 4.0 (OULAD, Kuzilek et al. 2017)"
    return frame, profile


def split_dataset(
    frame: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Сурагчаар бүлэглэсэн (grouped) + давхаргат (stratified) хуваалт.

    Яагаад: OULAD-д нэг сурагч (id_student) хэд хэдэн хичээл/семестрт орж болно.
    Мөрөөр нь санамсаргүй хуваавал нэг сурагчийн мөр train болон test хоёуланд
    орж, үнэлгээ хэт өндөр гарна (data leakage). Тиймээс id_student-ээр
    бүлэглэж, нэг сурагч зөвхөн нэг талд орно. Эрсдэлтэй/эрсдэлгүй харьцаа
    аль болох ижил байлгана.
    """
    X = frame[FEATURE_COLUMNS].astype(float)
    y = frame["target"].astype(int)
    groups = frame["id_student"]
    n_splits = max(2, round(1 / test_size))
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    train_idx, test_idx = next(splitter.split(X, y, groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    overlap = set(groups.iloc[train_idx]) & set(groups.iloc[test_idx])
    assert not overlap, f"Сурагч train болон test-д давхар орсон: {len(overlap)}"
    return X_train, X_test, y_train, y_test


if __name__ == "__main__":
    # Гараар ажиллуулах боломжтой: python -m ml.data_preprocessing
    df, prof = prepare_dataset()
    out = settings.data_processed_dir / "modeling_frame.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print("Modeling frame:", out)
    for key, value in prof.items():
        print(f"{key}: {value}")
