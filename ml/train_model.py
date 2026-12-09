"""
EarlySense — ML сургалт ба үнэлгээ.

Гүйцэтгэл:
1. OULAD-аас 28 хоногийн feature бүтээнэ.
2. Random Forest болон XGBoost загварыг сургана.
3. Сурагчаар (id_student) бүлэглэсэн + stratified 80/20 хуваалт, бүлэглэсэн 3-fold CV ашиглана.
   Нэг сурагч train болон test хоёуланд орохгүй (leakage-ээс сэргийлнэ).
3b. Logistic Regression baseline-тай харьцуулж, мөн хугацааны шалгалт
   (2013 онд сургаад 2014 онд шалгах) хийнэ.
4. Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, Confusion Matrix-ийг тооцно.
5. Хамгийн сайн загварыг joblib болгож хадгална.
6. SHAP утгуудыг тооцож, тайлан болон демо өгөгдөл үүсгэнэ.

Энэ скриптийг `python -m ml.train_model` гэж ажиллуулна.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")  # Серверт цонхгүй тул PNG файл үүсгэх горим.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    precision_recall_curve,
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, cross_val_score
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from config import settings
from ml.data_preprocessing import prepare_dataset, split_dataset
from ml.feature_engineering import FEATURE_COLUMNS, FEATURE_LABELS_MN, KEY, load_raw

RANDOM_STATE = 42
# Baseline загварууд: харьцуулалтад орно, гэхдээ deploy хийх загвар болж сонгогдохгүй.
BASELINES = {"logistic_regression"}
REPORT_DIR = settings.reports_dir / "ml_evaluation"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _metrics(y_true: pd.Series, proba: np.ndarray, threshold: float) -> dict:
    """Нэг босго дээр бүх үнэлгээний метрикийг тооцно."""
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, pred)), 4),
        "precision": round(float(precision_score(y_true, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, proba)), 4),
        "pr_auc": round(float(average_precision_score(y_true, proba)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "support": {"negative": int((y_true == 0).sum()), "positive": int((y_true == 1).sum())},
    }


def _best_threshold(y_true: pd.Series, proba: np.ndarray) -> float:
    """F1-ийг хамгийн их болгох босгыг 0.10–0.90 хооронд хайна."""
    best_t, best_f1 = 0.5, -1.0
    for t in np.arange(0.10, 0.91, 0.01):
        score = f1_score(y_true, (proba >= t).astype(int), zero_division=0)
        if score > best_f1:
            best_t, best_f1 = float(t), float(score)
    return round(best_t, 2)


def _build_models(scale_pos_weight: float) -> dict:
    """Хоёр үндсэн загвар + нэг энгийн baseline (Logistic Regression)."""
    return {
        # Baseline: стандартчилсан шугаман загвар. Нарийн загвар үнэхээр
        # илүү юу гэдгийг харуулах хамгийн энгийн шалгуур.
        "logistic_regression": make_pipeline(
            SimpleImputer(strategy="median"),  # зарим feature-д хоосон утга байдаг
            StandardScaler(),
            LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE),
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=400,
            min_samples_leaf=4,
            max_features="sqrt",
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=RANDOM_STATE,
        ),
        "xgboost": XGBClassifier(
            n_estimators=500,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.8,
            min_child_weight=5,
            reg_lambda=1.0,
            scale_pos_weight=scale_pos_weight,
            n_jobs=-1,
            random_state=RANDOM_STATE,
            eval_metric="logloss",
        ),
    }


def _temporal_validation(frame: pd.DataFrame, threshold: float) -> dict:
    """
    Хугацааны шалгалт: хамгийн эртний жилийн семестрүүдээр сургаад, хамгийн
    сүүлийн жилийн семестрүүд дээр шалгана (жишээ нь 2013 → 2014).

    Санамсаргүй хуваалт нь «ирээдүйн» өгөгдлөөс суралцсан гэсэн дүр өгч
    болно. Энэ шалгалт нь шинэ жилийн сурагчид дээр загвар хэр ажилладгийг
    бодитоор харуулна. Босгыг дахин сонгохгүй: үндсэн шалгалтын босгыг
    ашиглана. Мөн 2013-д байсан сурагчийг 2014-ийн тестээс хасна.
    """
    years = sorted(frame["code_presentation"].str[:4].unique())
    if len(years) < 2:
        return {"available": False, "reason": "Хугацааны шалгалтад хоёр өөр жил хэрэгтэй."}
    train_year, test_year = years[0], years[-1]
    year = frame["code_presentation"].str[:4]
    train_mask = year == train_year
    train_students = set(frame.loc[train_mask, "id_student"])
    test_all = year == test_year
    test_mask = test_all & ~frame["id_student"].isin(train_students)

    X_tr, y_tr = frame.loc[train_mask, FEATURE_COLUMNS].astype(float), frame.loc[train_mask, "target"].astype(int)
    X_te, y_te = frame.loc[test_mask, FEATURE_COLUMNS].astype(float), frame.loc[test_mask, "target"].astype(int)
    spw = float((y_tr == 0).sum() / max((y_tr == 1).sum(), 1))

    out_models = {}
    for name, model in _build_models(spw).items():
        model.fit(X_tr, y_tr)
        proba = model.predict_proba(X_te)[:, 1]
        m = _metrics(y_te, proba, threshold)
        out_models[name] = {k: m[k] for k in ("roc_auc", "pr_auc", "accuracy", "precision", "recall", "f1")}
    return {
        "available": True,
        "train_period": f"{train_year} (" + ", ".join(sorted(frame.loc[train_mask, "code_presentation"].unique())) + ")",
        "test_period": f"{test_year} (" + ", ".join(sorted(frame.loc[test_mask, "code_presentation"].unique())) + ")",
        "train_rows": int(train_mask.sum()),
        "test_rows": int(test_mask.sum()),
        "test_rows_before_student_exclusion": int(test_all.sum()),
        "excluded_returning_students_rows": int(test_all.sum() - test_mask.sum()),
        "threshold": threshold,
        "test_positive_rate": round(float(y_te.mean()), 4),
        "models": out_models,
    }


def _plot_comparison(results: dict) -> None:
    """Хоёр загварын метрикийг харьцуулсан баганан диаграм."""
    metrics = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    labels = ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]
    x = np.arange(len(metrics))
    width = 0.8 / len(results)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for i, (name, res) in enumerate(results.items()):
        values = [res["holdout"]["selected_threshold"][m] for m in metrics]
        bars = ax.bar(x + (i - (len(results) - 1) / 2) * width, values, width, label=name)
        ax.bar_label(bars, fmt="%.3f", padding=2, fontsize=7)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score")
    ax.set_title("EarlySense — Model comparison (holdout, selected threshold)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "model_comparison.png", dpi=150)
    plt.close(fig)


def _plot_curves(results: dict, y_test: pd.Series, probas: dict) -> None:
    """ROC болон Precision-Recall муруйг зурна."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for name, proba in probas.items():
        fpr, tpr, _ = roc_curve(y_test, proba)
        axes[0].plot(fpr, tpr, label=f"{name} (AUC={results[name]['holdout']['selected_threshold']['roc_auc']:.3f})")
        prec, rec, _ = precision_recall_curve(y_test, proba)
        axes[1].plot(rec, prec, label=name)
    axes[0].plot([0, 1], [0, 1], "--", color="gray", linewidth=1)
    axes[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC curve")
    axes[0].legend(fontsize=8)
    axes[1].set(xlabel="Recall", ylabel="Precision", title="Precision–Recall curve")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "roc_pr_curves.png", dpi=150)
    plt.close(fig)


