"""
EarlySense — демо сэргээлтийн тест.

Vercel дээр /tmp DB шинэчлэгдэхэд browser багшийн өөрчлөлтийг
/api/demo/restore-оор буцааж оруулдаг. Энд тэр нь давхардалгүй, зөвхөн
өөрийн өгөгдөлд бичдэг, token-той хэрэглэгчийн профайл сэргэдэг эсэхийг шалгана.
"""
from __future__ import annotations

import uuid

from backend.services import db


def test_api_responses_carry_seed_stamp(client, auth_headers):
    response = client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers.get("X-Demo-Seed")


def test_restore_is_idempotent_and_upserts(client, auth_headers, first_student):
    note_id = f"note-{uuid.uuid4().hex[:8]}"
    iv_id = f"iv-{uuid.uuid4().hex[:8]}"
    payload = {
        "interventions": [{
            "id": iv_id, "student_id": first_student["id"], "intervention_type": "Ярилцлага",
            "description": "Сэргээлтийн тест", "status": "planned",
            "follow_up_date": "2027-01-10", "outcome": None,
            "created_at": "2026-12-01T08:00:00+00:00",
        }],
        "notes": [{"id": note_id, "student_id": first_student["id"], "note": "Сэргээсэн тэмдэглэл"}],
    }
    for _ in range(2):
        r = client.post("/api/demo/restore", json=payload, headers=auth_headers)
        assert r.status_code == 200, r.text

    notes = client.get(f"/api/students/{first_student['id']}/notes", headers=auth_headers).json()["items"]
    assert sum(1 for n in notes if n["id"] == note_id) == 1

    # Сүүлийн төлөв нь хуучныг дарна (статус өөрчлөгдсөн хуулбар).
    payload["interventions"][0]["status"] = "completed"
    payload["interventions"][0]["outcome"] = "Ахиц гарсан"
    assert client.post("/api/demo/restore", json=payload, headers=auth_headers).status_code == 200
    items = client.get(f"/api/interventions?student_id={first_student['id']}", headers=auth_headers).json()["items"]
    restored = [i for i in items if i["id"] == iv_id]
    assert len(restored) == 1
    assert restored[0]["status"] == "completed"
    assert restored[0]["outcome"] == "Ахиц гарсан"


def test_restore_student_and_skip_foreign_course(client, auth_headers):
    courses = client.get("/api/courses", headers=auth_headers).json()["items"]
    sid = f"stu-{uuid.uuid4().hex[:8]}"
    code = f"R{uuid.uuid4().hex[:6]}"
    payload = {"students": [
        {"id": sid, "student_code": code, "full_name": "Сэргээсэн Сурагч", "course_id": courses[0]["id"]},
        {"id": f"stu-{uuid.uuid4().hex[:8]}", "student_code": f"X{uuid.uuid4().hex[:6]}",
         "full_name": "Гадны Сурагч", "course_id": "course-not-mine"},
    ]}
    r = client.post("/api/demo/restore", json=payload, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["restored"]["students"] == 1
    assert r.json()["restored"]["skipped"] == 1
    profile = client.get(f"/api/students/{sid}", headers=auth_headers)
    assert profile.status_code == 200
    assert profile.json()["student_code"] == code


def test_restore_requires_auth_and_valid_payload(client, auth_headers):
    assert client.post("/api/demo/restore", json={}).status_code == 401
    bad = {"interventions": [{"id": "x", "student_id": "y", "intervention_type": "Ярилцлага",
                              "description": "a", "status": "unknown"}]}
    assert client.post("/api/demo/restore", json=bad, headers=auth_headers).status_code == 422


def test_profile_recreated_from_valid_token_after_reset(client):
    email = f"reset-{uuid.uuid4().hex[:6]}@school.mn"
    reg = client.post("/api/auth/register", json={
        "full_name": "Сэргэх Багш", "email": email, "password": "SecurePass123",
    })
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]

    # Cold start-ыг дуурайна: профайл DB-ээс алга болно.
    with db.connect() as conn:
        conn.execute("DELETE FROM profiles WHERE id = ?", (user_id,))

    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["id"] == user_id

    # Сэргээсэн бүртгэлд нууц үг байхгүй: demo-login, хуучин нууц үг хоёулаа ажиллахгүй.
    assert client.post("/api/auth/demo-login", json={"email": email}).status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": "SecurePass123"}).status_code == 401

    # Эзэн нь дахин бүртгүүлж нууц үгээ тогтооно (ижил id хадгалагдана).
    again = client.post("/api/auth/register", json={
        "full_name": "Сэргэх Багш", "email": email, "password": "NewSecure456",
    })
    assert again.status_code == 201, again.text
    assert again.json()["user"]["id"] == user_id
    login = client.post("/api/auth/login", json={"email": email, "password": "NewSecure456"})
    assert login.status_code == 200
