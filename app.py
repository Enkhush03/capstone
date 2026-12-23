"""
EarlySense — FastAPI аппын эхлэх цэг.

Ажиллуулах:
    python -m uvicorn app:app --reload --port 8000
эсвэл
    python app.py

Архитектур:
    Browser (HTML/CSS/JS) → FastAPI /api/* → SQLite/Supabase + ML + GenAI
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.routes import assistant, auth, dashboard, demo, insights, interventions, settings as settings_route, students
from backend.services import db
from config import BASE_DIR, settings
from ml.predict import ModelNotReadyError, prediction_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# httpx нь INFO түвшинд бүтэн URL бичдэг; Gemini-ийн URL-д API түлхүүр (?key=) байдаг тул логоос хаана.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("earlysense")

PUBLIC_DIR = BASE_DIR / "public"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """
    Сервер эхлэхэд DB-г бэлтгэж, загварыг ачаална.
    Загвар байхгүй бол апп унахгүй — UI дээр тодорхой "загваргүй" төлөв харуулна.
    """
    try:
        result = db.init_db()
        logger.info("DB бэлэн: %s", result)
    except Exception as exc:  # DB эхлүүлэх алдаа
        logger.error("DB эхлүүлэх алдаа: %s", exc)

    try:
        prediction_service.load()
        logger.info("ML загвар ачаалагдлаа: %s", prediction_service.metadata.get("selected_model_name"))
    except (ModelNotReadyError, Exception) as exc:  # noqa: BLE001
        logger.warning("ML загвар ачаалагдсангүй: %s", exc)

    yield


app = FastAPI(
    title="EarlySense API",
    description="Сургууль завсардах/шантрах эрсдэлийг эрт илрүүлэх багшийн дэмжлэгийн систем",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """
    Аюулгүй байдлын HTTP толгой. Эдгээр нь clickjacking, MIME sniffing,
    референс задарлалаас хамгаална. CSP нь зөвхөн өөрийн эх сурвалжийг зөвшөөрнө.
    """
    response = await call_next(request)
    # Демо DB-ийн seed тэмдэг: browser DB шинэчлэгдсэнийг мэдэж өөрчлөлтөө сэргээнэ.
    if settings.database_mode == "sqlite" and request.url.path.startswith("/api/"):
        try:
            stamp = db.seed_stamp()
        except Exception:  # DB алдаа хариуг эвдэхгүй
            stamp = None
        if stamp:
            response.headers["X-Demo-Seed"] = stamp
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """
    Pydantic-ийн англи алдааг хэрэглэгчид ойлгомжтой монгол мессеж болгоно.
    Дэлгэрэнгүй талбарыг лог руу бичнэ, browser руу биш.
    """
    logger.info("Validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content={"detail": "Оролтын өгөгдөл буруу байна. Талбаруудаа шалгана уу."},
    )


@app.get("/api/health")
def health() -> dict:
    """Deployment smoke test-д ашиглах энгийн health endpoint."""
    return {
        "status": "ok",
        "app": "EarlySense",
        "ml_ready": prediction_service.ready,
        "database": settings.database_mode,
        "genai": (
            "live" if settings.secret_flags.get("gemini") or settings.secret_flags.get("openai")
            else "offline"
        ),
    }


# Бүх API route-ууд. Дараалал чухал: static mount хамгийн сүүлд.
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(students.router)
app.include_router(students.courses_router)
app.include_router(insights.router)
app.include_router(assistant.router)
app.include_router(interventions.router)
app.include_router(settings_route.router)
app.include_router(demo.router)

# Frontend файлууд. Зөвхөн public/ хавтас нээлттэй; .env, models, database хүрэхгүй.
if PUBLIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(PUBLIC_DIR), html=True), name="public")
else:
    logger.warning("public/ хавтас олдсонгүй. Frontend суулгагдаагүй байна.")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=False)
