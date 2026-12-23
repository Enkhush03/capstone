"""
EarlySense — өгөгдлийн сангийн давхарга (SQLite демо + Supabase бэлэн бүтэц).

Яагаад SQLite?
- Шүүгчид/багш нарт API түлхүүргүйгээр шууд ажиллуулах боломж олгоно.
- Бүх SQL query нь стандарт SQL бөгөөд Supabase/PostgreSQL руу шилжихэд
  `database/schema.sql` ашиглана.

Энэ файл нь:
1. Хүснэгтүүдийг үүсгэнэ.
2. `data/processed/demo_students.json`-оос БОДИТ OULAD мөр, БОДИТ загварын
   таамаг, БОДИТ SHAP утгыг ачаалж демо DB-г дүүргэнэ.
3. API route-уудад зориулсан query функцуудыг санал болгоно.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from config import settings

DEMO_TEACHER_ID = "teacher-demo-001"
DEMO_TEACHER_NAME = "Батбаяр Энхбат"


class DuplicateStudentCode(Exception):
    """Ижил сурагчийн код аль хэдийн бүртгэгдсэн (API дээр 409)."""


class DuplicateEmail(Exception):
    """Ижил имэйлтэй багш аль хэдийн бүртгэлтэй (API дээр 409)."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today(offset_days: int = 0) -> str:
    return (date.today() + timedelta(days=offset_days)).isoformat()


_ready = False


def _ensure_ready() -> None:
    """
    Эхний холболтод хүснэгт үүсгэж, демо өгөгдлийг оруулна. Serverless орчинд
    (Vercel) ASGI lifespan-д найдаж болохгүй, мөн /tmp дахь DB cold start бүрд хоосон байна.
    """
    global _ready
    if _ready:
        return
    _ready = True  # init_db өөрөө connect() дууддаг тул давхар эхлүүлэхээс сэргийлнэ
    try:
        init_db()
    except Exception:
        _ready = False
        raise


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """
    SQLite холболт нээж, мөрүүдийг dict шиг ашиглах боломжтой болгоно.
    Ажил дууссаны дараа автоматаар commit/close хийнэ.
    """
    _ensure_ready()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _row(row: sqlite3.Row | None) -> dict | None:
    """sqlite3.Row-ийг энгийн dict болгоно."""
    return dict(row) if row is not None else None


