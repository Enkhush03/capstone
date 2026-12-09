"""
EarlySense — төслийн төв тохиргоо.
Энэ файл бүх модуль ашиглах замын (path) тохиргоо, орчны хувьсагчдыг
нэг дор уншиж, бусад файлуудад дамжуулна. Ингэснээр API түлхүүр, DB зам
зэрэг мэдээлэл кодын хаа сайгүй тархахгүй.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# .env файл байвал уншина. Байхгүй бол системийн environment ашиглана.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool = False) -> bool:
    """ENV дэх 'true/1/yes' утгыг Python bool болгож хөрвүүлнэ."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    """Аппликейшны бүх тохиргоог нэг объектод хадгална."""

    app_name: str = "EarlySense"
    environment: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))

    # Өгөгдөл, загвар, DB-ийн зам. Бүгд төслийн үндсэн хавтаснаас харьцангуй.
    data_raw_dir: Path = BASE_DIR / "data" / "raw"
    data_processed_dir: Path = BASE_DIR / "data" / "processed"
    model_dir: Path = BASE_DIR / "models"
    reports_dir: Path = BASE_DIR / "reports"
    # Vercel (serverless) дээр зөвхөн /tmp бичигдэнэ. DB нь cold start бүрд демо өгөгдлөөр дахин үүснэ.
    db_path: Path = (
        Path("/tmp/earlysense_demo.db") if os.getenv("VERCEL") else BASE_DIR / "data" / "earlysense_demo.db"
    )

    # Демо горимд SQLite ашиглана. Supabase тохируулбал REST API-аар холбогдоно.
    database_mode: str = os.getenv("DATABASE_MODE", "sqlite")  # sqlite | supabase
    supabase_url: str = os.getenv("SUPABASE_URL", "").rstrip("/")
    supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "")
    supabase_service_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # Демо нэвтрэлтийн HMAC түлхүүр. Production-д заавал солино.
    auth_mode: str = os.getenv("AUTH_MODE", "demo")  # demo | supabase
    demo_secret: str = os.getenv("DEMO_SECRET", "earlysense-dev-only-secret-change-me")
    demo_teacher_email: str = os.getenv("DEMO_TEACHER_EMAIL", "teacher@earlysense.mn")

    # GenAI: Gemini эсвэл OpenAI. Түлхүүр байхгүй бол офлайн загвар ашиглана.
    genai_provider: str = os.getenv("GENAI_PROVIDER", "gemini")  # gemini | openai | offline
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    genai_timeout: int = int(os.getenv("GENAI_TIMEOUT", "45"))

    # Эрсдэлийн категорийн хязгаар. Эдгээр нь загварын score-д зориулсан
    # босго бөгөөд эмнэлзүйн онош биш. Бодит утгыг сургалт өгөгдлөөс гаргаж
    # model_metadata.json-д хадгалдаг (risk_cutoffs()). Доорх нь зөвхөн
    # (1) ENV-ээр албадан дарах, (2) metadata байхгүй үеийн нөөц утга.
    risk_moderate_at: float = float(os.getenv("RISK_MODERATE_AT", "0.35"))
    risk_high_at: float = float(os.getenv("RISK_HIGH_AT", "0.60"))

    # Загварын сургалтад ашиглах эхний цонх (өдөр).
    prediction_window_days: int = int(os.getenv("PREDICTION_WINDOW_DAYS", "28"))

    secret_flags: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Шаардлагатай хавтаснуудыг апп эхлэхэд автоматаар үүсгэнэ.
        for folder in (
            self.data_processed_dir,
            self.model_dir,
            self.reports_dir / "ml_evaluation",
            self.reports_dir / "genai_evaluation",
        ):
            try:
                folder.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass  # read-only файлын систем (serverless): үүсгэх шаардлагагүй
        self.secret_flags = {
            "gemini": bool(self.gemini_api_key),
            "openai": bool(self.openai_api_key),
            "supabase": bool(self.supabase_url and self.supabase_service_key),
        }

    @property
    def model_path(self) -> Path:
        """Сонгогдсон хамгийн сайн загварын joblib файл."""
        return self.model_dir / "earlysense_model.joblib"

    @property
    def metadata_path(self) -> Path:
        return self.model_dir / "model_metadata.json"

    def risk_cutoffs(self) -> tuple[float, float]:
        """
        (moderate_at, high_at) — эрсдэлийн ангиллын хил. Нэг л эх сурвалж.
        Дараалал: ENV …_OVERRIDE (хоёул тодорхойлсон бол) → model_metadata.json → нөөц утга.
        Metadata-д moderate_at нь шийдвэрийн босготой таарна: босгоос дээш бүх
        сурагч «дунд» эсвэл «өндөр» ангилалд орно, доош нь «бага».
        """
        # Анхаар: хуучин RISK_MODERATE_AT/RISK_HIGH_AT нь одоо зөвхөн нөөц утга.
        # Албадан дарахдаа шинэ нэрийг (…_OVERRIDE) ашиглана; ингэснээр хуучин
        # .env дахь 0.35/0.60 загварын хилийг чимээгүй дарахгүй.
        override_m, override_h = os.getenv("RISK_MODERATE_OVERRIDE"), os.getenv("RISK_HIGH_OVERRIDE")
        if override_m and override_h:
            return float(override_m), float(override_h)
        try:
            meta = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            cut = meta.get("risk_cutoffs") or {}
            return float(cut["moderate_at"]), float(cut["high_at"])
        except (OSError, ValueError, KeyError, TypeError):
            return self.risk_moderate_at, self.risk_high_at


# Бүх модуль энэ нэг объектыг импортолно.
settings = Settings()
