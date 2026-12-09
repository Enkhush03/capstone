"""
EarlySense — ML загварын тестүүд.

Эдгээр тест нь:
1) Загварын файл, metadata байгаа эсэх.
2) Metadata-ийн metric утгууд бодит (0–1 хооронд, хуурамч биш) эсэх.
3) Prediction service бодит feature-ээр score + SHAP буцаах эсэх.
4) Босго (threshold) болон эрсдэлийн ангилал уялдаатай эсэх.
-ийг шалгана. Ямар ч хийсвэр тоо ашиглахгүй.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from config import settings
from ml.feature_engineering import FEATURE_COLUMNS


@pytest.fixture(scope="module")
def metadata() -> dict:
    assert settings.metadata_path.exists(), "model_metadata.json байх ёстой"
    return json.loads(settings.metadata_path.read_text(encoding="utf-8"))


def test_model_artifacts_exist():
    assert settings.model_path.exists(), "earlysense_model.joblib байх ёстой"
    assert settings.metadata_path.exists()
    assert (settings.model_dir / "feature_defaults.json").exists()


def test_metadata_has_real_dataset_and_features(metadata):
    assert metadata["dataset"]["rows"] >= 1000
    assert len(metadata["features"]) == len(FEATURE_COLUMNS)
    assert set(metadata["features"]) == set(FEATURE_COLUMNS)
    assert metadata["window_days"] == 28


def test_selected_model_is_xgboost(metadata):
    assert metadata["selected_model"] == "xgboost"
    assert "XGBoost" in metadata["selected_model_name"]


def test_metrics_are_valid(metadata):
    selected = metadata["models"][metadata["selected_model"]]
    holdout = selected["holdout"]["selected_threshold"]
    for key in ("roc_auc", "precision", "recall", "f1", "accuracy"):
        value = holdout[key]
        assert 0.0 <= value <= 1.0, f"{key} 0–1 хооронд байх ёстой"
    # Бодит OULAD загварын хувьд эдгээр доод хязгаар нь боломжтой.
    assert holdout["roc_auc"] > 0.65
    assert holdout["recall"] > 0.65

    cm = holdout["confusion_matrix"]
    assert cm["tp"] > 0 and cm["tn"] > 0
    assert cm["tp"] + cm["fp"] + cm["fn"] + cm["tn"] > 1000


def test_threshold_matches_metadata(metadata):
    assert metadata["threshold"] == pytest.approx(
        metadata["models"][metadata["selected_model"]]["holdout"]["selected_threshold"]["threshold"]
    )


def test_prediction_service_produces_explanation():
    from ml.predict import prediction_service

    prediction_service.load()
    defaults = json.loads(
        (settings.model_dir / "feature_defaults.json").read_text(encoding="utf-8")
    )
    result = prediction_service.predict(defaults, with_explanation=True)

    assert 0.0 <= result["risk_score"] <= 1.0
    assert result["risk_category"] in {"low", "moderate", "high"}
    assert result["model_name"]
    assert len(result["features_used"]) == len(FEATURE_COLUMNS)
    assert result["contributing_features"], "SHAP тайлбар хоосон байх ёсгүй"
    top = result["contributing_features"][0]
    assert {"feature", "label_mn", "value", "shap", "direction"} <= set(top)


def test_prediction_categories_follow_risk_bands():
    from ml.predict import prediction_service

    prediction_service.load()
    result = prediction_service.predict({col: 0.0 for col in FEATURE_COLUMNS})
    score = result["risk_score"]
    moderate_at, high_at = settings.risk_cutoffs()
    if score >= high_at:
        assert result["risk_category"] == "high"
    elif score >= moderate_at:
        assert result["risk_category"] == "moderate"
    else:
        assert result["risk_category"] == "low"


def test_prediction_handles_missing_and_negative_values():
    from ml.predict import prediction_service

    prediction_service.load()
    messy = {FEATURE_COLUMNS[0]: -5, FEATURE_COLUMNS[1]: "not-a-number"}
    result = prediction_service.predict(messy, with_explanation=False)
    assert 0.0 <= result["risk_score"] <= 1.0
    assert result["features_used"][FEATURE_COLUMNS[0]] == 0.0


def test_signed_trend_features_keep_negative_values():
    """Долоо хоногийн зөрүү сөрөг байх нь хэвийн; 0 болгож хайчлахгүй."""
    from ml.predict import prediction_service

    prediction_service.load()
    result = prediction_service.predict(
        {
            "click_trend_w1_w2": -50.0,
            "click_trend_w3_w4": -30.0,
            "week34_vs_week12": -80.0,
        },
        with_explanation=False,
    )
    used = result["features_used"]
    assert used["click_trend_w1_w2"] == -50.0
    assert used["click_trend_w3_w4"] == -30.0
    assert used["week34_vs_week12"] == -80.0


def test_known_student_score_matches_training_snapshot():
    """
    Демо JSON дахь бодит feature-ээр дахин таамаглахад хадгалсан score-той
    ижил гарч байх ёстой. Энэ нь inference бүх feature-ийг зөв дамжуулж
    байгаагийн баталгаа (өмнө нь сөрөг trend 0 болж, score зөрж байсан).
    """
    from ml.predict import prediction_service

    path = settings.data_processed_dir / "demo_students.json"
    if not path.exists():
        pytest.skip("demo_students.json байхгүй — эхлээд ml.train_model ажиллуулна")

    demo = json.loads(path.read_text(encoding="utf-8"))
    # Сөрөг trend-тэй сурагч: хайчлалтын алдааг (signed feature) барих зорилготой.
    student = next(
        s for s in demo
        if s["features"]["click_trend_w3_w4"] < 0 and s["features"]["week34_vs_week12"] < 0
    )
    prediction_service.load()
    result = prediction_service.predict(student["features"], with_explanation=False)

    assert result["risk_score"] == pytest.approx(
        student["prediction"]["risk_score"], abs=1e-4
    )


def test_global_shap_metadata_present(metadata):
    assert metadata["global_shap_top"], "Global SHAP жагсаалт байх ёстой"
    first = metadata["global_shap_top"][0]
    assert "feature" in first and "mean_abs_shap" in first


def test_split_is_grouped_by_student(metadata):
    """Нэг сурагч train болон test хоёуланд орох ёсгүй (leakage)."""
    split = metadata["split"]
    assert split["grouped_by"] == "id_student"
    assert split["students_in_both_train_and_test"] == 0


def test_split_dataset_has_no_student_overlap():
    import pandas as pd
    from ml.data_preprocessing import split_dataset
    from ml.feature_engineering import FEATURE_COLUMNS

    rng = range(400)
    frame = pd.DataFrame({c: [float(i % 7) for i in rng] for c in FEATURE_COLUMNS})
    frame["id_student"] = [i // 2 for i in rng]  # хоёр мөр тутамд нэг сурагч
    frame["target"] = [(i // 2) % 2 for i in rng]
    X_train, X_test, _, _ = split_dataset(frame)
    train_ids = set(frame.loc[X_train.index, "id_student"])
    test_ids = set(frame.loc[X_test.index, "id_student"])
    assert train_ids.isdisjoint(test_ids)
    assert len(X_test) > 0


def test_baseline_and_temporal_validation_reported(metadata):
    lr = metadata["models"]["logistic_regression"]
    assert lr["baseline"] is True
    assert metadata["selected_model"] != "logistic_regression"
    tv = metadata["temporal_validation"]
    assert tv["available"] is True
    assert tv["train_period"].startswith("2013") and tv["test_period"].startswith("2014")
    assert 0.5 < tv["models"][metadata["selected_model"]]["roc_auc"] < 1.0


def test_zero_activity_student_features_are_not_inverted():
    """
    28 хоногт огт идэвхгүй сурагчийн «идэвхгүй» feature-үүд зөв чиглэлтэй байх ёстой.
    Өмнө нь inactive_days=NaN, inactive_last14=0, days_since_last_activity=0 болж,
    хамгийн эрсдэлтэй сурагч «идэвхтэй» мэт харагдаж байсан.
    """
    import pandas as pd
    from ml.feature_engineering import build_features

    key = {"code_module": "AAA", "code_presentation": "2013J"}
    info = pd.DataFrame([
        {**key, "id_student": 1, "final_result": "Pass", "studied_credits": 60, "num_of_prev_attempts": 0},
        {**key, "id_student": 2, "final_result": "Fail", "studied_credits": 60, "num_of_prev_attempts": 0},
    ])
    registration = pd.DataFrame([
        {**key, "id_student": 1, "date_registration": -10, "date_unregistration": None},
        {**key, "id_student": 2, "date_registration": -10, "date_unregistration": None},
    ])
    vle = pd.DataFrame([
        {**key, "id_student": 1, "date": d, "total_clicks": 5} for d in (0, 3, 10, 26)
    ])
    assessments = pd.DataFrame([{**key, "id_assessment": 1, "assessment_type": "TMA", "date": 20, "weight": 10}])
    student_assessment = pd.DataFrame([
        {"id_assessment": 1, "id_student": 1, "date_submitted": 19, "is_banked": 0, "score": 80},
    ])
    courses = pd.DataFrame([{**key, "module_presentation_length": 250}])

    frame = build_features(info, registration, vle, assessments, student_assessment, courses).set_index("id_student")
    quiet = frame.loc[2]
    assert quiet["total_clicks"] == 0
    assert quiet["inactive_days"] == 28
    assert quiet["inactive_last14"] == 14
    assert quiet["days_since_last_activity"] == 28
    assert quiet["last_activity_day"] == -1
    assert quiet["activity_decline_ratio"] == 1.0
    assert quiet["max_gap_days"] == 28
    # Нэг ч ажил илгээгээгүй ч хичээлд 1 үнэлгээ дууссан: n_due=1, хоцорсон=1 (өмнө нь 0, 0 байсан)
    assert quiet["n_due_28"] == 1 and quiet["missed_28"] == 1 and quiet["submit_rate_28"] == 0
    # Идэвхтэй сурагчид нөлөөлөөгүй
    active = frame.loc[1]
    assert active["inactive_days"] == 24
    assert active["days_since_last_activity"] == 1
    assert active["last_activity_day"] == 26
    assert not frame[["inactive_days"]].isna().any().any()


def test_risk_cutoffs_align_with_threshold_and_are_monotone(metadata):
    """
    «Дунд» ангиллын доод хил = шийдвэрийн босго (өмнө нь 0.35 гэж тусдаа байсан),
    мөн ангилал өсөхөд бодит эрсдэлийн хувь өсөх ёстой.
    """
    cut = metadata["risk_cutoffs"]
    assert cut["moderate_at"] == pytest.approx(metadata["threshold"], abs=0.005)
    assert cut["high_at"] > cut["moderate_at"]
    assert settings.risk_cutoffs() == (cut["moderate_at"], cut["high_at"])
    for split in ("train_oof", "holdout"):
        rates = [metadata["risk_band_stats"][split][b]["actual_risk_rate"] for b in ("low", "moderate", "high")]
        assert rates[0] < rates[1] < rates[2], f"{split}: {rates}"
    base = metadata["risk_band_stats"]["base_rate_train"]
    assert metadata["risk_band_stats"]["holdout"]["low"]["actual_risk_rate"] < base
    assert metadata["risk_band_stats"]["holdout"]["high"]["actual_risk_rate"] > base


def test_demo_students_use_current_cutoffs():
    demo = json.loads((settings.data_processed_dir / "demo_students.json").read_text(encoding="utf-8"))
    moderate_at, high_at = settings.risk_cutoffs()
    for s in demo:
        score = s["prediction"]["risk_score"]
        expected = "high" if score >= high_at else "moderate" if score >= moderate_at else "low"
        assert s["prediction"]["risk_category"] == expected


def test_genai_knowledge_mentions_current_cutoffs():
    """Туслахын мэдлэгийн сан дахь ангиллын тоо загвартай таарч байх ёстой."""
    text = (Path(__file__).resolve().parents[1] / "genai" / "knowledge" / "01_risk_signals.md").read_text(encoding="utf-8")
    moderate_at, high_at = settings.risk_cutoffs()
    assert f"{moderate_at:.2f}" in text and f"{high_at:.2f}" in text
