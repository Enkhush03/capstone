"""
EarlySense — API-ийн интеграцийн тестүүд.

Эдгээр тест нь бодит FastAPI апп, бодит ML загвар, бодит SQLite DB-г
ашиглана. Зорилго: гол endpoint бүр 200/4xx зөв буцааж, өгөгдлийн
бүтэц (schema) хүлээгдэж байгаагаар ирж байгааг шалгах.
"""
from __future__ import annotations

from config import settings


def test_health_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "EarlySense"
    assert body["ml_ready"] is True
    assert body["database"] == "sqlite"


def test_protected_endpoint_requires_token(client):
    response = client.get("/api/students")
    assert response.status_code == 401


def test_bad_token_rejected(client):
    response = client.get(
        "/api/students", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


def test_demo_login_rejects_unknown_email(client):
    response = client.post(
        "/api/auth/demo-login", json={"email": "no-such-teacher@example.com"}
    )
    assert response.status_code == 401


def test_demo_login_and_me(client, auth_headers):
    me = client.get("/api/auth/me", headers=auth_headers)
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == settings.demo_teacher_email
    assert body["role"] in {"teacher", "admin"}


def test_password_hash_is_salted_and_verified():
    from backend.utils.security import hash_password, verify_password

    first = hash_password("SecurePass123")
    second = hash_password("SecurePass123")
    assert first.startswith("pbkdf2_sha256$")
    assert first != second  # Ямар ч salt тус бүр өөр hash
    assert "SecurePass123" not in first
    assert verify_password("SecurePass123", first) is True
    assert verify_password("SecurePass123", second) is True
    assert verify_password("WrongPass123", first) is False
    assert verify_password("SecurePass123", None) is False
    assert verify_password("SecurePass123", "not-a-valid-hash") is False


def test_register_login_flow_and_password_protection(client):
    email = "new.teacher@example.com"
    password = "SecurePass123"

    # Сул нууц үг (8 тэмдэгтээс богино/үсэг тоогүй) 422
    weak = client.post(
        "/api/auth/register",
        json={"full_name": "Тест Багш", "email": email, "password": "short"},
    )
    assert weak.status_code == 422

    reg = client.post(
        "/api/auth/register",
        json={"full_name": "Тест Багш", "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text
    body = reg.json()
    assert body["mode"] == "password"
    assert body["user"]["email"] == email
    assert body["user"]["full_name"] == "Тест Багш"
    assert "password_hash" not in reg.text

    # DB-д нээлттэй нууц үг биш, hash хадгалагдсан
    from backend.services import db

    profile = db.get_teacher(email)
    assert profile["password_hash"].startswith("pbkdf2_sha256$")
    assert password not in profile["password_hash"]

    # Ижил имэйлээр дахин бүртгүүлэх боломжгүй
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Өөр Багш", "email": email, "password": "AnotherPass123"},
    )
    assert dup.status_code == 409

    # Нууц үгтэй бүртгэлд demo-login ажиллахгүй
    bypass = client.post("/api/auth/demo-login", json={"email": email})
    assert bypass.status_code == 401

    # Буруу нууц үг / бүртгэлгүй имэйл ижил 401
    wrong = client.post(
        "/api/auth/login", json={"email": email, "password": "WrongPass123"}
    )
    assert wrong.status_code == 401
    assert wrong.json()["detail"] == "Имэйл эсвэл нууц үг буруу байна."
    unknown = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": password}
    )
    assert unknown.status_code == 401
    assert unknown.json()["detail"] == wrong.json()["detail"]

    # Зөв нууц үгээр нэвтэрч, /api/auth/me ажиллана
    ok = client.post(
        "/api/auth/login", json={"email": email.upper(), "password": password}
    )
    assert ok.status_code == 200, ok.text
    headers = {"Authorization": f"Bearer {ok.json()['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email
    assert "password_hash" not in me.text

    # Seed хийсэн демо бүртгэл (нууц үггүй) demo-login-оор ажилласаар байна
    seeded = client.post(
        "/api/auth/demo-login", json={"email": settings.demo_teacher_email}
    )
    assert seeded.status_code == 200


def test_demo_login_disabled_outside_demo_auth_mode(client, monkeypatch):
    monkeypatch.setattr(settings, "auth_mode", "supabase")
    response = client.post(
        "/api/auth/demo-login", json={"email": settings.demo_teacher_email}
    )
    assert response.status_code == 403


def test_meta_contains_model_and_genai(client, auth_headers):
    response = client.get("/api/meta", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["app"] == "EarlySense"
    assert body["model"]["name"]  # Загварын нэр хоосон биш
    assert body["model"]["features"] > 0
    assert body["genai"]["mode"] in {"live", "offline"}
    assert "high_at" in body["risk_bands"]


def test_dashboard_shape(client, auth_headers):
    response = client.get("/api/dashboard", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    for key in (
        "metrics",
        "risk_distribution",
        "weekly_trend",
        "intervention_status",
        "alerts",
        "recent_predictions",
    ):
        assert key in body, f"dashboard дотор '{key}' байх ёстой"


def test_students_list_filters_and_pagination(client, auth_headers):
    response = client.get(
        "/api/students?page=1&page_size=5&sort=risk_desc", headers=auth_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert len(body["items"]) <= 5
    assert body["total"] >= 1
    assert "courses" in body

    high = client.get("/api/students?risk=high&page_size=50", headers=auth_headers).json()
    assert all(item["risk_category"] == "high" for item in high["items"])


def test_students_invalid_risk_filter_rejected(client, auth_headers):
    response = client.get("/api/students?risk=critical", headers=auth_headers)
    assert response.status_code == 422


def test_student_profile_and_404(client, auth_headers, first_student):
    response = client.get(f"/api/students/{first_student['id']}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == first_student["id"]
    assert body["prediction"]["risk_score"] is not None
    assert "assessment_summary" in body
    assert "attendance_note" in body

    missing = client.get("/api/students/oulad-does-not-exist", headers=auth_headers)
    assert missing.status_code == 404


def test_student_notes_create(client, auth_headers, first_student):
    student_id = first_student["id"]
    created = client.post(
        f"/api/students/{student_id}/notes",
        headers=auth_headers,
        json={"note": "Тестийн тэмдэглэл — API QA."},
    )
    assert created.status_code == 200
    assert created.json()["ok"] is True

    listed = client.get(f"/api/students/{student_id}/notes", headers=auth_headers)
    assert listed.status_code == 200
    notes = listed.json()["items"]
    assert any("API QA" in (n.get("note") or "") for n in notes)


def test_student_create_update_and_duplicate_code(client, auth_headers):
    """Багш гараар сурагч нэмж, мэдээллийг нь шинэчилнэ (UI-ийн modal-ууд)."""
    courses = client.get("/api/courses", headers=auth_headers)
    assert courses.status_code == 200
    course_id = courses.json()["items"][0]["id"]

    payload = {
        "student_code": "QA-MANUAL-001",
        "full_name": "Сарнай Бат-Эрдэнэ",
        "course_id": course_id,
        "enrollment_date": "2026-02-01",
    }
    created = client.post("/api/students", headers=auth_headers, json=payload)
    assert created.status_code == 201, created.text
    student = created.json()["student"]
    assert student["data_source"] == "manual"
    assert student["full_name"] == "Сарнай Бат-Эрдэнэ"

    duplicate = client.post("/api/students", headers=auth_headers, json=payload)
    assert duplicate.status_code == 409

    patched = client.patch(
        f"/api/students/{student['id']}",
        headers=auth_headers,
        json={"full_name": "Сарнай Б.Э.", "enrollment_date": ""},
    )
    assert patched.status_code == 200
    updated = patched.json()["student"]
    assert updated["full_name"] == "Сарнай Б.Э."
    assert updated["enrollment_date"] is None

    profile = client.get(f"/api/students/{student['id']}", headers=auth_headers)
    assert profile.status_code == 200
    assert profile.json()["data_source"] == "manual"

    # Бусад тест 72 демо сурагч гэж тооцдог тул гараар нэмсэн мөрийг цэвэрлэнэ.
    from backend.services import db

    with db.connect() as conn:
        conn.execute("DELETE FROM students WHERE id = ?", (student["id"],))


def test_student_create_rejects_unknown_course(client, auth_headers):
    response = client.post(
        "/api/students",
        headers=auth_headers,
        json={
            "student_code": "QA-BAD-COURSE",
            "full_name": "Тест Сурагч",
            "course_id": "course-does-not-exist",
        },
    )
    assert response.status_code == 404


def test_predict_defaults_expose_features_and_groups(client, auth_headers):
    """Таамаглах form нь шинжүүд, монгол нэршил, бүлэглэлийг API-аас авна."""
    response = client.get("/api/predict/defaults", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    keys = [f["key"] for f in body["features"]]
    assert len(keys) == 31
    assert len(set(keys)) == 31
    assert all(f["label_mn"] for f in body["features"])

    grouped = [key for group in body["groups"] for key in group["keys"]]
    assert set(grouped) == set(keys), "Бүлэг бүр form-ын бүх шинжийг хамарна"
    assert "moderate_at" in body["risk_cutoffs"]


def test_insights_model_and_student(client, auth_headers, first_student):
    model_only = client.get("/api/insights", headers=auth_headers)
    assert model_only.status_code == 200
    block = model_only.json()["model"]
    assert block["available"] is True
    assert 0.5 <= block["roc_auc"] <= 1.0

    with_student = client.get(
        f"/api/insights?student_id={first_student['id']}", headers=auth_headers
    )
    assert with_student.status_code == 200
    assert with_student.json()["student"]["id"] == first_student["id"]


def test_predict_returns_real_model_output(client, auth_headers, first_student):
    response = client.post(
        "/api/predict", headers=auth_headers, json={"student_id": first_student["id"]}
    )
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["risk_score"] <= 1.0
    assert body["risk_category"] in {"low", "moderate", "high"}
    assert body["model_name"]
    assert isinstance(body["contributing_features"], list)
    assert body["contributing_features"], "SHAP тайлбар хоосон байх ёсгүй"


def test_predict_is_repeatable_and_keeps_signed_trends(client, auth_headers):
    """
    Ижил сурагчийг дахин таамаглахад ижил score гарах ёстой.
    Долоо хоногийн сөрөг зөрүү (trend) хадгалагдах ёстой — 0 болж хайчлагдахгүй.
    """
    import json
    from config import settings

    demo = json.loads((settings.data_processed_dir / "demo_students.json").read_text(encoding="utf-8"))
    student_id = next(
        s["id"] for s in demo
        if s["features"]["click_trend_w3_w4"] < 0 and s["features"]["week34_vs_week12"] < 0
    )
    payload = {"student_id": student_id}

    first = client.post("/api/predict", headers=auth_headers, json=payload)
    second = client.post("/api/predict", headers=auth_headers, json=payload)
    assert first.status_code == 200 and second.status_code == 200

    a, b = first.json(), second.json()
    assert a["risk_score"] == b["risk_score"]
    assert a["features_used"] == b["features_used"]
    assert a["features_used"]["click_trend_w3_w4"] < 0
    assert a["features_used"]["week34_vs_week12"] < 0


def test_predict_missing_input_is_422(client, auth_headers):
    response = client.post("/api/predict", headers=auth_headers, json={})
    assert response.status_code == 422


def test_intervention_lifecycle(client, auth_headers, first_student):
    student_id = first_student["id"]
    created = client.post(
        "/api/interventions",
        headers=auth_headers,
        json={
            "student_id": student_id,
            "intervention_type": "Ярилцлага",
            "description": "QA тестийн интервенц — 7 хоногийн дэмжлэг.",
            "status": "planned",
            "follow_up_date": "2026-12-11",
        },
    )
    assert created.status_code == 200, created.text
    intervention = created.json()["intervention"]
    assert intervention["status"] == "planned"

    updated = client.patch(
        f"/api/interventions/{intervention['id']}",
        headers=auth_headers,
        json={"status": "in_progress", "outcome": "QA: эхний ярилцлага хийгдсэн."},
    )
    assert updated.status_code == 200
    assert updated.json()["intervention"]["status"] == "in_progress"

    listed = client.get(
        f"/api/interventions?student_id={student_id}", headers=auth_headers
    )
    assert listed.status_code == 200
    assert listed.json()["counts"]["in_progress"] >= 1


def test_intervention_invalid_status_rejected(client, auth_headers, first_student):
    response = client.post(
        "/api/interventions",
        headers=auth_headers,
        json={
            "student_id": first_student["id"],
            "intervention_type": "Ярилцлага",
            "description": "Буруу статустай хүсэлт.",
            "status": "unknown",
        },
    )
    assert response.status_code == 422


def test_assistant_offline_fallback(client, auth_headers, first_student):
    response = client.post(
        "/api/assistant/chat",
        headers=auth_headers,
        json={
            "student_id": first_student["id"],
            "message": "Энэ сурагчид ямар дэмжлэг үзүүлэх вэ?",
            "history": [],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    # Түлхүүр байхгүй орчинд offline байх ёстой.
    if body["mode"] == "offline":
        assert body["provider"] == "offline-template"
        assert "GenAI" in body.get("disclosure", "") or body.get("disclosure")
    assert len(body["reply"]) > 20


def test_settings_profile_get_and_update(client, auth_headers):
    current = client.get("/api/settings/profile", headers=auth_headers)
    assert current.status_code == 200
    original = current.json()

    updated = client.patch(
        "/api/settings/profile",
        headers=auth_headers,
        json={
            "full_name": original["full_name"],
            "language": "mn",
            "notify_risk": not original["notify_risk"],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["profile"]["notify_risk"] == (not original["notify_risk"])

    # Буцааж сэргээнэ (бусад тестэд нөлөөлөхгүй).
    client.patch(
        "/api/settings/profile",
        headers=auth_headers,
        json={
            "full_name": original["full_name"],
            "language": original["language"],
            "notify_risk": original["notify_risk"],
        },
    )


def test_security_headers_present(client):
    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers


def test_static_frontend_served(client):
    index = client.get("/index.html")
    assert index.status_code == 200
    assert "EarlySense" in index.text

    for page in (
        "dashboard.html",
        "students.html",
        "student.html",
        "predict.html",
        "insights.html",
        "assistant.html",
        "interventions.html",
        "settings.html",
    ):
        response = client.get(f"/pages/{page}")
        assert response.status_code == 200, f"{page} сервлэгдэх ёстой"


def test_admin_sees_all_students(client):
    """
    Админ бүх багшийн сурагчийг харна. Демо DB-д админ байхгүй тул
    тест өөрөө түр админ профайл үүсгэнэ (зөвхөн тестийн DB-д).
    """
    from backend.services import db

    with db.connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO profiles
                (id, full_name, email, role, language, notify_risk, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "teacher-admin-test",
                "Тест Админ",
                "admin@earlysense.mn",
                "admin",
                "mn",
                1,
                "2026-01-01T00:00:00",
                "2026-01-01T00:00:00",
            ),
        )

    login = client.post(
        "/api/auth/demo-login", json={"email": "admin@earlysense.mn"}
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    listing = client.get("/api/students?page_size=1", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 72

    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["metrics"]["total_students"] == 72

    # Багш хэвээр зөвхөн өөрийн сурагчдыг харна.
    teacher_view = client.get(
        "/api/students?page_size=1",
        headers={"Authorization": "Bearer " + client.post(
            "/api/auth/demo-login", json={"email": settings.demo_teacher_email}
        ).json()["access_token"]},
    )
    assert teacher_view.json()["total"] == 72  # бүх 72 сурагч нэг багшид хамаарна


def test_activity_only_flag_marks_modules_without_early_assessments(client, auth_headers):
    """
    Эхний 28 хоногт үнэлгээгүй хичээл (EEE/GGG болон зарим семестр) дээр дохио зөвхөн идэвхэд
    тулгуурлана. API үүнийг `activity_only` гэж тэмдэглэж, UI «нягтлан шалга» гэнэ.
    """
    items = []
    for page in (1, 2):
        body = client.get(f"/api/students?page={page}&page_size=50", headers=auth_headers).json()
        items += body["items"]
    assert items and all(isinstance(i["activity_only"], bool) for i in items)
    assert any(i["activity_only"] for i in items), "Демо дотор үнэлгээгүй модуль байх ёстой"
    # Тэмдэг нь тухайн сурагчийн feature-тэй таарна (n_due_28 == 0), мөн EEE/GGG бүгд тэмдэглэгдэнэ.
    import json
    from config import settings

    demo = {x["id"]: x for x in json.loads((settings.data_processed_dir / "demo_students.json").read_text(encoding="utf-8"))}
    for i in items:
        assert i["activity_only"] == (demo[i["id"]]["features"]["n_due_28"] == 0), i["id"]
        if i["course_code"].split("-")[0] in {"EEE", "GGG"}:
            assert i["activity_only"] is True, i["course_code"]

    flagged = next(i for i in items if i["activity_only"])
    profile = client.get(f"/api/students/{flagged['id']}", headers=auth_headers).json()
    assert profile["activity_only"] is True


def test_assistant_honours_selected_capability(client, auth_headers):
    """Сонгосон горим нь мессежийн түлхүүр үгээс давуу; буруу утга 422."""
    student_id = client.get("/api/students", headers=auth_headers).json()["items"][0]["id"]
    body = {
        "student_id": student_id,
        "message": "Эцэг эхэд нь бас дурдана уу",
        "capability": "follow_up",
    }
    response = client.post("/api/assistant/chat", json=body, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["capability"] == "follow_up"

    bad = client.post("/api/assistant/chat", json={**body, "capability": "delete"}, headers=auth_headers)
    assert bad.status_code == 422