def _plot_confusion(results: dict) -> None:
    """Хоёр загварын confusion matrix-ийг зэрэгцүүлнэ."""
    fig, axes = plt.subplots(1, len(results), figsize=(4.6 * len(results), 4))
    for ax, (name, res) in zip(axes, results.items()):
        cm = np.array([
            [res["holdout"]["selected_threshold"]["confusion_matrix"]["tn"],
             res["holdout"]["selected_threshold"]["confusion_matrix"]["fp"]],
            [res["holdout"]["selected_threshold"]["confusion_matrix"]["fn"],
             res["holdout"]["selected_threshold"]["confusion_matrix"]["tp"]],
        ])
        im = ax.imshow(cm, cmap="Blues")
        for (i, j), value in np.ndenumerate(cm):
            ax.text(j, i, str(value), ha="center", va="center", fontsize=14,
                    color="white" if value > cm.max() / 2 else "black")
        ax.set_xticks([0, 1], ["Pred. support", "Pred. at-risk"])
        ax.set_yticks([0, 1], ["Actual no", "Actual yes"])
        ax.set_title(name)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle("Confusion matrices — holdout set")
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "confusion_matrices.png", dpi=150)
    plt.close(fig)


def _shap_values(explainer, X: pd.DataFrame) -> np.ndarray:
    """SHAP хувилбаруудыг нэг хэмжээст (эрсдэл нэмэгдүүлэх чиглэл) болгоно."""
    values = explainer.shap_values(X)
    if isinstance(values, list):  # Хуучин API: [class0, class1]
        values = values[1]
    values = np.asarray(values)
    if values.ndim == 3:  # (n, features, classes)
        values = values[:, :, 1]
    return values


