"""
EarlySense — эхний 28 хоногийн feature engineering.

Гол зарчим: 28 дахь өдрийн дараах ЯМАР Ч мэдээллийг загварт оруулахгүй.
- VLE үйл ажиллагаа: date < 28
- Үнэлгээ: due date < 28, илгээсэн огноо < 28
- Бүртгэлээс гарсан огноо (date_unregistration)-г feature болгон ашиглахгүй.
  Учир нь энэ нь ирээдүйн үр дүнг шууд илтгэх leakage юм.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# Загварт ашиглах бүх feature-ийн эцсийн жагсаалт.
# Эдгээр нь зөвхөн зан үйл, академик идэвх, сургалтын ачаалал дээр суурилна.
FEATURE_COLUMNS = [
    "total_clicks",
    "active_days",
    "inactive_days",
    "mean_daily_clicks",
    "max_daily_clicks",
    "click_std",
    "week_1_clicks",
    "week_2_clicks",
    "week_3_clicks",
    "week_4_clicks",
    "click_trend_w1_w2",
    "click_trend_w3_w4",
    "week34_vs_week12",
    "activity_decline_ratio",
    "active_days_last14",
    "inactive_last14",
    "last_activity_day",
    "days_since_last_activity",
    "max_gap_days",
    "click_trend_slope",
    "n_due_28",
    "n_submitted_28",
    "missed_28",
    "submit_rate_28",
    "avg_score_28",
    "min_score_28",
    "weighted_score_28",
    "late_days_mean",
    "has_score",
    "studied_credits",
    "num_of_prev_attempts",
]

# Feature-ийн монгол нэршил. UI болон SHAP тайлбарт ашиглана.
FEATURE_LABELS_MN = {
    "total_clicks": "Нийт үйлдлийн тоо (28 хоног)",
    "active_days": "Идэвхтэй өдрийн тоо",
    "inactive_days": "Идэвхгүй өдрийн тоо",
    "mean_daily_clicks": "Өдрийн дундаж үйлдэл",
    "max_daily_clicks": "Хамгийн идэвхтэй өдрийн үйлдэл",
    "click_std": "Идэвхийн хэлбэлзэл",
    "week_1_clicks": "1 дэх долоо хоногийн үйлдэл",
    "week_2_clicks": "2 дахь долоо хоногийн үйлдэл",
    "week_3_clicks": "3 дахь долоо хоногийн үйлдэл",
    "week_4_clicks": "4 дэх долоо хоногийн үйлдэл",
    "click_trend_w1_w2": "1→2 долоо хоногийн өөрчлөлт",
    "click_trend_w3_w4": "3→4 долоо хоногийн өөрчлөлт",
    "week34_vs_week12": "3–4 ба 1–2 долоо хоногийн зөрүү",
    "activity_decline_ratio": "Идэвхийн бууралтын харьцаа",
    "active_days_last14": "Сүүлийн 14 хоногийн идэвхтэй өдөр",
    "inactive_last14": "Сүүлийн 14 хоногийн идэвхгүй өдөр",
    "last_activity_day": "Сүүлд идэвхтэй байсан өдөр",
    "days_since_last_activity": "Сүүлийн идэвхээс хойш өнгөрсөн хоног",
    "max_gap_days": "Хамгийн урт идэвхгүй завсар (хоног)",
    "click_trend_slope": "Идэвхийн налуу (долоо хоногоор)",
    "n_due_28": "28 хоногт дуусах үнэлгээний тоо",
    "n_submitted_28": "Илгээсэн үнэлгээний тоо",
    "missed_28": "Хоцорсон/илгээгээгүй үнэлгээ",
    "submit_rate_28": "Үнэлгээ илгээх хувь",
    "avg_score_28": "Дундаж оноо (28 хоног)",
    "min_score_28": "Хамгийн бага оноо",
    "weighted_score_28": "Жинлэсэн дундаж оноо",
    "late_days_mean": "Хоцорсон хоногийн дундаж",
    "has_score": "Оноо бүртгэгдсэн эсэх",
    "studied_credits": "Сурч буй кредит",
    "num_of_prev_attempts": "Өмнөх оролдлогын тоо",
}

KEY = ["code_module", "code_presentation", "id_student"]


def _read_csv(data_dir: Path, name: str) -> pd.DataFrame:
    """CSV файлыг UTF-8 BOM-той ч зөв уншина."""
    return pd.read_csv(data_dir / name, encoding="utf-8-sig")


def load_raw(data_dir: Path) -> dict[str, pd.DataFrame]:
    """OULAD-ийн шаардлагатай 6 хүснэгтийг уншиж буцаана."""
    return {
        "info": _read_csv(data_dir, "studentInfo.csv"),
        "registration": _read_csv(data_dir, "studentRegistration.csv"),
        "vle": _read_csv(data_dir, "studentVle_daily_aggregated_28days.csv"),
        "assessments": _read_csv(data_dir, "assessments.csv"),
        "student_assessment": _read_csv(data_dir, "studentAssessment.csv"),
        "courses": _read_csv(data_dir, "courses.csv"),
    }


def _vle_features(vle: pd.DataFrame, window_days: int) -> pd.DataFrame:
    """
    VLE (суралцах платформ) өдөр тутмын идэвхээс feature бүтээнэ.
    Оролт: date, total_clicks баганатай өгөгдөл.
    Гаралт: нэг сурагч-хичээл тутмын нэг мөр.
    """
    early = vle[vle["date"] < window_days].copy()
    early["week"] = (early["date"] // 7 + 1).clip(1, 4)

    grouped = early.groupby(KEY).agg(
        total_clicks=("total_clicks", "sum"),
        active_days=("date", "nunique"),
        mean_daily_clicks=("total_clicks", "mean"),
        max_daily_clicks=("total_clicks", "max"),
        click_std=("total_clicks", "std"),
        last_activity_day=("date", "max"),
    ).reset_index()

    # Долоо хоног тус бүрийн нийт үйлдэл. Идэвхгүй долоо хоног 0 болно.
    weekly = (
        early.groupby(KEY + ["week"])["total_clicks"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    for w in range(1, 5):
        if w not in weekly.columns:
            weekly[w] = 0
        weekly = weekly.rename(columns={w: f"week_{w}_clicks"})
    weekly = weekly[KEY + [f"week_{w}_clicks" for w in range(1, 5)]]

    last14 = early[early["date"] >= 14].groupby(KEY)["date"].nunique().reset_index(
        name="active_days_last14"
    )

    # Хамгийн урт идэвхгүй завсар: идэвхтэй өдрүүдийн хоорондох зөрүү - 1.
    # Хил болох -1 (эхлэхээс өмнө) ба window_days (цонхны дараах)-ийг нэмж тооцно.
    days = early[KEY + ["date"]].drop_duplicates().sort_values(KEY + ["date"])
    prev = days.groupby(KEY)["date"].shift(1).fillna(-1)
    days["gap"] = days["date"] - prev - 1
    inner = days.groupby(KEY)["gap"].max()
    tail = (window_days - 1) - days.groupby(KEY)["date"].max()
    max_gap = pd.concat([inner, tail], axis=1).max(axis=1).rename("max_gap_days").reset_index()

    out = (
        grouped.merge(weekly, on=KEY, how="left")
        .merge(last14, on=KEY, how="left")
        .merge(max_gap, on=KEY, how="left")
    )

    # Идэвхгүй өдрүүд: 28 хоногоос идэвхтэй өдрийг хасна.
    out["active_days"] = out["active_days"].fillna(0).astype(int)
    out["inactive_days"] = window_days - out["active_days"]
    out["active_days_last14"] = out["active_days_last14"].fillna(0).astype(int)
    out["inactive_last14"] = 14 - out["active_days_last14"]

    # Сүүлийн идэвхээс хойш өнгөрсөн хоног. Идэвхгүй бол бүтэн цонх (28).
    out["days_since_last_activity"] = np.where(
        out["last_activity_day"].notna(),
        (window_days - 1) - out["last_activity_day"],
        window_days,
    )
    out["last_activity_day"] = out["last_activity_day"].fillna(-1)

    for w in range(1, 5):
        out[f"week_{w}_clicks"] = out[f"week_{w}_clicks"].fillna(0)

    # Долоо хоногийн өөрчлөлт: эерэг утга = идэвх өссөн, сөрөг = буурсан.
    out["click_trend_w1_w2"] = out["week_2_clicks"] - out["week_1_clicks"]
    out["click_trend_w3_w4"] = out["week_4_clicks"] - out["week_3_clicks"]
    out["week34_vs_week12"] = (
        out["week_3_clicks"] + out["week_4_clicks"]
        - out["week_1_clicks"] - out["week_2_clicks"]
    )
    # 0-ээр хуваахаас сэргийлж +1 хийнэ. 1-ээс бага = идэвх буурсан.
    out["activity_decline_ratio"] = (
        (out["week_3_clicks"] + out["week_4_clicks"] + 1)
        / (out["week_1_clicks"] + out["week_2_clicks"] + 1)
    )
    # Долоо хоногийн click дээр татсан шулууны налуу (np.polyfit(range(4), clicks, 1)[0]-тэй тэнцэх).
    # Сөрөг = идэвх буурч байна. x = 0..3 үед налуу = Σ(x-1.5)·y / 5.
    out["click_trend_slope"] = (
        -1.5 * out["week_1_clicks"] - 0.5 * out["week_2_clicks"]
        + 0.5 * out["week_3_clicks"] + 1.5 * out["week_4_clicks"]
    ) / 5.0
    out["click_std"] = out["click_std"].fillna(0)
    return out


def _course_due_table(assessments: pd.DataFrame, window_days: int) -> pd.DataFrame:
    """
    Хичээл-семестр тутмын эхний 28 хоногт дуусах үнэлгээний тоо ба жин.
    Энэ нь СУРАГЧИЙН биш ХИЧЭЭЛИЙН шинж чанар тул нэг ч ажил илгээгээгүй
    сурагчид ч мөн адил хамаарна (өмнө нь зөвхөн илгээсэн сурагчид л авдаг байсан).
    """
    due = assessments[assessments["date"] < window_days]
    return (
        due.groupby(["code_module", "code_presentation"])
        .agg(n_due_28=("id_assessment", "nunique"), total_weight=("weight", "sum"))
        .reset_index()
    )


def _assessment_features(
    assessments: pd.DataFrame,
    student_assessment: pd.DataFrame,
    window_days: int,
) -> pd.DataFrame:
    """
    Эхний 28 хоногт дуусах үнэлгээ болон илгээсэн ажлын feature.
    Илгээсэн огноо эсвэл дуусах огноо 28-аас хойш бол оруулахгүй (leakage хамгаалалт).
    """
    due = assessments[assessments["date"] < window_days].copy()

    # Зөвхөн эхний 28 хоногт дуусах үнэлгээг авна.
    due_small = due[["id_assessment", "code_module", "code_presentation", "date", "weight"]]
    subs = student_assessment.merge(due_small, on="id_assessment", how="inner")
    subs = subs[subs["date_submitted"] < window_days].copy()

    # Хоцролт: илгээсэн огноо - дуусах огноо. Сөрөг утгыг 0 болгоно.
    subs["late_days"] = (subs["date_submitted"] - subs["date"]).clip(lower=0)
    subs["weighted_score"] = subs["score"].fillna(0) * subs["weight"].fillna(0)

    grouped = subs.groupby(KEY).agg(
        n_submitted_28=("id_assessment", "nunique"),
        avg_score_28=("score", "mean"),
        min_score_28=("score", "min"),
        weighted_score_sum=("weighted_score", "sum"),
        weight_sum=("weight", "sum"),
        late_days_mean=("late_days", "mean"),
    ).reset_index()

    grouped["weighted_score_28"] = np.where(
        grouped["weight_sum"] > 0,
        grouped["weighted_score_sum"] / grouped["weight_sum"],
        np.nan,
    )
    grouped = grouped.drop(columns=["weighted_score_sum", "weight_sum"])
    return grouped


def build_features(
    info: pd.DataFrame,
    registration: pd.DataFrame,
    vle: pd.DataFrame,
    assessments: pd.DataFrame,
    student_assessment: pd.DataFrame,
    courses: pd.DataFrame,
    window_days: int = 28,
    exclude_early_unregistration: bool = True,
) -> pd.DataFrame:
    """
    Бүх эх өгөгдлийг нэгтгэж, сургалтын хүснэгт (modeling frame) үүсгэнэ.
    Буцаах DataFrame-д target, meta мэдээлэл болон FEATURE_COLUMNS баганууд байна.
    """
    base = info[KEY + [
        "final_result", "studied_credits", "num_of_prev_attempts",
    ]].copy()

    # Зорилтот хувьсагч: Fail эсвэл Withdrawn = 1 (дэмжлэг шаардлагатай бүлэг).
    base["target"] = base["final_result"].isin(["Fail", "Withdrawn"]).astype(int)

    # Бүртгэлээс гарсан огноог зөвхөн шалгалтад ашиглана, feature болгохгүй.
    reg = registration[KEY + ["date_unregistration"]].copy()
    base = base.merge(reg, on=KEY, how="left")

    # 28 хоногийн дотор сургуулиа орхисон сурагчдын хувьд "эрсдэл" нь
    # урьдчилан таамаглах биш, аль хэдийн ажиглагдсан үр дүн болно.
    # Ийм мөрүүдийг сургалт/үнэлгээнээс хасч, шударга буюу leakage-гүй
    # үнэлгээ гаргана. Энэ шийдвэрийг тайланд тусгана.
    base["early_unregistration"] = base["date_unregistration"].le(window_days)
    if exclude_early_unregistration:
        base = base[base["early_unregistration"] != True].copy()  # noqa: E712

    features = base.merge(
        _vle_features(vle, window_days), on=KEY, how="left"
    ).merge(
        _assessment_features(assessments, student_assessment, window_days),
        on=KEY, how="left",
    ).merge(
        # Хичээлийн түвшний тоо: нэг ч ажил илгээгээгүй сурагчид ч NaN болохгүй.
        _course_due_table(assessments, window_days),
        on=["code_module", "code_presentation"], how="left",
    )

    # Идэвхгүй сурагчдын VLE утгыг 0 болгоно.
    # Анхаар: "идэвхгүй байдал"-ыг илэрхийлэх feature-үүд (inactive_*,
    # days_since_last_activity, last_activity_day, activity_decline_ratio)-ийг 0
    # болгож БОЛОХГҮЙ. 0 нь «идэвхтэй» гэсэн эсрэг утга өгнө. Доор тусад нь зөв утгаар бөглөнө.
    zero_cols = [
        "total_clicks", "active_days", "mean_daily_clicks", "max_daily_clicks",
        "click_std", "week_1_clicks", "week_2_clicks", "week_3_clicks",
        "week_4_clicks", "click_trend_w1_w2", "click_trend_w3_w4",
        "week34_vs_week12", "active_days_last14",
        "n_submitted_28", "late_days_mean",
    ]
    # Огт идэвхгүй сурагч: хамгийн урт завсар = бүтэн цонх (28), налуу = 0.
    features["max_gap_days"] = features["max_gap_days"].fillna(window_days)
    features["click_trend_slope"] = features["click_trend_slope"].fillna(0)
    for col in zero_cols:
        if col not in features.columns:
            features[col] = 0
        features[col] = features[col].fillna(0)

    # VLE-д огт мөр байхгүй (28 хоногт 0 үйлдэл) сурагчийн «идэвхгүй» feature-үүд.
    # Өмнө нь эдгээр 0 болж, «өнөөдөр идэвхтэй» гэсэн утгатай андуурагдаж байсан.
    features["inactive_days"] = window_days - features["active_days"]
    features["inactive_last14"] = 14 - features["active_days_last14"]
    features["days_since_last_activity"] = features["days_since_last_activity"].fillna(window_days)
    features["last_activity_day"] = features["last_activity_day"].fillna(-1)
    # (0 + 1) / (0 + 1) = 1: идэвх өөрчлөгдөөгүй (хоёр талдаа 0).
    features["activity_decline_ratio"] = features["activity_decline_ratio"].fillna(1.0)

    # Үнэлгээний тоо/хувь. Үнэлгээ байхгүй хичээлд 0 гэж үзнэ.
    features["n_due_28"] = features["n_due_28"].fillna(0)
    features["n_submitted_28"] = features["n_submitted_28"].clip(
        upper=features["n_due_28"].replace(0, np.nan)
    ).fillna(features["n_submitted_28"])
    features["missed_28"] = (features["n_due_28"] - features["n_submitted_28"]).clip(lower=0)
    features["submit_rate_28"] = np.where(
        features["n_due_28"] > 0,
        features["n_submitted_28"] / features["n_due_28"],
        0.0,
    )

    # Оноо байхгүй бол 0 биш, тухайн баганы медианаар дүүргэж,
    # "has_score" гэсэн тусдаа шинжээр ялгана.
    features["has_score"] = features["avg_score_28"].notna().astype(int)
    median_score = features["avg_score_28"].median()
    for col in ["avg_score_28", "min_score_28", "weighted_score_28"]:
        features[col] = features[col].fillna(median_score if pd.notna(median_score) else 0)
    features["late_days_mean"] = features["late_days_mean"].fillna(0)

    # Сургалтын ачаалал. Сөрөг/хэт утгыг хязгаарлана.
    features["studied_credits"] = pd.to_numeric(
        features["studied_credits"], errors="coerce"
    ).fillna(features["studied_credits"].median())
    features["num_of_prev_attempts"] = pd.to_numeric(
        features["num_of_prev_attempts"], errors="coerce"
    ).fillna(0)

    # Давхардсан мөр байх ёсгүй. Байвал өгөгдлийн алдаа гэж үзэж хасна.
    features = features.drop_duplicates(subset=KEY)

    return features


def dataset_profile(df: pd.DataFrame) -> dict:
    """
    Аудит/тайланд зориулж өгөгдлийн үндсэн статистик гаргана.
    Эдгээр тоо нь README болон ML тайланд бодитоор бичигдэнэ.
    """
    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "unique_students": int(df["id_student"].nunique()),
        "target_positive": int(df["target"].sum()),
        "target_negative": int((df["target"] == 0).sum()),
        "target_positive_rate": round(float(df["target"].mean()), 4),
        "missing_values": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        "duplicate_rows": int(df.duplicated(subset=KEY).sum()),
        "courses": int(df.groupby(["code_module", "code_presentation"]).ngroups),
        "feature_count": len(FEATURE_COLUMNS),
    }