def _json_load(value: Any, default: Any) -> Any:
    """DB-д текстээр хадгалсан JSON-ыг аюулгүй задлана."""
    if value in (None, ""):
        return default
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL DEFAULT 'teacher' CHECK (role IN ('teacher', 'admin')),
    language TEXT NOT NULL DEFAULT 'mn',
    notify_risk INTEGER NOT NULL DEFAULT 1,
    password_hash TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id TEXT PRIMARY KEY,
    course_name TEXT NOT NULL,
    course_code TEXT NOT NULL UNIQUE,
    teacher_id TEXT NOT NULL REFERENCES profiles(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    student_code TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    course_id TEXT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    enrollment_date TEXT,
    data_source TEXT NOT NULL DEFAULT 'oulad_demo',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_activity (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id TEXT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    week_number INTEGER NOT NULL CHECK (week_number BETWEEN 1 AND 52),
    login_count INTEGER NOT NULL DEFAULT 0,
    activity_count INTEGER NOT NULL DEFAULT 0,
    completed_assessments INTEGER NOT NULL DEFAULT 0,
    missed_assessments INTEGER NOT NULL DEFAULT 0,
    attendance_rate REAL NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL,
    UNIQUE (student_id, course_id, week_number)
);

CREATE TABLE IF NOT EXISTS risk_predictions (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    risk_score REAL NOT NULL CHECK (risk_score BETWEEN 0 AND 1),
    risk_category TEXT NOT NULL CHECK (risk_category IN ('low', 'moderate', 'high')),
    model_name TEXT NOT NULL,
    model_version TEXT,
    threshold REAL,
    contributing_features TEXT NOT NULL DEFAULT '[]',
    feature_snapshot TEXT NOT NULL DEFAULT '{}',
    prediction_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS interventions (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    teacher_id TEXT NOT NULL REFERENCES profiles(id),
    intervention_type TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'planned'
        CHECK (status IN ('planned', 'in_progress', 'completed', 'requires_follow_up')),
    follow_up_date TEXT,
    outcome TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS teacher_notes (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    teacher_id TEXT NOT NULL REFERENCES profiles(id),
    note TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_students_course ON students(course_id);
CREATE INDEX IF NOT EXISTS idx_activity_student ON weekly_activity(student_id, week_number);
CREATE INDEX IF NOT EXISTS idx_risk_student_date ON risk_predictions(student_id, prediction_date DESC);
CREATE INDEX IF NOT EXISTS idx_interventions_teacher ON interventions(teacher_id, status);
CREATE INDEX IF NOT EXISTS idx_notes_student ON teacher_notes(student_id, created_at DESC);
"""


def init_db(force_seed: bool = False) -> dict:
    """
    Хүснэгтүүдийг үүсгэж, хоосон бол демо өгөгдөл оруулна.
    `force_seed=True` бол DB-г устгаж дахин үүсгэнэ (зөвхөн локал демо).
    """
    if force_seed and settings.db_path.exists():
        settings.db_path.unlink()

    with connect() as conn:
        conn.executescript(SCHEMA_SQL)
        # Хуучин SQLite DB-д password_hash багана байхгүй бол нэмнэ (migration).
        profile_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(profiles)").fetchall()
        }
        if "password_hash" not in profile_columns:
            conn.execute("ALTER TABLE profiles ADD COLUMN password_hash TEXT")
        teacher = conn.execute("SELECT id FROM profiles LIMIT 1").fetchone()
        if teacher is None:
            count = seed_demo(conn)
            global _seed_stamp
            _seed_stamp = None  # шинэ seed → browser-ийн сэргээлтийг дахин өдөөнө
        else:
            count = {"seeded": False}
    return count


def get_teacher(email: str | None = None) -> dict | None:
    """Демо багшийг email эсвэл эхний бичлэгээр олно."""
    with connect() as conn:
        if email:
            row = conn.execute("SELECT * FROM profiles WHERE email = ?", (email,)).fetchone()
        else:
            row = conn.execute("SELECT * FROM profiles ORDER BY created_at LIMIT 1").fetchone()
        return _row(row)


def get_profile(user_id: str) -> dict | None:
    with connect() as conn:
        return _row(conn.execute("SELECT * FROM profiles WHERE id = ?", (user_id,)).fetchone())


def create_teacher(full_name: str, email: str, password_hash: str) -> dict:
    """Нууц үгтэй шинэ багшийн бүртгэл үүсгэнэ. Имэйл давхардвал DuplicateEmail."""
    teacher_id = f"teacher-{uuid.uuid4().hex[:12]}"
    now = _now()
    with connect() as conn:
        exists = conn.execute(
            "SELECT id, password_hash FROM profiles WHERE email = ?", (email,)
        ).fetchone()
        if exists is not None and exists["password_hash"] == RESTORED_PASSWORD_MARK:
            # Демо DB шинэчлэгдсэний дараа token-оос сэргээсэн бүртгэл: нууц үг
            # алга болсон тул эзэн нь дахин бүртгүүлж нууц үгээ тогтооно.
            conn.execute(
                "UPDATE profiles SET full_name=?, password_hash=?, updated_at=? WHERE id=?",
                (full_name, password_hash, now, exists["id"]),
            )
            return dict(conn.execute("SELECT * FROM profiles WHERE id = ?", (exists["id"],)).fetchone())
        if exists is not None:
            raise DuplicateEmail(email)
        try:
            conn.execute(
                "INSERT INTO profiles "
                "(id, full_name, email, role, language, notify_risk, password_hash, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (teacher_id, full_name, email, "teacher", "mn", 1, password_hash, now, now),
            )
        except sqlite3.IntegrityError as exc:
            raise DuplicateEmail(email) from exc
        row = conn.execute("SELECT * FROM profiles WHERE id = ?", (teacher_id,)).fetchone()
        return dict(row)


def update_profile(user_id: str, full_name: str, language: str, notify_risk: bool) -> dict:
    with connect() as conn:
        conn.execute(
            "UPDATE profiles SET full_name=?, language=?, notify_risk=?, updated_at=? WHERE id=?",
            (full_name, language, int(notify_risk), _now(), user_id),
        )
        return _row(conn.execute("SELECT * FROM profiles WHERE id=?", (user_id,)).fetchone())


# ------------------------------------------------------------------
# Сургалтын жагсаалт / хайлт / шүүлт
# ------------------------------------------------------------------
def _activity_only(features: dict) -> bool:
    """
    Эхний 28 хоногт тухайн хичээлд үнэлгээ (n_due_28 == 0) байхгүй бол загвар
    зөвхөн идэвхэд тулгуурлана. Ийм модулийн (жишээ нь EEE, GGG) шалгалтын AUC
    бага (~0.65–0.74) тул UI дээр «нягтлан шалга» гэж тэмдэглэнэ.
    """
    try:
        return float(features.get("n_due_28", 1)) == 0
    except (TypeError, ValueError):
        return False


def _latest_risk_join() -> str:
    """Хамгийн сүүлийн risk prediction-той холбох SQL хэсэг."""
    return """
    LEFT JOIN risk_predictions rp ON rp.id = (
        SELECT r.id FROM risk_predictions r
        WHERE r.student_id = s.id
        ORDER BY r.prediction_date DESC, r.rowid DESC
        LIMIT 1
    )
    """


def _user_is_admin(user_id: str) -> bool:
    """
    Хэрэглэгч админ эсэхийг profiles хүснэгтээс шалгана.
    Админ бүх багшийн сурагчийг харна; энгийн багш зөвхөн өөрийн курсынхыг.
    """
    with connect() as conn:
        row = conn.execute(
            "SELECT role FROM profiles WHERE id = ?", (user_id,)
        ).fetchone()
    return bool(row and row["role"] == "admin")


def list_students(
    teacher_id: str,
    search: str = "",
    course_id: str = "",
    risk: str = "",
    sort: str = "risk_desc",
    page: int = 1,
    page_size: int = 12,
) -> dict:
    """
    Багшийн хичээлийн сурагчдыг шүүж, хуудаслаж буцаана.
    Оролт: хайлтын текст, курс, эрсдэлийн түвшин, эрэмбэ, хуудас.
    """
    page = max(1, int(page))
    page_size = max(1, min(int(page_size), 50))
    # Админ бүх курсыг харна; багш зөвхөн өөрийн курсын сурагчдыг харна.
    if _user_is_admin(teacher_id):
        where = ["s.is_active = 1"]
        params: list[Any] = []
    else:
        where = ["c.teacher_id = ?", "s.is_active = 1"]
        params: list[Any] = [teacher_id]

    if search:
        where.append("(s.full_name LIKE ? OR s.student_code LIKE ?)")
        like = f"%{search.strip()}%"
        params += [like, like]
    if course_id:
        where.append("s.course_id = ?")
        params.append(course_id)
    if risk in ("low", "moderate", "high"):
        where.append("rp.risk_category = ?")
        params.append(risk)

    order_map = {
        "risk_desc": "rp.risk_score DESC NULLS LAST",
        "risk_asc": "rp.risk_score ASC NULLS LAST",
        "activity_desc": "activity_total DESC",
        "activity_asc": "activity_total ASC",
        "name_asc": "s.full_name ASC",
        "last_activity": "last_activity_day DESC NULLS LAST",
    }
    order = order_map.get(sort, order_map["risk_desc"])

    # Долоо хоногийн чиг хандлагыг нэг query-ээр тооцно (N+1 query-оос сэргийлнэ).
    base = f"""
    FROM students s
    JOIN courses c ON c.id = s.course_id
    {_latest_risk_join()}
    LEFT JOIN (
        SELECT student_id,
               SUM(activity_count) AS activity_total,
               MAX(CASE WHEN week_number = 1 THEN activity_count END) AS w1,
               MAX(CASE WHEN week_number = 4 THEN activity_count END) AS w4,
               MAX(CASE WHEN week_number = 2 THEN activity_count END) AS w2,
               MAX(CASE WHEN week_number = 3 THEN activity_count END) AS w3,
               MAX(week_number) AS last_week
        FROM weekly_activity GROUP BY student_id
    ) wa ON wa.student_id = s.id
    LEFT JOIN (
        SELECT student_id, MAX(recorded_at) AS last_activity_at
        FROM weekly_activity GROUP BY student_id
    ) la ON la.student_id = s.id
    WHERE {' AND '.join(where)}
    """
    with connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS n {base}", params).fetchone()["n"]
        rows = conn.execute(
            f"""
            SELECT s.id, s.student_code, s.full_name, s.enrollment_date, s.course_id,
                   c.course_name, c.course_code,
                   rp.risk_score, rp.risk_category, rp.model_name, rp.prediction_date,
                   rp.feature_snapshot,
                   COALESCE(wa.activity_total, 0) AS activity_total,
                   COALESCE(wa.w1, 0) AS w1, COALESCE(wa.w2, 0) AS w2,
                   COALESCE(wa.w3, 0) AS w3, COALESCE(wa.w4, 0) AS w4,
                   wa.last_week, la.last_activity_at
            {base}
            ORDER BY {order}
            LIMIT ? OFFSET ?
            """,
            params + [page_size, (page - 1) * page_size],
        ).fetchall()

    items = []
    for row in rows:
        item = dict(row)
        item["activity_only"] = _activity_only(_json_load(item.pop("feature_snapshot", None), {}))
        # Жижиг sparkline графикт зориулж 4 долоо хоногийн цувааг хадгална.
        item["spark"] = [
            int(item["w1"] or 0), int(item["w2"] or 0),
            int(item["w3"] or 0), int(item["w4"] or 0),
        ]
        # Чиг хандлага: сүүлийн долоо хоног эхнийхээс бага бол "down".
        if (item["w4"] or 0) < (item["w1"] or 0):
            item["trend"] = "down"
        elif (item["w4"] or 0) > (item["w1"] or 0):
            item["trend"] = "up"
        else:
            item["trend"] = "stable"
        item.pop("w1", None); item.pop("w2", None)
        item.pop("w3", None); item.pop("w4", None)
        items.append(item)

    return {
        "items": items,
        "total": int(total),
        "page": page,
        "page_size": page_size,
        "pages": max(1, (int(total) + page_size - 1) // page_size),
    }


def list_courses(teacher_id: str) -> list[dict]:
    """Багшийн курсууд. Админд бүх курс харагдана."""
    is_admin = _user_is_admin(teacher_id)
    where = "" if is_admin else "WHERE c.teacher_id = ?"
    params: tuple = () if is_admin else (teacher_id,)
    with connect() as conn:
        rows = conn.execute(
            f"""
            SELECT c.*, COUNT(s.id) AS student_count
            FROM courses c LEFT JOIN students s ON s.course_id = c.id
            {where}
            GROUP BY c.id ORDER BY c.course_code
            """,
            params,
        ).fetchall()
        return [dict(r) for r in rows]


# ------------------------------------------------------------------
# Нэг сурагчийн профайл
# ------------------------------------------------------------------
def get_owned_course(teacher_id: str, course_id: str) -> dict | None:
    """Курс байгаа ба тухайн багшид харьяалагдаж байгаа эсэхийг шалгана."""
    is_admin = _user_is_admin(teacher_id)
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM courses WHERE id = ? AND (? OR teacher_id = ?)",
            (course_id, is_admin, teacher_id),
        ).fetchone()
        return dict(row) if row else None


def create_student(
    teacher_id: str,
    student_code: str,
    full_name: str,
    course_id: str,
    enrollment_date: str | None = None,
) -> dict:
    """
    Багш гараар нэмсэн сурагч. `data_source='manual'` тул демо өгөгдлөөс
    ялгагдана. Ижил код байвал DuplicateStudentCode өгнө.
    """
    if get_owned_course(teacher_id, course_id) is None:
        raise LookupError("Хичээл олдсонгүй.")
    record_id = f"stu-{uuid.uuid4().hex[:12]}"
    now = _now()
    try:
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO students
                (id, student_code, full_name, course_id, enrollment_date,
                 data_source, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'manual', 1, ?, ?)
                """,
                (record_id, student_code, full_name, course_id,
                 (enrollment_date or None), now, now),
            )
            row = conn.execute("SELECT * FROM students WHERE id=?", (record_id,)).fetchone()
            return dict(row)
    except sqlite3.IntegrityError as exc:
        raise DuplicateStudentCode(student_code) from exc


def update_student(
    teacher_id: str,
    student_id: str,
    student_code: str | None = None,
    full_name: str | None = None,
    course_id: str | None = None,
    enrollment_date: str | None = None,
) -> dict | None:
    """Сурагчийн профайлыг шинэчилнэ. None = тухайн талбарыг өөрчлөхгүй."""
    if course_id is not None and get_owned_course(teacher_id, course_id) is None:
        raise LookupError("Хичээл олдсонгүй.")
    is_admin = _user_is_admin(teacher_id)
    with connect() as conn:
        row = conn.execute(
            """
            SELECT s.* FROM students s JOIN courses c ON c.id = s.course_id
            WHERE s.id = ? AND (? OR c.teacher_id = ?)
            """,
            (student_id, is_admin, teacher_id),
        ).fetchone()
        if row is None:
            return None
        current = dict(row)
        # Хоосон мөр илгээвэл огноог цэвэрлэнэ, None бол хуучин утгыг үлдээнэ.
        if enrollment_date is None:
            new_enrollment = current["enrollment_date"]
        elif not enrollment_date.strip():
            new_enrollment = None
        else:
            new_enrollment = enrollment_date.strip()
        try:
            conn.execute(
                """
                UPDATE students SET student_code = ?, full_name = ?, course_id = ?,
                       enrollment_date = ?, updated_at = ? WHERE id = ?
                """,
                (
                    student_code or current["student_code"],
                    full_name or current["full_name"],
                    course_id or current["course_id"],
                    new_enrollment, _now(), student_id,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise DuplicateStudentCode(student_code or current["student_code"]) from exc
        return dict(conn.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone())


def get_student(student_id: str, teacher_id: str) -> dict | None:
    """
    Сурагчийн бүрэн профайл: курс, хамгийн сүүлийн эрсдэл, долоо хоногийн
    идэвх, тэмдэглэл, интервенцүүд.
    """
    # Админ бүх сурагчийг, багш зөвхөн өөрийн курсын сурагчийг харна.
    is_admin = _user_is_admin(teacher_id)
    with connect() as conn:
        row = conn.execute(
            f"""
            SELECT s.*, c.course_name, c.course_code, c.teacher_id,
                   rp.id AS risk_id, rp.risk_score, rp.risk_category, rp.model_name,
                   rp.model_version, rp.threshold, rp.contributing_features,
                   rp.feature_snapshot, rp.prediction_date
            FROM students s
            JOIN courses c ON c.id = s.course_id
            {_latest_risk_join()}
            WHERE s.id = ? AND (? OR c.teacher_id = ?)
            """,
            (student_id, is_admin, teacher_id),
        ).fetchone()
        if row is None:
            return None
        student = dict(row)
        student["contributing_features"] = _json_load(student["contributing_features"], [])
        student["features"] = _json_load(student["feature_snapshot"], {})
        student["activity_only"] = _activity_only(student["features"])

        activity = conn.execute(
            "SELECT * FROM weekly_activity WHERE student_id=? ORDER BY week_number",
            (student_id,),
        ).fetchall()
        student["weekly_activity"] = [dict(a) for a in activity]

        notes = conn.execute(
            "SELECT * FROM teacher_notes WHERE student_id=? ORDER BY created_at DESC",
            (student_id,),
        ).fetchall()
        student["notes"] = [dict(n) for n in notes]

        interventions = conn.execute(
            "SELECT * FROM interventions WHERE student_id=? ORDER BY created_at DESC",
            (student_id,),
        ).fetchall()
        student["interventions"] = [dict(i) for i in interventions]
        return student


def get_activity(student_id: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM weekly_activity WHERE student_id=? ORDER BY week_number",
            (student_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_latest_risk(student_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT * FROM risk_predictions WHERE student_id=?
            ORDER BY prediction_date DESC, rowid DESC LIMIT 1
            """,
            (student_id,),
        ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["contributing_features"] = _json_load(data["contributing_features"], [])
        data["feature_snapshot"] = _json_load(data["feature_snapshot"], {})
        return data


def save_prediction(
    student_id: str, result: dict, feature_snapshot: dict | None = None
) -> dict:
    """
    Шинэ таамаглалыг түүхэн бичлэг болгон хадгална.

    `feature_snapshot` нь ЗААВАЛ түүхий (raw) 28 хоногийн утга байх ёстой.
    Загварын оролтод зориулж цэвэрлэсэн `features_used`-ыг хадгалбал
    дараагийн таамаглал тэр цэвэрлэсэн утгыг дахин ашиглаж, утга аажмаар
    гуйвж болзошгүй (feedback loop). Тиймээс түүхий утгыг тусад нь өгнө.
    """
    record_id = str(uuid.uuid4())
    snapshot = feature_snapshot if feature_snapshot is not None else result.get("features_used", {})
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO risk_predictions
            (id, student_id, risk_score, risk_category, model_name, model_version,
             threshold, contributing_features, feature_snapshot, prediction_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id, student_id, result["risk_score"], result["risk_category"],
                result["model_name"], result.get("model_version"),
                result.get("threshold"),
                json.dumps(result.get("contributing_features", []), ensure_ascii=False),
                json.dumps(snapshot, ensure_ascii=False),
                result.get("prediction_date") or _now(),
            ),
        )
    return {"id": record_id, **result}


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------
def dashboard(teacher_id: str) -> dict:
    """
    Нэг багшийн нүүр хуудасны бүх тоо, графикийн өгөгдлийг нэг дор гаргана.
    Админ бол бүх курсын нэгдсэн статистик харна.
    """
    is_admin = _user_is_admin(teacher_id)
    # owner нь SQL-ийн хамрах нөхцөл: админд бүх мөр, багшид өөрийн курс.
    owner = "1 = 1" if is_admin else "c.teacher_id = ?"
    owner_params: tuple = () if is_admin else (teacher_id,)
    with connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) n FROM students s JOIN courses c ON c.id=s.course_id WHERE {owner}",
            owner_params,
        ).fetchone()["n"]

        risk_rows = conn.execute(
            f"""
            SELECT rp.risk_category, COUNT(*) n
            FROM students s JOIN courses c ON c.id=s.course_id {_latest_risk_join()}
            WHERE {owner} GROUP BY rp.risk_category
            """,
            owner_params,
        ).fetchall()
        risk_counts = {"low": 0, "moderate": 0, "high": 0}
        for r in risk_rows:
            if r["risk_category"] in risk_counts:
                risk_counts[r["risk_category"]] = r["n"]

        support = conn.execute(
            f"""
            SELECT COUNT(DISTINCT i.student_id) n
            FROM interventions i JOIN students s ON s.id=i.student_id
            JOIN courses c ON c.id=s.course_id
            WHERE {owner} AND i.status IN ('planned','in_progress','requires_follow_up')
            """,
            owner_params,
        ).fetchone()["n"]

        current_week = conn.execute(
            f"""
            SELECT MAX(wa.week_number) n FROM weekly_activity wa
            JOIN students s ON s.id=wa.student_id JOIN courses c ON c.id=s.course_id
            WHERE {owner}
            """,
            owner_params,
        ).fetchone()["n"] or 0

        trend_rows = conn.execute(
            f"""
            SELECT wa.week_number,
                   ROUND(AVG(wa.activity_count), 0) avg_activity,
                   ROUND(AVG(wa.login_count), 1) avg_active_days,
                   SUM(wa.completed_assessments) completed,
                   SUM(wa.missed_assessments) missed
            FROM weekly_activity wa
            JOIN students s ON s.id=wa.student_id JOIN courses c ON c.id=s.course_id
            WHERE {owner}
            GROUP BY wa.week_number ORDER BY wa.week_number
            """,
            owner_params,
        ).fetchall()

        status_rows = conn.execute(
            f"""
            SELECT i.status, COUNT(*) n FROM interventions i
            JOIN students s ON s.id=i.student_id JOIN courses c ON c.id=s.course_id
            WHERE {owner} GROUP BY i.status
            """,
            owner_params,
        ).fetchall()
        status_counts = {"planned": 0, "in_progress": 0, "completed": 0, "requires_follow_up": 0}
        for r in status_rows:
            status_counts[r["status"]] = r["n"]

        alerts = conn.execute(
            f"""
            SELECT s.id, s.student_code, s.full_name, c.course_code,
                   rp.risk_score, rp.risk_category, rp.prediction_date
            FROM students s JOIN courses c ON c.id=s.course_id {_latest_risk_join()}
            WHERE {owner} AND rp.risk_category IN ('high','moderate')
            ORDER BY rp.risk_score DESC LIMIT 6
            """,
            owner_params,
        ).fetchall()

        recent = conn.execute(
            f"""
            SELECT s.id, s.student_code, s.full_name, c.course_code,
                   rp.risk_score, rp.risk_category, rp.prediction_date
            FROM students s JOIN courses c ON c.id=s.course_id
            JOIN risk_predictions rp ON rp.student_id=s.id
            WHERE {owner}
            ORDER BY rp.prediction_date DESC, rp.risk_score DESC LIMIT 6
            """,
            owner_params,
        ).fetchall()

        course_rows = conn.execute(
            f"""
            SELECT c.id, c.course_code, c.course_name, COUNT(s.id) student_count
            FROM courses c LEFT JOIN students s ON s.course_id=c.id
            WHERE {owner} GROUP BY c.id ORDER BY c.course_code
            """,
            owner_params,
        ).fetchall()

    return {
        "metrics": {
            "total_students": int(total),
            "monitored": int(risk_counts["moderate"] + risk_counts["high"]),
            "receiving_support": int(support),
            "current_week": int(current_week),
        },
        "risk_distribution": risk_counts,
        "weekly_trend": [dict(r) for r in trend_rows],
        "intervention_status": status_counts,
        "alerts": [dict(r) for r in alerts],
        "recent_predictions": [dict(r) for r in recent],
        "courses": [dict(r) for r in course_rows],
        "data_source": "oulad_demo",
        "demo_notice": (
            "Бүх сурагч, таамаг нь OULAD нээлттэй өгөгдлийн бодит мөрүүд болон "
            "бодит загварын гаралт дээр суурилсан демо өгөгдөл юм."
        ),
    }


# ------------------------------------------------------------------
# Interventions болон тэмдэглэл
# ------------------------------------------------------------------
INTERVENTION_TYPES = [
    "Ярилцлага", "Имэйл холбоо", "Хичээлийн дэмжлэг",
    "Цагийн төлөвлөлт", "Follow-up уулзалт", "Эцэг эхтэй холбоо",
]
STATUSES = ["planned", "in_progress", "completed", "requires_follow_up"]


def list_interventions(teacher_id: str, student_id: str = "", status: str = "") -> list[dict]:
    where = ["i.teacher_id = ?"]
    params: list[Any] = [teacher_id]
    if student_id:
        where.append("i.student_id = ?"); params.append(student_id)
    if status in STATUSES:
        where.append("i.status = ?"); params.append(status)
    with connect() as conn:
        rows = conn.execute(
            f"""
            SELECT i.*, s.student_code, s.full_name, c.course_code
            FROM interventions i
            JOIN students s ON s.id=i.student_id
            JOIN courses c ON c.id=s.course_id
            WHERE {' AND '.join(where)}
            ORDER BY CASE i.status
                WHEN 'requires_follow_up' THEN 0
                WHEN 'in_progress' THEN 1
                WHEN 'planned' THEN 2 ELSE 3 END,
                i.created_at DESC
            """,
            params,
        ).fetchall()
        return [dict(r) for r in rows]


def create_intervention(
    teacher_id: str,
    student_id: str,
    intervention_type: str,
    description: str,
    status: str,
    follow_up_date: str | None,
) -> dict:
    """Шинэ интервенц үүсгэж, үүссэн бичлэгийг буцаана."""
    if status not in STATUSES:
        raise ValueError("Буруу статус")
    record_id = str(uuid.uuid4())
    now = _now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO interventions
            (id, student_id, teacher_id, intervention_type, description, status,
             follow_up_date, outcome, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (record_id, student_id, teacher_id, intervention_type, description,
             status, follow_up_date, now, now),
        )
        row = conn.execute("SELECT * FROM interventions WHERE id=?", (record_id,)).fetchone()
        return dict(row)


def update_intervention(
    intervention_id: str,
    teacher_id: str,
    status: str | None,
    description: str | None,
    follow_up_date: str | None,
    outcome: str | None,
) -> dict | None:
    """Интервенцийн төлөв, тайлбар, follow-up, үр дүнг шинэчилнэ."""
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM interventions WHERE id=? AND teacher_id=?",
            (intervention_id, teacher_id),
        ).fetchone()
        if row is None:
            return None
        current = dict(row)
        conn.execute(
            """
            UPDATE interventions SET status=?, description=?, follow_up_date=?,
                   outcome=?, updated_at=? WHERE id=? AND teacher_id=?
            """,
            (
                status if status in STATUSES else current["status"],
                description if description is not None else current["description"],
                follow_up_date if follow_up_date is not None else current["follow_up_date"],
                outcome if outcome is not None else current["outcome"],
                _now(), intervention_id, teacher_id,
            ),
        )
        return dict(conn.execute("SELECT * FROM interventions WHERE id=?", (intervention_id,)).fetchone())


def add_note(teacher_id: str, student_id: str, note: str) -> dict:
    record_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            "INSERT INTO teacher_notes (id, student_id, teacher_id, note, created_at) VALUES (?,?,?,?,?)",
            (record_id, student_id, teacher_id, note, _now()),
        )
        return dict(conn.execute("SELECT * FROM teacher_notes WHERE id=?", (record_id,)).fetchone())


# ------------------------------------------------------------------
# Демо өгөгдөл оруулах
# ------------------------------------------------------------------
def seed_demo(conn: sqlite3.Connection) -> dict:
    """
    ML pipeline-ийн үүсгэсэн `demo_students.json`-оос демо DB-г дүүргэнэ.
    Энд ямар ч ХИЙМЭЛ таамаг байхгүй: бүх score, SHAP нь ижил JSON-д
    `ml/train_model.py`-ээр тооцогдсон бодит утгууд юм.
    """
    path = settings.data_processed_dir / "demo_students.json"
    if not path.exists():
        raise RuntimeError(
            "demo_students.json олдсонгүй. Эхлээд `python -m ml.train_model` ажиллуулна уу."
        )
    students = json.loads(path.read_text(encoding="utf-8"))
    now = _now()

    conn.execute(
        "INSERT OR IGNORE INTO profiles (id, full_name, email, role, language, notify_risk, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (DEMO_TEACHER_ID, DEMO_TEACHER_NAME, settings.demo_teacher_email,
         "teacher", "mn", 1, now, now),
    )

    course_ids: dict[str, str] = {}
    for student in students:
        code = student["course_code"]
        if code not in course_ids:
            course_id = f"course-{code.lower()}"
            course_ids[code] = course_id
            conn.execute(
                "INSERT OR IGNORE INTO courses (id, course_name, course_code, teacher_id, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?)",
                (course_id, student["course_name"], code, DEMO_TEACHER_ID, now, now),
            )

        enrollment = student.get("enrollment_day")
        enrollment_text = (
            f"Эхлэхээс {abs(int(enrollment))} хоногийн өмнө" if enrollment is not None
            else None
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO students
            (id, student_code, full_name, course_id, enrollment_date, data_source,
             is_active, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (student["id"], student["student_code"], student["display_name"],
             course_ids[code], enrollment_text, "oulad_demo", 1, now, now),
        )

        for week in student["weekly_activity"]:
            conn.execute(
                """
                INSERT OR IGNORE INTO weekly_activity
                (id, student_id, course_id, week_number, login_count, activity_count,
                 completed_assessments, missed_assessments, attendance_rate, recorded_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (str(uuid.uuid4()), student["id"], course_ids[code], week["week_number"],
                 week["login_count"], week["activity_count"], week["completed_assessments"],
                 week["missed_assessments"], week["attendance_rate"], week["recorded_at"]),
            )

        pred = student["prediction"]
        conn.execute(
            """
            INSERT INTO risk_predictions
            (id, student_id, risk_score, risk_category, model_name, model_version,
             threshold, contributing_features, feature_snapshot, prediction_date)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (str(uuid.uuid4()), student["id"], pred["risk_score"], pred["risk_category"],
             pred["model_name"], pred.get("model_version"), pred.get("threshold"),
             json.dumps(pred.get("contributing_features", []), ensure_ascii=False),
             json.dumps(student.get("features", {}), ensure_ascii=False),
             pred.get("prediction_date") or now),
        )

    # Демо интервенцүүд: зөвхөн өндөр/дунд эрсдэлтэй сурагчдад.
    risky = [s for s in students if s["prediction"]["risk_category"] in ("high", "moderate")]
    types = ["Ярилцлага", "Имэйл холбоо", "Хичээлийн дэмжлэг", "Follow-up уулзалт"]
    statuses = ["in_progress", "planned", "requires_follow_up", "completed"]
    descriptions = [
        "Демо бичлэг: эхний 28 хоногийн идэвхийн бууралтын талаар ярилцах.",
        "Демо бичлэг: сурагчид имэйлээр холбогдож, дэмжлэг санал болгох.",
        "Демо бичлэг: хоцорсон үнэлгээг хамт төлөвлөх.",
        "Демо бичлэг: 2 долоо хоногийн дараа ахицыг хамт үнэлэх.",
    ]
    for i, student in enumerate(risky[:12]):
        conn.execute(
            """
            INSERT INTO interventions
            (id, student_id, teacher_id, intervention_type, description, status,
             follow_up_date, outcome, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                f"iv-demo-{i+1:03d}", student["id"], DEMO_TEACHER_ID,
                types[i % len(types)], descriptions[i % len(descriptions)],
                statuses[i % len(statuses)],
                _today(7 + i) if statuses[i % len(statuses)] != "completed" else None,
                "Сурагчтай ярилцсан." if statuses[i % len(statuses)] == "completed" else None,
                now, now,
            ),
        )

    note_texts = [
        "Демо тэмдэглэл: 3 дахь долоо хоногт платформ дахь идэвх мэдэгдэхүйц буурсан.",
        "Демо тэмдэглэл: сурагчтай утсаар холбогдож, цагийн зохион байгуулалтын талаар ярилцсан.",
        "Демо тэмдэглэл: дараагийн үнэлгээг хамт төлөвлөхөөр тохиролцсон.",
        "Демо тэмдэглэл: техникийн саад байж болзошгүй тул дахин шалгах шаардлагатай.",
    ]
    for i, student in enumerate(risky[:8]):
        conn.execute(
            "INSERT INTO teacher_notes (id, student_id, teacher_id, note, created_at) VALUES (?,?,?,?,?)",
            (f"note-demo-{i+1:03d}", student["id"], DEMO_TEACHER_ID,
             note_texts[i % len(note_texts)], now),
        )

    conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?,?)",
                 ("data_source", "oulad_demo_best_model"))
    conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?,?)",
                 ("seeded_at", now))
    return {"seeded": True, "students": len(students), "courses": len(course_ids)}


# ------------------------------------------------------------------
# Демо сэргээлт (serverless /tmp DB шинэчлэгдсэн үед)
# ------------------------------------------------------------------
# Token-оос дахин үүсгэсэн профайлын нууц үгийн тэмдэглэгээ. PBKDF2 формат биш
# тул нууц үгээр нэвтрэх боломжгүй, demo-login ч татгалзана.
RESTORED_PASSWORD_MARK = "restored$"

_seed_stamp: str | None = None


def seed_stamp() -> str | None:
    """
    Энэ DB хэзээ демо өгөгдлөөр дүүргэгдсэнийг буцаана. Browser үүнийг
    харьцуулж DB шинэчлэгдсэнийг мэдээд өөрийн өөрчлөлтийг сэргээнэ.
    """
    global _seed_stamp
    if _seed_stamp is None:
        with connect() as conn:
            row = conn.execute("SELECT value FROM app_meta WHERE key='seeded_at'").fetchone()
            _seed_stamp = row["value"] if row else ""
    return _seed_stamp or None


def ensure_profile_from_token(user_id: str, email: str, role: str) -> dict | None:
    """
    Гарын үсэг нь шалгагдсан token-той ч DB шинэчлэгдэж профайл алга болсон
    бол (зөвхөн демо SQLite) профайлыг дахин үүсгэнэ. Нэр, тохиргоог browser
    дараа нь /api/demo/restore-оор сэргээнэ.
    """
    if settings.database_mode != "sqlite" or not email:
        return None
    now = _now()
    name = email.split("@")[0][:120] or "Багш"
    if len(name) < 2:
        name = "Багш"
    with connect() as conn:
        taken = conn.execute("SELECT id FROM profiles WHERE email = ?", (email,)).fetchone()
        if taken is not None and taken["id"] != user_id:
            return None
        conn.execute(
            "INSERT OR IGNORE INTO profiles "
            "(id, full_name, email, role, language, notify_risk, password_hash, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (user_id, name, email, role if role in ("teacher", "admin") else "teacher",
             "mn", 1, None if email == settings.demo_teacher_email else RESTORED_PASSWORD_MARK,
             now, now),
        )
        return _row(conn.execute("SELECT * FROM profiles WHERE id = ?", (user_id,)).fetchone())


def _stamp(value: str | None) -> str:
    """Browser-оос ирсэн огноог шалгана; буруу бол одоогийн цагийг авна."""
    if value:
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            return value
        except ValueError:
            pass
    return _now()


def restore_demo(teacher_id: str, data: dict) -> dict:
    """
    Browser-т хадгалсан багшийн өөрчлөлтийг (сурагч, интервенц, тэмдэглэл,
    профайл) id-гаар нь upsert хийнэ. Дахин дуудахад давхардахгүй.
    Зөвхөн тухайн багшийн эрхэд байгаа хичээл, сурагчид бичнэ.
    """
    counts = {"students": 0, "interventions": 0, "notes": 0, "skipped": 0}
    is_admin = _user_is_admin(teacher_id)

    if data.get("profile"):
        p = data["profile"]
        update_profile(teacher_id, p["full_name"].strip(), p["language"], p["notify_risk"])

    with connect() as conn:
        def owns_course(course_id: str) -> bool:
            return conn.execute(
                "SELECT 1 FROM courses WHERE id = ? AND (? OR teacher_id = ?)",
                (course_id, is_admin, teacher_id),
            ).fetchone() is not None

        def owns_student(student_id: str) -> bool:
            return conn.execute(
                "SELECT 1 FROM students s JOIN courses c ON c.id = s.course_id "
                "WHERE s.id = ? AND (? OR c.teacher_id = ?)",
                (student_id, is_admin, teacher_id),
            ).fetchone() is not None

        for s in data.get("students", []):
            existing = conn.execute("SELECT course_id FROM students WHERE id = ?", (s["id"],)).fetchone()
            # Өөр багшийн сурагчийг дарж бичихгүй.
            if not owns_course(s["course_id"]) or (existing and not owns_course(existing["course_id"])):
                counts["skipped"] += 1
                continue
            try:
                conn.execute(
                    """
                    INSERT INTO students
                    (id, student_code, full_name, course_id, enrollment_date,
                     data_source, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'manual', 1, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        student_code = excluded.student_code,
                        full_name = excluded.full_name,
                        course_id = excluded.course_id,
                        enrollment_date = excluded.enrollment_date,
                        updated_at = excluded.updated_at
                    """,
                    (s["id"], s["student_code"].strip(), s["full_name"].strip(), s["course_id"],
                     (s.get("enrollment_date") or None), _stamp(s.get("created_at")), _now()),
                )
                counts["students"] += 1
            except sqlite3.IntegrityError:
                counts["skipped"] += 1  # код өөр сурагчид давхардсан

        for i in data.get("interventions", []):
            owner = conn.execute("SELECT teacher_id FROM interventions WHERE id = ?", (i["id"],)).fetchone()
            if not owns_student(i["student_id"]) or (owner and owner["teacher_id"] != teacher_id):
                counts["skipped"] += 1
                continue
            conn.execute(
                """
                INSERT INTO interventions
                (id, student_id, teacher_id, intervention_type, description, status,
                 follow_up_date, outcome, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    intervention_type = excluded.intervention_type,
                    description = excluded.description,
                    status = excluded.status,
                    follow_up_date = excluded.follow_up_date,
                    outcome = excluded.outcome,
                    updated_at = excluded.updated_at
                """,
                (i["id"], i["student_id"], teacher_id, i["intervention_type"].strip(),
                 i["description"].strip(), i["status"], i.get("follow_up_date") or None,
                 i.get("outcome"), _stamp(i.get("created_at")), _now()),
            )
            counts["interventions"] += 1

        for n in data.get("notes", []):
            if not owns_student(n["student_id"]):
                counts["skipped"] += 1
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO teacher_notes (id, student_id, teacher_id, note, created_at) "
                "VALUES (?,?,?,?,?)",
                (n["id"], n["student_id"], teacher_id, n["note"].strip(), _stamp(n.get("created_at"))),
            )
            counts["notes"] += cur.rowcount

    return counts


def meta() -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT key, value FROM app_meta").fetchall()
        data = {r["key"]: r["value"] for r in rows}
        data["demo_mode"] = settings.database_mode == "sqlite"
        return data