def _plot_shap(explainer, X_sample: pd.DataFrame) -> list[dict]:
    """Глобал SHAP ач холбогдлыг зурж, топ feature-үүдийг буцаана."""
    values = _shap_values(explainer, X_sample)
    mean_abs = np.abs(values).mean(axis=0)
    order = np.argsort(mean_abs)[::-1][:15]
    top = [
        {
            "feature": FEATURE_COLUMNS[i],
            "label_mn": FEATURE_LABELS_MN.get(FEATURE_COLUMNS[i], FEATURE_COLUMNS[i]),
            "mean_abs_shap": round(float(mean_abs[i]), 4),
        }
        for i in order
    ]
    fig, ax = plt.subplots(figsize=(9, 6))
    names = [FEATURE_LABELS_MN.get(FEATURE_COLUMNS[i], FEATURE_COLUMNS[i]) for i in order][::-1]
    vals = [mean_abs[i] for i in order][::-1]
    ax.barh(names, vals, color="#142D4E")
    ax.set_xlabel("mean |SHAP value|")
    ax.set_title("Global feature importance (SHAP)")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "shap_summary.png", dpi=150)
    plt.close(fig)
    return top


def _per_row_shap(explainer, row: pd.DataFrame) -> list[dict]:
    """Нэг сурагчийн SHAP хувь нэмрийг топ 8 болгож буцаана."""
    values = _shap_values(explainer, row)[0]
    order = np.argsort(np.abs(values))[::-1][:8]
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


HIGH_BAND_TARGET_PRECISION = 0.75


def _risk_cutoffs(y_true: pd.Series, oof: np.ndarray, threshold: float) -> dict:
    """
    Эрсдэлийн ангиллын хилийг train-ийн out-of-fold таамгаас гаргана.

    - moderate_at = шийдвэрийн босго. Ингэснээр «эрсдэлтэй гэж тэмдэглэгдсэн»
      (score >= босго) = «дунд эсвэл өндөр». Өмнө нь 0.35 гэж тусдаа сонгосон
      байсан тул босго «дунд» ангилалын дундуур орж байсан.
    - high_at = score >= high_at үед бодит эрсдэлийн хувь (precision) нь
      HIGH_BAND_TARGET_PRECISION-д хүрэх хамгийн бага хил (0.01 алхмаар).
    Test өгөгдлийг ашиглахгүй.
    """
    y = np.asarray(y_true)
    high_at = None
    for cut in np.arange(round(threshold + 0.05, 2), 0.96, 0.01):
        mask = oof >= cut
        if mask.sum() >= 50 and y[mask].mean() >= HIGH_BAND_TARGET_PRECISION:
            high_at = round(float(cut), 2)
            break
    if high_at is None:  # нөхцөл хангагдахгүй бол хуучин хил
        high_at = max(round(threshold + 0.2, 2), settings.risk_high_at)
    return {
        "moderate_at": round(float(threshold), 2),
        "high_at": high_at,
        "high_band_target_precision": HIGH_BAND_TARGET_PRECISION,
        "derived_from": "train out-of-fold таамаг (сурагчаар бүлэглэсэн CV)",
    }


def _risk_category(score: float, cutoffs: dict) -> str:
    """Score-г UI-д ашиглах 3 түвшин болгоно."""
    if score >= cutoffs["high_at"]:
        return "high"
    if score >= cutoffs["moderate_at"]:
        return "moderate"
    return "low"


def _band_stats(y_true, scores: np.ndarray, cutoffs: dict) -> dict:
    """Ангилал тус бүрийн хувь ба бодит эрсдэлтэй сурагчийн хувь."""
    y = np.asarray(y_true)
    cats = np.array([_risk_category(float(v), cutoffs) for v in scores])
    out = {}
    for name in ("low", "moderate", "high"):
        mask = cats == name
        out[name] = {
            "share": round(float(mask.mean()), 4),
            "actual_risk_rate": round(float(y[mask].mean()), 4) if mask.any() else None,
            "n": int(mask.sum()),
        }
    return out


