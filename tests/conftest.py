"""
EarlySense — pytest-ийн нийтлэг тохиргоо (fixtures).

Гол санаа: тестүүд БОДИТ демо DB-г өөрчлөхгүй. Тиймээс түр зуурын
SQLite файл үүсгэж, `settings.db_path`-ыг тэр файл руу заана. Тест
дууссаны дараа түр файл автоматаар устана.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Төслийн үндсэн хавтсыг Python-ийн замд нэмнэ (tests/ дотроос ажиллуулахад).
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import settings  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def isolated_db(tmp_path_factory: pytest.TempPathFactory):
    """
    Тестийн туршид ашиглах түр DB. Бодит `data/earlysense_demo.db`-д хүрэхгүй.
    """
    temp_dir = tmp_path_factory.mktemp("earlysense_test_db")
    settings.db_path = temp_dir / "test.db"

    from backend.services import db

    db.init_db(force_seed=True)
    yield settings.db_path


@pytest.fixture(scope="session")
def client(isolated_db):
    """FastAPI-г TestClient-ээр өргөж, lifespan (DB + ML) ажиллуулна."""
    from fastapi.testclient import TestClient

    from app import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_headers(client: TestClient) -> dict:
    """Демо багшийн токеныг нэг удаа авч, бүх тестэд дахин ашиглана."""
    response = client.post(
        "/api/auth/demo-login", json={"email": settings.demo_teacher_email}
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def first_student(client: TestClient, auth_headers: dict) -> dict:
    """Эхний сурагчийн ID болон профайлыг буцаана."""
    response = client.get("/api/students?page=1&page_size=1", headers=auth_headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items, "Демо DB-д сурагч байх ёстой."
    return items[0]