def _build_demo_students(
    cutoffs: dict,
    frame: pd.DataFrame,
    test_idx: pd.Index,
    probas: np.ndarray,
    explainer,
    model_name: str,
    threshold: float,
    raw: dict,
) -> list[dict]:
    """
    Тестийн бодит мөрүүдээс 72 сурагч сонгож, бодит загварын таамаг болон
    SHAP тайлбартай демо профайл үүсгэнэ. Эдгээр нь зохиомол таамаг БИШ.
    """
    test_frame = frame.loc[test_idx].reset_index(drop=True)
    test_frame["risk_score"] = probas
    test_frame["risk_category"] = test_frame["risk_score"].map(lambda v: _risk_category(float(v), cutoffs))

    picked = []
    for cat, n in [("high", 24), ("moderate", 24), ("low", 24)]:
        subset = test_frame[test_frame["risk_category"] == cat]
        if len(subset) > n:
            subset = subset.sample(n, random_state=RANDOM_STATE)
        picked.append(subset)
    demo = pd.concat(picked).drop_duplicates(subset=KEY).reset_index(drop=True)

    # SHAP-ийг бүх демо сурагчид нэг дор тооцно (хурдан).
    shap_matrix = _shap_values(explainer, demo[FEATURE_COLUMNS].astype(float))

    # Долоо хоног тутмын идэвх + үнэлгээний мэдээллийг эх өгөгдлөөс авна.
    vle = raw["vle"][raw["vle"]["date"] < settings.prediction_window_days].copy()
    vle["week_number"] = (vle["date"] // 7 + 1).clip(1, 4)
    vle_week = vle.groupby(KEY + ["week_number"]).agg(
        login_count=("date", "nunique"),
        activity_count=("total_clicks", "sum"),
    ).reset_index()

    asm = raw["assessments"][raw["assessments"]["date"] < settings.prediction_window_days].copy()
    asm["week_number"] = (asm["date"] // 7 + 1).clip(1, 4)
    sa = raw["student_assessment"].merge(
        asm[["id_assessment", "code_module", "code_presentation", "assessment_type", "date", "weight", "week_number"]],
        on="id_assessment", how="inner",
    )
    sa = sa[sa["date_submitted"] < settings.prediction_window_days].copy()
    subs_by_week = sa.groupby(KEY + ["week_number"]).agg(
        completed=("id_assessment", "nunique"),
        avg_score=("score", "mean"),
    ).reset_index()
    due_by_week = asm.groupby(["code_module", "code_presentation", "week_number"]).agg(
        due=("id_assessment", "nunique")
    ).reset_index()

    reg = raw["registration"][KEY + ["date_registration", "date_unregistration"]].copy()

    out: list[dict] = []
    for pos, row in demo.iterrows():
        key = tuple(row[k] for k in KEY)
        student_id = f"oulad-{row['code_module'].lower()}-{row['code_presentation'].lower()}-{int(row['id_student'])}"
        course_code = f"{row['code_module']}-{row['code_presentation']}"
        weekly = []
        for week in range(1, 5):
            q = vle_week[(vle_week["code_module"] == row["code_module"]) &
                         (vle_week["code_presentation"] == row["code_presentation"]) &
                         (vle_week["id_student"] == row["id_student"]) &
                         (vle_week["week_number"] == week)]
            dq = due_by_week[(due_by_week["code_module"] == row["code_module"]) &
                             (due_by_week["code_presentation"] == row["code_presentation"]) &
                             (due_by_week["week_number"] == week)]
            sq = subs_by_week[(subs_by_week["code_module"] == row["code_module"]) &
                              (subs_by_week["code_presentation"] == row["code_presentation"]) &
                              (subs_by_week["id_student"] == row["id_student"]) &
                              (subs_by_week["week_number"] == week)]
            login_count = int(q["login_count"].iloc[0]) if len(q) else 0
            activity_count = int(q["activity_count"].iloc[0]) if len(q) else 0
            completed = int(sq["completed"].iloc[0]) if len(sq) else 0
            due = int(dq["due"].iloc[0]) if len(dq) else 0
            weekly.append({
                "week_number": week,
                "login_count": login_count,
                "activity_count": activity_count,
                "completed_assessments": completed,
                "missed_assessments": max(due - completed, 0),
                # OULAD-д жинхэнэ ирц байхгүй. Идэвхтэй өдрийн хувийг proxy болгоно.
                "attendance_rate": round(login_count / 7 * 100, 1),
                "recorded_at": _now(),
            })

        # Тухайн сурагчийн эхний 28 хоногийн үнэлгээний дэлгэрэнгүй жагсаалт.
        ass_rows = sa[(sa["code_module"] == row["code_module"]) &
                      (sa["code_presentation"] == row["code_presentation"]) &
                      (sa["id_student"] == row["id_student"])].sort_values("date")
        assessments = []
        for _, a in ass_rows.iterrows():
            assessments.append({
                "assessment_id": str(a["id_assessment"]),
                "type": str(a["assessment_type"]),
                "due_day": int(a["date"]),
                "submitted_day": int(a["date_submitted"]),
                "score": None if pd.isna(a["score"]) else float(a["score"]),
                "weight": None if pd.isna(a["weight"]) else float(a["weight"]),
                "status": "submitted",
            })

        reg_row = reg[(reg["code_module"] == row["code_module"]) &
                      (reg["code_presentation"] == row["code_presentation"]) &
                      (reg["id_student"] == row["id_student"])]
        reg_day = None
        if len(reg_row) and pd.notna(reg_row["date_registration"].iloc[0]):
            reg_day = int(reg_row["date_registration"].iloc[0])

        shap_row = shap_matrix[pos]
        order = np.argsort(np.abs(shap_row))[::-1][:8]
        contributions = []
        for i in order:
            feature = FEATURE_COLUMNS[i]
            value = float(row[feature])
            contribution = float(shap_row[i])
            contributions.append({
                "feature": feature,
                "label_mn": FEATURE_LABELS_MN.get(feature, feature),
                "value": round(value, 4),
                "shap": round(contribution, 4),
                "direction": "increase" if contribution >= 0 else "decrease",
                "impact_mn": "Эрсдэлийг нэмэгдүүлж байна" if contribution >= 0 else "Эрсдэлийг бууруулж байна",
            })

        out.append({
            "id": student_id,
            "student_code": f"OULAD-{int(row['id_student'])}",
            "display_name": f"Сурагч {int(row['id_student'])}",
            "course_code": course_code,
            "course_name": f"Модуль {row['code_module']} ({row['code_presentation']})",
            "enrollment_day": reg_day,
            "weekly_activity": weekly,
            "assessments": assessments,
            "features": {c: round(float(row[c]), 4) for c in FEATURE_COLUMNS},
            "prediction": {
                "risk_score": round(float(row["risk_score"]), 4),
                "risk_category": row["risk_category"],
                "model_name": model_name,
                "threshold": round(float(threshold), 4),
                "prediction_date": _now(),
                "contributing_features": contributions,
            },
            # Зөвхөн дотоод үнэлгээнд; UI-д харуулахгүй.
            "_ground_truth": row["final_result"],
        })
    return out


def train() -> dict:
    """Бүх ML pipeline-ийг ажиллуулж, тайлан болон загварыг хадгална."""
    print("[1/6] Өгөгдөл бэлтгэж байна...")
    frame, profile = prepare_dataset()
    settings.data_processed_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(settings.data_processed_dir / "modeling_frame.csv", index=False, encoding="utf-8-sig")
    print("      мөр:", profile["rows"], "| эерэг хувь:", profile["target_positive_rate"])

    X_train, X_test, y_train, y_test = split_dataset(frame)
    scale_pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))
    models = _build_models(scale_pos_weight)
    # Сурагчаар бүлэглэсэн CV: нэг сурагчийн мөрүүд fold хооронд хуваагдахгүй.
    groups_train = frame.loc[X_train.index, "id_student"]
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    n_overlap = len(set(groups_train) & set(frame.loc[X_test.index, "id_student"]))
    print(f"      train/test дундах сурагч: {n_overlap} (0 байх ёстой)")

    results: dict = {}
    probas: dict = {}
    fitted: dict = {}
    print("[2/6] Загваруудыг сургаж, сурагчаар бүлэглэсэн 3-fold CV хийж байна...")
    for name, model in models.items():
        cv_scores = cross_val_score(model, X_train, y_train, cv=cv, groups=groups_train, scoring="roc_auc", n_jobs=-1)
        model.fit(X_train, y_train)
        proba = model.predict_proba(X_test)[:, 1]
        fitted[name], probas[name] = model, proba
        results[name] = {
            "baseline": name in BASELINES,
            "cv_roc_auc_mean": round(float(cv_scores.mean()), 4),
            "cv_roc_auc_std": round(float(cv_scores.std()), 4),
            "holdout": {
                "at_0_5": _metrics(y_test, proba, 0.5),
                "selected_threshold": None,
            },
        }
        print(f"      {name}: CV ROC-AUC={cv_scores.mean():.4f}")

    # Загвар сонголт: CV ROC-AUC. Тэнцвэртэй үед recall-ийг илүүд үзнэ.
    candidates = [n for n in results if n not in BASELINES]
    best_name = max(candidates, key=lambda n: (results[n]["cv_roc_auc_mean"], results[n]["holdout"]["at_0_5"]["recall"]))
    best_model = fitted[best_name]

    print("[3/6] Босго болон holdout үнэлгээ...")
    # Босгыг зөвхөн train дээрх out-of-fold таамагаар сонгоно (test-ийг харахгүй).
    oof = cross_val_predict(best_model, X_train, y_train, cv=cv, groups=groups_train, method="predict_proba", n_jobs=-1)[:, 1]
    threshold = _best_threshold(y_train, oof)
    cutoffs = _risk_cutoffs(y_train, oof, threshold)
    band_stats = {
        "train_oof": _band_stats(y_train, oof, cutoffs),
        "holdout": _band_stats(y_test, probas[best_name], cutoffs),
        "base_rate_train": round(float(y_train.mean()), 4),
    }
    print(f"      босго {threshold} | ангиллын хил: дунд >= {cutoffs['moderate_at']}, өндөр >= {cutoffs['high_at']}")
    for name in results:
        results[name]["holdout"]["selected_threshold"] = _metrics(y_test, probas[name], threshold)
    results[best_name]["selected"] = True
    results[best_name]["selection_reason"] = (
        "Baseline-ээс (Logistic Regression) тусад нь, үндсэн загваруудаас CV ROC-AUC "
        "хамгийн өндрийг сонгосон (сурагчаар бүлэглэсэн CV). F1-ийг хамгийн их болгох босгыг train-ийн "
        "out-of-fold таамагаар сонгосон. Test өгөгдөл босго сонгоход ашиглагдаагүй."
    )

    print("      Хугацааны шалгалт (эртний жилээр сургаад сүүлийн жилээр шалгана)...")
    temporal = _temporal_validation(frame, threshold)
    if temporal.get("available"):
        print("      " + temporal["train_period"], "->", temporal["test_period"],
              "| XGB AUC:", temporal["models"]["xgboost"]["roc_auc"])

    print("[4/6] SHAP тайлбар тооцож байна...")
    # SHAP-д зориулж тестийн 400 мөрийг тогтвортой сонгоно.
    sample_n = min(400, len(X_test))
    X_sample = X_test.sample(sample_n, random_state=RANDOM_STATE)
    # XGBoost дээр TreeExplainer хурдан. Random Forest сонгогдвол мөн ажиллана.
    explainer = shap.TreeExplainer(best_model)
    global_shap = _plot_shap(explainer, X_sample)

    print("[5/6] Тайлан, диаграм хадгалж байна...")
    _plot_comparison(results)
    _plot_curves(results, y_test, probas)
    _plot_confusion(results)

    model_name_map = {"random_forest": "Random Forest Classifier", "xgboost": "XGBoost Classifier"}
    metadata = {
        "project": "EarlySense",
        "trained_at": _now(),
        "dataset": profile,
        "window_days": settings.prediction_window_days,
        "target_definition": "final_result ∈ {Fail, Withdrawn} → 1; Pass, Distinction → 0",
        "exclusion": "28 хоногийн дотор бүртгэлээс гарсан сурагчдыг сургалт/тестээс хассан",
        "split": {
            "train_rows": int(len(X_train)), "test_rows": int(len(X_test)), "test_size": 0.2,
            "stratified": True, "grouped_by": "id_student",
            "method": "StratifiedGroupKFold(5), нэг fold-ыг test болгосон",
            "students_in_both_train_and_test": n_overlap,
            "train_students": int(groups_train.nunique()),
            "test_students": int(frame.loc[X_test.index, "id_student"].nunique()),
            "cv": "StratifiedGroupKFold(3) by id_student",
            "random_state": RANDOM_STATE,
        },
        "temporal_validation": temporal,
        "features": FEATURE_COLUMNS,
        "feature_labels_mn": FEATURE_LABELS_MN,
        "models": results,
        "selected_model": best_name,
        "selected_model_name": model_name_map[best_name],
        "threshold": threshold,
        "risk_cutoffs": cutoffs,
        "risk_band_stats": band_stats,
        "risk_bands": {
            "low": f"score < {cutoffs['moderate_at']}",
            "moderate": f"{cutoffs['moderate_at']} ≤ score < {cutoffs['high_at']}",
            "high": f"score ≥ {cutoffs['high_at']}",
        },
        "global_shap_top": global_shap,
        "limitations": [
            "OULAD нь нээлттэй их сургуулийн өгөгдөл бөгөөд Монголын сургуулийн сурагчдыг төлөөлөхгүй.",
            "OULAD-д жинхэнэ ирцийн мэдээлэл байхгүй тул идэвхтэй өдрийн хувийг proxy болгосон.",
            "Загварын оноо нь магадлал эсвэл онош биш; зөвхөн эрсдэлийн дохио.",
            "28 хоногийн дотор сургуулиа орхисон тохиолдлыг хассан тул бодит орчны бүх тохиолдлыг төлөөлөхгүй.",
            "2020 оноос өмнөх өгөгдөл тул одоогийн суралцах зан үйлд шууд шилжихгүй.",
        ],
    }
    (REPORT_DIR / "metrics.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(fitted["random_forest"], settings.model_dir / "random_forest.joblib")
    joblib.dump(fitted["xgboost"], settings.model_dir / "xgboost.joblib")
    joblib.dump(best_model, settings.model_path)
    settings.metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Гарын үсэг: /api/predict-д хэсэгчилсэн input ирэхэд ашиглах медиан.
    defaults = X_train.median(numeric_only=True).round(4).to_dict()
    (settings.model_dir / "feature_defaults.json").write_text(
        json.dumps(defaults, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("[6/6] Демо сурагчдын бодит таамаг + SHAP үүсгэж байна...")
    raw = load_raw(settings.data_raw_dir)
    demo = _build_demo_students(
        cutoffs=cutoffs,
        frame=frame,
        test_idx=X_test.index,
        probas=probas[best_name],
        explainer=explainer,
        model_name=model_name_map[best_name],
        threshold=threshold,
        raw=raw,
    )
    (settings.data_processed_dir / "demo_students.json").write_text(
        json.dumps(demo, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    _write_markdown_report(metadata, results, best_name)
    _write_slide_numbers(metadata, results, best_name)
    print("Дууслаа. Загвар:", settings.model_path)
    print("Тайлан:", REPORT_DIR / "evaluation.md")
    return metadata


def _write_markdown_report(metadata: dict, results: dict, best_name: str) -> None:
    """Хүн уншихад хялбар ML тайланг Markdown болгож бичнэ."""
    lines = [
        "# EarlySense — ML evaluation report",
        "",
        f"- Огноо: `{metadata['trained_at']}`",
        f"- Өгөгдөл: OULAD (CC BY 4.0), {metadata['dataset']['rows']:,} мөр",
        f"- 28 хоногийн цонх: `{metadata['window_days']}` хоног",
        f"- Зорилтот: {metadata['target_definition']}",
        f"- Сонгосон загвар: **{metadata['selected_model_name']}**",
        f"- Босго: `{metadata['threshold']}`",
        "",
        "## Загварын харьцуулалт (holdout)",
        "",
        "| Загвар | CV ROC-AUC | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, res in results.items():
        m = res["holdout"]["selected_threshold"]
        lines.append(
            f"| {name}{' (baseline)' if res.get('baseline') else ''} | {res['cv_roc_auc_mean']:.4f} | {m['accuracy']:.4f} | "
            f"{m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | "
            f"{m['roc_auc']:.4f} | {m['pr_auc']:.4f} |"
        )
    sp = metadata["split"]
    gain = results[best_name]["holdout"]["selected_threshold"]["roc_auc"] - results["logistic_regression"]["holdout"]["selected_threshold"]["roc_auc"]
    lines += [
        "",
        "## Хуваалт: сурагчаар бүлэглэсэн",
        "",
        f"- Арга: {sp['method']}; CV: {sp['cv']}.",
        f"- Train: {sp['train_rows']:,} мөр ({sp['train_students']:,} сурагч), "
        f"test: {sp['test_rows']:,} мөр ({sp['test_students']:,} сурагч).",
        f"- Train болон test хоёуланд орсон сурагч: **{sp['students_in_both_train_and_test']}** "
        "(нэг сурагч зөвхөн нэг талд орсон тул leakage байхгүй).",
        "",
        "## Baseline: Logistic Regression",
        "",
        f"- Стандартчилсан Logistic Regression holdout ROC-AUC "
        f"**{results['logistic_regression']['holdout']['selected_threshold']['roc_auc']:.4f}**, "
        f"сонгосон {best_name} **{results[best_name]['holdout']['selected_threshold']['roc_auc']:.4f}** "
        f"(зөрүү **{gain:+.4f}**).",
        ("- Зөрүү өчүүхэн (CV-ийн стандарт хазайлтаас бага): энгийн Logistic Regression хангалттай сайн. "
         "XGBoost-ийг зөвхөн «үндсэн загваруудын» дундаас CV ROC-AUC хамгийн өндрөөр нь сонгосон; "
         "загвараа энгийн болгох нь үндэслэлтэй сонголт."
         if gain < 0.01 else
         "- Зөрүү бага: шугаман baseline аль хэдийн хүчтэй тул нарийн загварын давуу тал хязгаарлагдмал."
         if gain < 0.03 else "- Нарийн загвар baseline-ээс тодорхой илүү."),
    ]
    tv = metadata.get("temporal_validation", {})
    if tv.get("available"):
        lines += [
            "",
            "## Хугацааны шалгалт",
            "",
            f"- Сургалт: {tv['train_period']} ({tv['train_rows']:,} мөр) → шалгалт: {tv['test_period']} "
            f"({tv['test_rows']:,} мөр, өмнөх жилд байсан сурагчийн {tv['excluded_returning_students_rows']:,} мөрийг хассан).",
            f"- Босго өөрчлөгдөөгүй: `{tv['threshold']}`.",
            "",
            "| Загвар | ROC-AUC | PR-AUC | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for name, m in tv["models"].items():
            lines.append(f"| {name} | {m['roc_auc']:.4f} | {m['pr_auc']:.4f} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} |")
        drop = results[best_name]["holdout"]["selected_threshold"]["roc_auc"] - tv["models"][best_name]["roc_auc"]
        lines += ["", f"- {best_name}-ийн ROC-AUC шинэ жилд үндсэн holdout-оос **{drop:.4f}**-аар буурсан. Энэ бол бодит орчинд хүлээх тоонд илүү ойр."]
    bs = metadata["risk_band_stats"]
    cut = metadata["risk_cutoffs"]
    lines += [
        "",
        "## Эрсдэлийн ангилал",
        "",
        f"- Дунд: score ≥ **{cut['moderate_at']}** (= шийдвэрийн босго), өндөр: score ≥ **{cut['high_at']}** "
        f"(train OOF precision ≥ {cut['high_band_target_precision']}). Хилийг train-ийн out-of-fold таамгаас гаргасан.",
        f"- Суурь түвшин (бодит эрсдэлтэй сурагчийн хувь, train): **{bs['base_rate_train']:.1%}**.",
        "",
        "| Ангилал | Train OOF: хувь / бодит эрсдэл | Holdout: хувь / бодит эрсдэл |",
        "|---|---:|---:|",
    ] + [
        f"| {name} | {bs['train_oof'][name]['share']:.1%} / {bs['train_oof'][name]['actual_risk_rate']:.1%} | "
        f"{bs['holdout'][name]['share']:.1%} / {bs['holdout'][name]['actual_risk_rate']:.1%} |"
        for name in ("low", "moderate", "high")
    ] + [
        "",
        "- «Дунд» ангилал нь суурь түвшинтэй ойролцоо: загвар энд тодорхой дүгнэлт өгөхгүй, "
        "харин «бага» ба «өндөр» нь жинхэнэ ялгаатай.",
        "",
        "## Сонголтын үндэслэл",
        "",
        results[best_name]["selection_reason"],
        "",
        "## Confusion matrix (сонгосон босго)",
        "",
    ]
    for name, res in results.items():
        cm = res["holdout"]["selected_threshold"]["confusion_matrix"]
        lines.append(f"- **{name}**: TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}")
    lines += [
        "",
        "## Глобал SHAP топ 10",
        "",
        "| Feature | Монгол нэр | mean |SHAP| |",
        "|---|---|---:|",
    ]
    for item in metadata["global_shap_top"][:10]:
        lines.append(f"| `{item['feature']}` | {item['label_mn']} | {item['mean_abs_shap']:.4f} |")
    lines += [
        "",
        "## Хязгаарлалт",
        "",
    ] + [f"- {item}" for item in metadata["limitations"]] + [
        "",
        "## График файлууд",
        "",
        "- `model_comparison.png`",
        "- `roc_pr_curves.png`",
        "- `confusion_matrices.png`",
        "- `shap_summary.png`",
    ]
    (REPORT_DIR / "evaluation.md").write_text("\n".join(lines), encoding="utf-8")


def _write_slide_numbers(metadata: dict, results: dict, best_name: str) -> None:
    """Слайдад шууд хуулах товч тоонууд (`slide_numbers.md`)."""
    sel = results[best_name]["holdout"]["selected_threshold"]
    lr = results["logistic_regression"]["holdout"]["selected_threshold"]
    sp = metadata["split"]
    tv = metadata.get("temporal_validation", {})
    cm = sel["confusion_matrix"]
    fp_rate = cm["fp"] / max(cm["fp"] + cm["tn"], 1)
    lines = [
        "# Слайдад оруулах тоонууд",
        "",
        "Эх сурвалж: `python -m ml.train_model` (энэ файл автоматаар үүснэ).",
        "",
        "| Шалгуур | Утга |",
        "|---|---|",
        f"| Өгөгдөл | OULAD, {metadata['dataset']['rows']:,} мөр, эерэг хувь {metadata['dataset']['target_positive_rate']} |",
        f"| Хуваалт | Сурагчаар бүлэглэсэн 80/20 (дундах сурагч {sp['students_in_both_train_and_test']}) |",
        f"| Сонгосон загвар | {metadata['selected_model_name']}, босго {metadata['threshold']} |",
        f"| CV ROC-AUC (бүлэглэсэн) | {results[best_name]['cv_roc_auc_mean']:.4f} ± {results[best_name]['cv_roc_auc_std']:.4f} |",
        f"| Holdout ROC-AUC | {sel['roc_auc']:.4f} |",
        f"| Holdout Recall / Precision / F1 | {sel['recall']:.4f} / {sel['precision']:.4f} / {sel['f1']:.4f} |",
        f"| Baseline (Logistic Regression) ROC-AUC | {lr['roc_auc']:.4f} (зөрүү {sel['roc_auc'] - lr['roc_auc']:+.4f}) |",
        f"| Хуурамч дохионы хувь (FP / бодит эрсдэлгүй) | {fp_rate:.1%} |",
    ]
    bs = metadata["risk_band_stats"]["holdout"]
    cut = metadata["risk_cutoffs"]
    lines.append(
        f"| Ангилал (бага < {cut['moderate_at']} ≤ дунд < {cut['high_at']} ≤ өндөр): бодит эрсдэл | "
        f"{bs['low']['actual_risk_rate']:.0%} / {bs['moderate']['actual_risk_rate']:.0%} / {bs['high']['actual_risk_rate']:.0%} "
        f"(суурь {metadata['risk_band_stats']['base_rate_train']:.0%}) |"
    )
    if tv.get("available"):
        t = tv["models"][best_name]
        lines.append(f"| Хугацааны шалгалт ({tv['train_period'].split(' ')[0]} → {tv['test_period'].split(' ')[0]}) ROC-AUC | {t['roc_auc']:.4f} |")
    lines += [
        "",
        "## Нэг өгүүлбэрээр",
        "",
        f"> Сурагчаар бүлэглэж хуваахад ROC-AUC {sel['roc_auc']:.3f}; энгийн Logistic Regression-оос "
        f"{sel['roc_auc'] - lr['roc_auc']:+.3f}-аар л өндөр. " +
        (f"Шинэ жилийн сурагчид дээр {tv['models'][best_name]['roc_auc']:.3f} болж буурдаг." if tv.get("available") else ""),
        "> Загвар нь онош биш, зөвхөн багшид анхаарах дохио өгнө.",
    ]
    (REPORT_DIR / "slide_numbers.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    train()
