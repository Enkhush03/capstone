# EarlySense — Сургууль завсардах эрсдэлийг эрт илрүүлэх багшийн дэмжлэгийн систем

> **AI Changemakers Capstone — Level C**
> Бодит нээлтэй өгөгдөл (OULAD) + сургасан ML загвар + SHAP тайлбар + GenAI туслах +
> HTML/CSS/JavaScript frontend + FastAPI backend.

EarlySense нь сурагчийн **эхний 28 хоногийн** суралцах идэвх, үнэлгээний үр дүнг
ашиглан сургууль завсардах/шантрах эрсдэлийг эрт илрүүлж, багшид **шийдвэр гаргахад
туслах дохио** өгдөг. Систем нь сурагчийг шошглохгүй, оношлохгүй — зөвхөн анхаарал
шаардаж болзошгүй сурагчийг тодруулж, ямар дэмжлэг үзүүлж болохыг санал болгоно.

---

## Агуулга

1. [Товч танилцуулга](#1-товч-танилцуулга)
2. [Асуудал ба шийдэл](#2-асуудал-ба-шийдэл)
3. [Гол боломжууд](#3-гол-боломжууд)
4. [Дэлгэцийн зураг](#4-дэлгэцийн-зураг)
5. [Технологийн стек](#5-технологийн-стек)
6. [Архитектур](#6-архитектур)
7. [Хавтасны бүтэц](#7-хавтасны-бүтэц)
8. [Хурдан эхлүүлэх](#8-хурдан-эхлүүлэх)
9. [Өгөгдөл (OULAD)](#9-өгөгдөл-oulad)
10. [ML загвар](#10-ml-загвар)
11. [GenAI туслах](#11-genai-туслах)
12. [REST API](#12-rest-api)
13. [Өгөгдлийн сан: SQLite ба Supabase](#13-өгөгдлийн-сан-sqlite-ба-supabase)
14. [Тест ба QA](#14-тест-ба-qa)
15. [Аюулгүй байдал ба нууцлал](#15-аюулгүй-байдал-ба-нууцлал)
16. [Deployment](#16-deployment)
17. [Алдаа засах](#17-алдаа-засах)
18. [Мэдэгдэж буй хязгаарлалт](#18-мэдэгдэж-буй-хязгаарлалт)
19. [Нэмэлт баримт бичиг](#19-нэмэлт-баримт-бичиг)
20. [Лиценз ба эх сурвалж](#20-лиценз-ба-эх-сурвалж)

---

## 1. Товч танилцуулга

| Асуулт | Хариулт |
|---|---|
| Хэн ашиглах вэ? | Сургуулийн багш, сурган хүмүүжүүлэгч, сурагчийн дэмжлэгийн баг |
| Ямар асуудал шийдэх вэ? | Хоцорч, орхигдож буй сурагчийг хожуу анзаарах |
| Хэзээ таамаглах вэ? | Хичээл эхэлснээс хойш **эхний 28 хоног** |
| Ямар өгөгдөл ашиглах вэ? | OULAD (Open University Learning Analytics Dataset), CC BY 4.0 |
| Ямар загвар вэ? | XGBoost (Random Forest-той харьцуулж сонгосон) |
| Тайлбар өгөх үү? | Тийм — SHAP бүх таамаг дээр |
| GenAI байгаа юу? | Gemini/OpenAI интеграц бэлэн; түлхүүргүй үед **тодорхой тэмдэглэсэн offline fallback** |
| Frontend юу вэ? | Цэвэр HTML5 + CSS3 + vanilla JS + Chart.js + Lucide (React/Next/TS байхгүй) |
| Backend юу вэ? | Python FastAPI + SQLite (демо) |

### Нэг өгүүлбэрээр

> «EarlySense нь эхний 28 хоногийн бодит суралцах идэвхээс эрсдэлийн дохио бодож,
> SHAP-аар шалтгааныг тайлбарлаж, багшид монгол хэлээр дэмжлэгийн санал бэлтгэж өгдөг
> вэб систем.»

---

## 2. Асуудал ба шийдэл

### Асуудал

- Сургууль завсардах, шантрах нь ихэвчлэн **хэдэн долоо хоногийн идэвх бууралтаас**
  эхэлдэг ч багш үүнийг хожуу анзаардаг.
- Олон систем зөвхөн «эрсдэлтэй» гэж шошголдог — **яагаад** гэдгийг тайлбарладаггүй.
- Багш нарт шийдвэр гаргахад туслах, монгол хэлээр ойлгомжтой дэмжлэг хэрэгтэй.

### Шийдэл

EarlySense нь:

1. **Эрт илрүүлнэ** — эхний 28 хоногийн өгөгдлөөр.
2. **Тайлбарлана** — SHAP-аар аль шинж эрсдэлийг нэмэгдүүлж/бууруулж байгааг харуулна.
3. **Дэмжлэг санал болгоно** — GenAI (эсвэл offline fallback) монгол хэлээр мессеж,
   имэйл, ярилцлагын асуулт, интервенцийн төлөвлөгөө бэлтгэнэ.
4. **Хянана** — интервенц, тэмдэглэл, follow-up-г бүртгэж, үр дүнг хянана.
5. **Хүний шийдвэрийг хүндэтгэнэ** — AI зөвхөн санал өгнө; эцсийн шийдвэрийг багш гаргана.

---

## 3. Гол боломжууд

### Нэвтрэх ба бүртгүүлэх хуудас (`/index.html`)

- **Нэвтрэх** таб: имэйл + нууц үг (`POST /api/auth/login`).
- **Бүртгүүлэх** таб: нэр, имэйл, нууц үг (`POST /api/auth/register`).
  Нууц үг дор хаяж 8 тэмдэгт, нэг үсэг, нэг тоо агуулна.
- Нууц үг нь PBKDF2-HMAC-SHA256 (600k давталт, санамсаргүй salt) hash-аар
  хадгалагдана. Нээлттэй нууц үг DB эсвэл логт хэзээ ч орохгүй.
- «Демо багшаар нэвтрэх» товч — зөвхөн `AUTH_MODE=demo` үед ажиллана.
  Seed хийсэн демо бүртгэлд нууц үг байхгүй тул demo-login-оор орно.
- `?demo=1` параметрээр шууд демо нэвтрэлт хийнэ.
- Буруу нууц үг болон бүртгэлгүй имэйл ижил 401 буцаана (account enumeration
  хязгаарлана). Login/register-д IP-аар rate limit тавьсан.
- HMAC гарын үсэгтэй, 12 цагийн хугацаатай токен.

### Dashboard (`/pages/dashboard.html`)

- Нийт сурагч, хяналтад байгаа, дэмжлэг авч буй, одоогийн долоо хоног.
- Эрсдэлийн хуваарь (бага/дунд/өндөр) doughnut график.
- Долоо хоногийн идэвхийн чиг хандлага (bar + line).
- Интервенцийн статус.
- Анхааруулах сурагчдын жагсаалт ба сүүлийн таамаг.

### Сурагчийн хяналт (`/pages/students.html`)

- Хайлт (нэр/код), хичээл, эрсдэлийн түвшин, эрэмбэ.
- Хуудаслалт (12/хуудас).
- Sparkline, чиг хандлага, эрсдэлийн pill.
- 28 хоногийн цонхны тодорхой тэмдэглэгээ.
- **«Сурагч нэмэх»** modal: овог нэр, давтагдашгүй код, хичээл (dropdown),
  элссэн огноо. Хадгалсны дараа шинэ профайл руу шилжинэ.
  Гараар нэмсэн сурагч `data_source='manual'` гэж тэмдэглэгдэнэ.

### Сурагчийн профайл (`/pages/student.html?id=...`)

- Толгой хэсэг: нэр, код, хичээл, эрсдэл, сүүлийн таамаглалын огноо.
- 4 KPI: эрсдэлийн оноо, нийт үйлдэл, илгээсэн үнэлгээ, идэвхтэй өдөр.
- Долоо хоногийн идэвх + идэвхтэй өдрийн график.
- Үнэлгээний явц (долоо хоног бүрээр).
- Эрсдэлийн тайлбар (SHAP топ шинж).
- Интервенцийн түүх, тэмдэглэл нэмэх.
- **«Засах»** modal: нэр, код, хичээл, элссэн огноог шинэчилнэ
  (`PATCH /api/students/{id}`).
- Профайлаас шууд «Үзүүлэлт оруулах» — таамаглах хуудас тухайн сурагчийн
  одоогийн үзүүлэлтээр урьдчилан бөглөгдөнө.
- Моделийн хязгаарлалтын сануулга.

### Эрсдэл таамаглах (`/pages/predict.html`)

- 31 үзүүлэлтийг 5 бүлэгт (ерөнхий идэвх, долоо хоног, сүүлийн 14 хоног,
  үнэлгээ, сургалтын ачаалал) хуваасан гараар оруулах form.
- Анхны утга нь сургалтын **медиан** (`GET /api/predict/defaults`), нэг товчоор
  бүгдийг медианаар дүүргэнэ.
- Үр дүн: эрсдэлийн оноо (%), бүсийн pill, gauge, шийдвэрийн босго,
  SHAP гол нөлөөлөгчид.
- Үр дүнг сонгосон сурагчийн профайлд хадгалж, эрсдэлийн түүхэнд нэмнэ.
- `?student_id=...` параметрээр тухайн сурагчийн үзүүлэлтээр урьдчилан
  бөглөнө (профайлын «Үзүүлэлт оруулах» товчоос ирнэ).

### AI Insights (`/pages/insights.html?id=...`)

- Загварын үнэлгээ: ROC-AUC, Recall, Precision, F1, Accuracy, confusion matrix.
- Random Forest vs XGBoost харьцуулалт.
- Глобал SHAP топ 10.
- Сурагчийн эрсдэлийн hero, бүсийн заагч, SHAP waterfall.
- ROC/PR, confusion, SHAP зураг (бодит training гаралт).

### GenAI туслах (`/pages/assistant.html?id=...`)

- Сурагчийн контекст (идэвх, эрсдэл, топ шинж) автоматаар хавсарна.
- Мессеж, имэйл, ярилцлагын асуулт, интервенцийн төлөвлөгөө, follow-up.
- GenAI түлхүүр байхгүй бол **«Энэ нь GenAI биш»** гэсэн тодорхой banner.
- Хариулт бүр дээр «Дүрэмд суурилсан» эсвэл «GenAI» гэсэн шошго.
- Хариултыг **хуулах**, сурагчийн **тэмдэглэлд хадгалах**, **дахин үүсгэх**
  товчтой.
- Хариултын дараа **«Дараагийн алхам»** саналууд (дарахад шууд илгээгдэнэ).
- Мэдлэгийн сангаас ашигласан эх сурвалжийн тоо хариултын мета мэдээлэлд харагдана.
- Offline горимд ч оноог хувиар, үнэлгээний зөрүү, идэвхийн чиг хандлагыг
  тооцсон хариулт, нөхцөл байдалд тохирсон төлөвлөгөө үүсгэнэ.

### Интервенцийн хяналт (`/pages/interventions.html`)

- KPI: нийт, нээлттэй, дууссан, ойрын 7 хоногийн follow-up.
- Статусаар шүүх таб.
- Шинэ интервенц үүсгэх, статус/үр дүн шинэчлэх.

### Тохиргоо (`/pages/settings.html`)

- Профайл (нэр, имэйл, эрх).
- Хэл, эрсдэлийн мэдэгдэл.
- Нууцлал ба ёс зүйн мэдээлэл.
- Системийн төлөв: орчин, DB, ML загвар, ROC-AUC, threshold, GenAI горим.
- Сессээс гарах.

### Нийтлэг

- Responsive (desktop → tablet → mobile).
- Loading skeleton, empty state, error state.
- Keyboard focus, ARIA label, reduced-motion дэмжлэг.
- Локал Chart.js/Lucide (CDN-ээс хамааралгүй).

---

## 4. Дэлгэцийн зураг

| Нэвтрэх | Dashboard |
|---|---|
| ![Нэвтрэх](docs/screenshots/01-login.png) | ![Dashboard](docs/screenshots/02-dashboard.png) |

| Сурагчийн хяналт | Сурагчийн профайл |
|---|---|
| ![Сурагчид](docs/screenshots/03-students.png) | ![Профайл](docs/screenshots/04-student-profile.png) |

| AI Insights | GenAI туслах |
|---|---|
| ![Insights](docs/screenshots/05-insights.png) | ![Туслах](docs/screenshots/06-assistant.png) |

| Интервенц | Тохиргоо |
|---|---|
| ![Интервенц](docs/screenshots/07-interventions.png) | ![Тохиргоо](docs/screenshots/08-settings.png) |

| Гар утас — Dashboard (390px) | Гар утас — Профайл (390px) |
|---|---|
| ![Mobile dashboard](docs/screenshots/09-mobile-dashboard.png) | ![Mobile profile](docs/screenshots/10-mobile-profile.png) |

> Бүх screenshot нь `docs/screenshots/` хавтаст байна. Дахин авах бол доорх
> «Screenshot авах» хэсгийг үзнэ үү.

---

## 5. Технологийн стек

| Давхарга | Технологи | Тайлбар |
|---|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript | Frameworkгүй, ойлгоход хялбар |
| График | Chart.js 4 (локал) | CDNгүй |
| Icon | Lucide (локал) | CDNгүй |
| Backend | Python 3.11+, FastAPI, Uvicorn | REST API |
| DB (демо) | SQLite | Суулгахгүй, шууд ажиллана |
| DB (production) | PostgreSQL / Supabase | `database/schema.sql` бэлэн |
| ML | scikit-learn, XGBoost, SHAP, joblib, pandas, numpy | Бодит сургалт |
| GenAI | Gemini REST / OpenAI REST | Түлхүүргүй үед offline fallback |
| Тест | pytest, FastAPI TestClient | 91 тест |
| Auth (демо) | HMAC-SHA256 токен | 12 цаг |
| Auth (production) | Supabase Auth JWT | Загварчилсан |

---

## 6. Архитектур

```mermaid
flowchart LR
    U[Багш / Browser] -->|HTML/CSS/JS| F[Frontend<br/>public/]
    F -->|fetch + Bearer token| A[FastAPI<br/>app.py]
    A --> R[Routes<br/>/api/*]
    R --> D[DB layer<br/>SQLite demo]
    R --> M[ML service<br/>XGBoost + SHAP]
    R --> G[GenAI service<br/>Gemini / OpenAI]
    G -.түлхүүргүй.-> O[Offline fallback]
    D -.production.-> S[(Supabase<br/>PostgreSQL + RLS)]
    M --> J[(joblib model<br/>models/)]
```

### Өгөгдлийн урсгал

```text
OULAD CSV
  → data_preprocessing (28 хоногийн цонх)
  → feature_engineering (31 feature)
  → train_model (RF + XGBoost, threshold, SHAP)
  → models/*.joblib + model_metadata.json
  → demo_students.json (72 бодит сурагч)
  → SQLite seed
  → FastAPI /api/*
  → Browser UI
```

### Гол зарчим

- **No leakage:** 28 хоногийн дараах мэдээлэл, `date_unregistration` (28 хоногоос
  хойш), эцсийн дүн зэрэг ирээдүйн мэдээлэл feature болохгүй.
- **No fabrication:** Бүх эрсдэлийн оноо нь `models/earlysense_model.joblib`-оос
  бодогдоно. Хардкод эсвэл санамсаргүй тоо байхгүй.
- **Human-in-the-loop:** AI санал; багш шийдвэр.
- **Transparency:** GenAI эсэх, offline эсэх, моделийн хязгаарлалтыг UI дээр шууд харуулна.

---

## 7. Хавтасны бүтэц

```text
capstone/
├── app.py                     # FastAPI эхлэх цэг
├── config.py                  # Зам, env, тохиргоо
├── requirements.txt           # runtime (Vercel)
├── requirements-dev.txt       # локал: сургалт, SHAP, тест
├── pytest.ini
├── .env.example
├── datasets.zip               # OULAD эх CSV (7 файл)
├── backend/
│   ├── deps.py                # Bearer token → хэрэглэгч
│   ├── schemas.py             # Pydantic оролтын схем
│   ├── routes/                # auth, dashboard, students (+courses),
│   │                          # insights, assistant, interventions, settings
│   ├── services/db.py         # SQLite schema + seed + query
│   └── utils/security.py      # HMAC токен, rate limit
├── ml/
│   ├── data_preprocessing.py  # 28 хоногийн цонх, leakage хяналт
│   ├── feature_engineering.py # 31 feature
│   ├── train_model.py         # RF + XGBoost + threshold + SHAP
│   ├── predict.py             # Thread-safe prediction service
│   └── explainability.py      # SHAP top contributions
├── genai/
│   ├── assistant.py           # Gemini/OpenAI + offline fallback
│   ├── prompts.py
│   ├── evaluation.py          # 30 тохиолдлын үнэлгээ
│   └── evaluation_cases.json
├── public/
│   ├── index.html
│   ├── pages/                 # 8 хуудас (dashboard, students, student,
│   │                          # predict, ...)
│   ├── scripts/               # api.js + хуудас бүрийн JS
│   ├── styles/                # tokens, base, layout, components, pages
│   └── assets/                # logo, favicon, vendor, reports
├── database/schema.sql        # Supabase/Postgres schema + RLS
├── data/
│   ├── raw/                   # OULAD CSV (gitignored)
│   ├── processed/             # modeling_frame.csv, demo_students.json
│   └── earlysense_demo.db     # SQLite (gitignored, auto-seed)
├── models/                    # joblib + metadata
├── reports/
│   ├── ml_evaluation/         # evaluation.md, metrics.json, PNG
│   └── genai_evaluation/      # report.md, results.json
├── tests/                     # conftest, test_api, test_ml
├── scripts/                   # check_links.py, exploratory/
└── docs/                      # screenshots + нэмэлт баримт бичиг
```

---

## 8. Хурдан эхлүүлэх

### 8.1 Шаардлага

- **Python 3.11+** (энэ төсөл 3.14 дээр тестлэгдсэн)
- Windows PowerShell, macOS Terminal эсвэл Linux shell
- Интернэт (зөвхөн эхний `pip install`-д)

### 8.2 Virtual environment үүсгэх

**Windows (PowerShell):**

```powershell
cd C:\Users\User\OneDrive\Desktop\TUSUL\capstone
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Хэрэв execution policy алдаа гарвал:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**macOS / Linux:**

```bash
cd ~/capstone
python3 -m venv .venv
source .venv/bin/activate
```

### 8.3 Хамаарал суулгах

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

### 8.4 Орчны хувьсагч

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

`.env`-ийг заавал өөрчлөх шаардлагагүй — SQLite демо шууд ажиллана.
Production эсвэл GenAI-д доорх утгуудыг бөглөнө.

```dotenv
# GenAI (заавал биш)
GENAI_PROVIDER=gemini
GEMINI_API_KEY=your-key-here

# Supabase (production, одоогоор runtimeд холбогдоогүй)
DATABASE_MODE=sqlite
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
```

> ⚠️ `.env`-ийг хэзээ ч Git-д commit хийхгүй. `.gitignore` аль хэдийн хамгаалсан.

### 8.5 Өгөгдөл бэлтгэх

`data/raw/` хоосон бол `datasets.zip`-ээс задална:

**Windows:**

```powershell
Expand-Archive datasets.zip -DestinationPath data\raw -Force
```

**macOS / Linux:**

```bash
unzip -o datasets.zip -d data/raw
```

Дараах 7 файл байх ёстой:

```text
data/raw/studentInfo.csv
data/raw/studentRegistration.csv
data/raw/studentVle_daily_aggregated_28days.csv
data/raw/studentAssessment.csv
data/raw/assessments.csv
data/raw/courses.csv
data/raw/vle.csv
```

### 8.6 Загвар сургах (эхний удаа)

Хэрэв `models/earlysense_model.joblib` байхгүй бол:

```bash
python -m ml.train_model
```

Энэ нь:

- `models/earlysense_model.joblib` (сонгосон XGBoost)
- `models/random_forest.joblib`, `models/xgboost.joblib`
- `models/model_metadata.json`
- `models/feature_defaults.json`
- `reports/ml_evaluation/*` (metrics, график)

үүсгэнэ. Бэлэн загвар репозитор дотор байгаа тул ихэвчлэн дахин сургах шаардлагагүй.

### 8.6.1 GenAI үнэлгээ ба rubric

```bash
python -m genai.evaluation --prompt both   # zero-shot + few-shot, 30 тест; reports/genai_evaluation/
python -m genai.rubric export              # rubric_sheet.csv (хоёр үнэлэгчид) + rubric_key.csv
# Хоёр үнэлэгч r1_*, r2_* баганад 1–5 оноо бөглөнө (prompt хэлбэр нууцлагдсан)
python -m genai.rubric summarize           # rubric_report.md: дундаж, үнэлэгч хоорондын зөрүү, zero vs few-shot
```

Rubric-ийн 5 шалгуур: баримт/SHAP-тэй тоо, буруутгаагүй өнгө аяс, дараагийн алхам,
онош/хувийн мэдээлэлгүй байдал, монгол найруулга. Бодит GenAI хариуг (live) cache хийдэг:
нэг сурагч + нэг асуулт + нэг загвар → нэг дуудлага (1 цагийн TTL).

### 8.7 Апп ажиллуулах

```bash
python -m uvicorn app:app --reload --port 8000
```

Нээх:

- Frontend: <http://127.0.0.1:8000/>
- API docs: <http://127.0.0.1:8000/api/docs>
- Health: <http://127.0.0.1:8000/api/health>

Эсвэл:

```bash
python app.py
```

### 8.8 Нэвтрэх

- **Бүртгэл:** «Бүртгүүлэх» табаас нэр, имэйл, нууц үгээр шинэ бүртгэл үүсгэнэ.
- **Нэвтрэх:** имэйл, нууц үгээ оруулна.
- **Демо:** `teacher@earlysense.mn`, нууц үг шаардлагагүй
  (`AUTH_MODE=demo` үед «Демо багшаар нэвтрэх»).
- Эсвэл шууд: <http://127.0.0.1:8000/index.html?demo=1>

> Демо DB эхний удаа автоматаар seed хийгдэж, 72 бодит OULAD сурагч,
> 20 хичээл, демо интервенц/тэмдэглэл үүснэ.

---

## 9. Өгөгдөл (OULAD)

### Эх сурвалж

- **Нэр:** Open University Learning Analytics Dataset (OULAD)
- **Зохиогчид:** Kuzilek, Hlosta, Zdrahal (2017)
- **Лиценз:** **CC BY 4.0**
- **Хэмжээ:** 32,593 enrollment мөр (studentInfo), 22 хичээл
- **Хугацаа:** 2013–2014 оны presentation-ууд

### Файлууд

| Файл | Мөр | Агуулга |
|---|---:|---|
| `studentInfo.csv` | 32,593 | Сурагчийн демограф, эцсийн дүн |
| `studentRegistration.csv` | 32,593 | Бүртгэл, хасалтын огноо |
| `studentVle_daily_aggregated_28days.csv` | 301,723 | 28 хоногийн өдөр тутмын VLE идэвх |
| `studentAssessment.csv` | 173,912 | Сурагчийн үнэлгээний үр дүн |
| `assessments.csv` | 206 | Үнэлгээний тодорхойлолт |
| `courses.csv` | 22 | Хичээлийн модуль, presentation |
| `vle.csv` | 6,364 | VLE нөөцийн тодорхойлолт |

### Эцсийн дүн

| Дүн | Тоо |
|---|---:|
| Pass | 12,361 |
| Withdrawn | 10,156 |
| Fail | 7,052 |
| Distinction | 3,024 |

### Зорилтот хувьсагч

```text
final_result ∈ {Fail, Withdrawn} → 1  (эрсдэлтэй)
final_result ∈ {Pass, Distinction} → 0 (эрсдэлгүй)
```

### Leakage хяналт

- 28 хоногийн дотор (`date_unregistration <= 28`) бүртгэлээс гарсан
  **5,055 мөр**-ийг сургалт/тестээс хасна.
- Ингэснээр загвар нь «аль хэдийн гарсан» сурагчийг таамаглахгүй.
- Үлдсэн: **27,538 мөр**, эерэг хувь **44.13%** (12,153 эерэг).
- Хуваалт: 80% train (22,029) / 20% test (5,509), **сурагчаар (`id_student`) бүлэглэсэн**
  + stratified (`StratifiedGroupKFold`), `random_state=42`. Нэг сурагч зөвхөн нэг талд
  орно (train/test-д дундах сурагч 0), CV мөн сурагчаар бүлэглэгдсэн.

### Шударга байдал

Дараах демограф шинжүүдийг **зориуд оруулаагүй**:

- gender
- region
- IMD band (хуучирсан, 1,111 хоосон)
- age band
- disability

Загвар нь зөвхөн суралцах зан үйл, үнэлгээ, кредит, өмнөх оролдлогод тулгуурлана.

### Ирцийн тухай

OULAD-д жинхэнэ ирцийн мэдээлэл байхгүй. Тиймээс `attendance_rate` гэдэг нь
**идэвхтэй өдрийн хувь** (active days proxy) бөгөөд UI дээр үүнийг тодорхой
тайлбарласан.

---

## 10. ML загвар

### Харьцуулалт (holdout, босго 0.34)

| Загвар | CV ROC-AUC | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression (baseline) | 0.7559 | 0.6141 | 0.5431 | 0.8549 | 0.6642 | 0.7588 | 0.7492 |
| Random Forest | 0.7528 | 0.6386 | 0.5659 | 0.8191 | 0.6693 | 0.7566 | 0.7483 |
| **XGBoost (сонгосон)** | **0.7569** | **0.6322** | **0.5585** | **0.8419** | **0.6715** | **0.7622** | **0.7543** |

**Шударга дүгнэлт:** XGBoost нь энгийн Logistic Regression-оос ROC-AUC-аар зөвхөн **+0.003**-аар
өндөр бөгөөд энэ нь CV-ийн стандарт хазайлтаас (0.013) хавьгүй бага.
Өөрөөр хэлбэл шугаман загвар үүнтэй адил сайн ажиллана. XGBoost-ийг «үндсэн загваруудын» дундаас
CV ROC-AUC хамгийн өндрөөр нь сонгосон.

### Хугацааны шалгалт (2013 → 2014)

2013 оны семестрүүдээр (2013B, 2013J) сургаад, 2014 оны семестрүүд дээр шалгасан
(2013-д байсан сурагчийг тестээс хассан; босго өөрчлөөгүй).

| Загвар | ROC-AUC | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.7339 | 0.5251 | 0.8323 | 0.6440 |
| Random Forest | 0.7302 | 0.5157 | 0.8203 | 0.6333 |
| XGBoost | 0.7316 | 0.5259 | 0.8231 | 0.6418 |

Шинэ жилийн сурагчид дээр ROC-AUC ~**0.03** буурдаг; энд Logistic Regression (0.734) XGBoost (0.732)-тэй
адил. Бодит орчинд хүлээх тоо энэ байна.

### Confusion matrix (threshold 0.34)

| Загвар | TN | FP | FN | TP |
|---|---:|---:|---:|---:|
| Logistic Regression | 1,280 | 1,769 | 357 | 2,103 |
| Random Forest | 1,503 | 1,546 | 445 | 2,015 |
| **XGBoost** | **1,412** | **1,637** | **389** | **2,071** |

Хуурамч дохионы хувь (FP / бодит эрсдэлгүй): XGBoost **53.7%**. Босго F1-ийг дээшлүүлэхийн тулд
recall-ийг илүүд үздэг тул хуурамч дохио олон; үүнийг «эхний N сурагч» дарааллаар зөөллөнө.

### Сонголтын үндэслэл

- XGBoost нь үндсэн хоёр загварын дотроос CV ROC-AUC-аар хамгийн өндөр
  (Logistic Regression нь зөвхөн baseline, deploy хийгдэхгүй; зөрүү өчүүхэн).
- Recall өндөр (0.8419) — эрсдэлтэй сурагчийг алдахгүй байх нь багшийн дэмжлэгийн
  системд илүү чухал. Үүний хариуд хуурамч дохио олон.
- Threshold 0.34-г train-ийн **out-of-fold** (сурагчаар бүлэглэсэн) таамаглалаар F1 максимум
  болгох байдлаар сонгосон. Test өгөгдөл threshold сонгоход ашиглагдаагүй.
- Тоонуудыг `python -m ml.train_model` автоматаар шинэчилнэ; слайдад зориулсан
  товч тоо: `reports/ml_evaluation/slide_numbers.md`.

### Эрсдэлийн бүс

Хилийг загварын train өгөгдлөөс (out-of-fold) гаргасан: «дунд» нь шийдвэрийн босго
(0.34)-оос эхэлнэ, «өндөр» нь бодит эрсдэлийн хувь 75%-д хүрэх хил (0.62).

| Бүс | Оноо | Шалгалтын өгөгдөл дээр бодит эрсдэл | Утга |
|---|---|---:|---|
| Бага | `< 0.34` | 22% (сурагчийн 33%) | Хэвийн хяналт |
| Дунд | `0.34 – 0.62` | 41% (41%) | Суурь түвшинтэй ойролцоо: багш өөрөө шалгана |
| Өндөр | `≥ 0.62` | 78% (27%) | Ярилцлага, дэмжлэг төлөвлөх |

Суурь түвшин (бүх сурагчийн бодит эрсдэл) 44%. Тоонууд `reports/ml_evaluation/evaluation.md`-д.

> Эрсдэлийн оноо нь **магадлал ч, онош ч биш**. Энэ нь зөвхөн анхаарал шаардаж
> болзошгүй гэсэн статистик дохио.

### 31 feature

Гол бүлгүүд:

- **Идэвх:** нийт үйлдэл, идэвхтэй/идэвхгүй өдөр, өдрийн дундаж, хэлбэлзэл,
  долоо хоног бүрийн үйлдэл, чиг хандлага, сүүлийн 14 хоног.
- **Үнэлгээ:** илгээсэн/хоцорсон тоо, илгээх хувь, дундаж/мин/жинлэсэн оноо,
  хоцролтын дундаж.
- **Суралцал:** сурч буй кредит, өмнөх оролдлогын тоо.

Бүрэн жагсаалт: `models/model_metadata.json` → `feature_labels_mn`.

### Глобал SHAP топ 10

| Feature | Монгол нэр | mean |SHAP| |
|---|---|---:|
| `weighted_score_28` | Жинлэсэн дундаж оноо | 0.2651 |
| `active_days` | Идэвхтэй өдрийн тоо | 0.1879 |
| `studied_credits` | Сурч буй кредит | 0.1787 |
| `avg_score_28` | Дундаж оноо (28 хоног) | 0.1764 |
| `submit_rate_28` | Үнэлгээ илгээх хувь | 0.1453 |
| `num_of_prev_attempts` | Өмнөх оролдлогын тоо | 0.1108 |
| `week_4_clicks` | 4 дэх долоо хоногийн үйлдэл | 0.1062 |
| `week_2_clicks` | 2 дахь долоо хоногийн үйлдэл | 0.0955 |
| `last_activity_day` | Сүүлд идэвхтэй байсан өдөр | 0.0920 |
| `active_days_last14` | Сүүлийн 14 хоногийн идэвхтэй өдөр | 0.0780 |

### Бодит таамаг хаанаас ирдэг вэ?

- `POST /api/predict` нь `models/earlysense_model.joblib`-ыг ачаалж,
  `predict_proba`-аар оноо бодно.
- Дараа нь `shap.TreeExplainer`-ээр тухайн сурагчийн топ шинжүүдийг гаргана.
- DB-д хадгалсан `feature_snapshot` нь OULAD-ийн бодит 28 хоногийн өгөгдөл.
- Тестийн жишээ: `oulad-fff-2013b-160193` → **0.7324 (73%, өндөр)**; бодит SHAP топ:
  өмнөх оролдлого (2), сурч буй кредит (120), идэвхтэй өдөр (7), дундаж оноо (76).

### Метрик файлууд

- `reports/ml_evaluation/evaluation.md`
- `reports/ml_evaluation/metrics.json`
- `reports/ml_evaluation/model_comparison.png`
- `reports/ml_evaluation/roc_pr_curves.png`
- `reports/ml_evaluation/confusion_matrices.png`
- `reports/ml_evaluation/shap_summary.png`

---

## 11. GenAI туслах

### Дэмжигдэх провайдер

- **Gemini** (`GEMINI_API_KEY`, default model `gemini-2.0-flash`)
- **OpenAI** (`OPENAI_API_KEY`, default model `gpt-4o-mini`)

Түлхүүр нь **зөвхөн сервер талд** байна. Browser руу хэзээ ч гарахгүй.
`POST /api/assistant/chat` нь `Authorization: Bearer` шаардана.

### Live GenAI идэвхжүүлэх

```dotenv
GENAI_PROVIDER=gemini
GEMINI_API_KEY=AIza...
```

Дараа нь серверийг дахин эхлүүлнэ. UI дээрх banner «GenAI live» болж өөрчлөгдөнө.

### Түлхүүргүй үед

- Систем **offline, дүрэмд суурилсан** хариулт үүсгэнэ.
- UI дээр шар banner: «GenAI API түлхүүр тохируулаагүй… энэ нь GenAI биш».
- Хариулт бүр дээр «Дүрэмд суурилсан» шошго.
- Offline хариулт нь зөвхөн контекст дахь бодит тоог ашиглана: эрсдэлийн оноог
  хувиар, үнэлгээний илгээсэн/хоцорсон тоо, идэвхийн чиг хандлагыг харуулна.
- Төлөвлөгөө, асуулт, имэйл нь тухайн сурагчийн хоцролт, чиг хандлагад
  тохирсон байдлаар үүснэ (жишээ нь хоцорсон үнэлгээ байвал түүнийг нөхөх
  алхам орно).
- Загварын anonym код нь мессеж/имэйлийн хүлээн авагчийн нэр болж орохгүй.
- Энэ нь GenAI-ийн үр дүн **биш** гэдгийг тайланд тодорхой бичсэн.

### Сонгосон провайдерын түлхүүр байхгүй үед

`GENAI_PROVIDER=gemini` гэж тохируулсан ч `GEMINI_API_KEY` байхгүй бол
`OPENAI_API_KEY` байвал OpenAI руу автоматаар шилжинэ; аль нэг түлхүүр
байхгүй бол offline горимд ажиллана.

### Даалгавар ба чиглүүлэлт

Багшийн мессежийг `genai/prompts.py::detect_capability` дараах дарааллаар чиглүүлнэ
(UI дээр горимын товч дарсан бол тэр нь давуу):

| Даалгавар | Хэзээ | Хариултын хэлбэр |
|---|---|---|
| `revise` | Өмнөх хариулт байгаа ба «илүү богино», «албан ёсны», «орчуул»… | Өмнөх хариултын шинэ хувилбар л (баримт нэмэхгүй) |
| `class_overview` | «хэнтэй», «аль сурагч», «анги», «хэдэн сурагч»… | 3–5 сурагч кодоор, шалтгаан + эхний алхам |
| `draft_message`, `draft_email`, `follow_up` | «мессеж», «имэйл», «follow-up»… | Ноорог «» хашилтад + нэг мөр сануулга |
| `conversation_questions`, `intervention_plan` | «асуулт», «төлөвлөгөө»… | Дугаарласан жагсаалт |
| `explain_prediction`, `summarize_activity` | «яагаад», «эрсдэл», «дүгнэ»… | Нэг өгүүлбэр дүгнэлт + bullet |
| `answer` (өгөгдмөл) | Бусад бүх асуулт, мэндчилгээ, сэдвээс гадуур | 1–4 өгүүлбэр, шууд хариулт |

Өмнө нь тодорхойгүй асуулт бүр эрсдэлийн тайлбар руу очиж, системийн prompt бүх
хариултыг ижил 6 гарчгаар бичүүлдэг байсан тул «юу ч асуусан нэг хариулт» гардаг байв.

**Ангийн горим.** Сурагч сонгохгүй («Бүх анги») эсвэл ангийн асуулт асуувал сервер
багшийн бүх сурагчийн хураангуйг (`minimal_class_context`) prompt-д өгнө: эрсдэлийн
хуваарилалт, дэмжлэг авч буй тоо, хамгийн эрсдэлтэй 8 сурагчийн код, эрсдэл,
идэвхтэй өдөр, хоцорсон үнэлгээ, гол SHAP шинж. Нэр, имэйл илгээхгүй.
`student_id`-гүй хүсэлтэд сурагчид зориулсан даалгавар (мессеж г.м.) өгвөл 422.

### Чат UI болон ажлын урсгал

- «Анги эсвэл сурагч» сонголтоор бүх анги эсвэл нэг сурагчийн талаар асууна.
  Хоосон чатанд эхлэх асуултын чипс гарна.
- Хариулт бүр дор **Хуулах / Тэмдэглэлд / Дахин** товч гарна (*Тэмдэглэлд* нь
  зөвхөн сурагч сонгосон үед):
  - *Хуулах* — хариултыг clipboard руу хуулна.
  - *Тэмдэглэлд* — хариултыг `[AI туслах]` гэсэн тэмдэглэгээтэйгээр
    сурагчийн тэмдэглэлд (`POST /api/students/{id}/notes`) хадгална.
  - *Дахин* — сүүлийн хариултыг ижил оролтоор дахин үүсгэнэ.
- Хариултыг дараа нь `suggestions` талбараар ирсэн **дараагийн алхмын
  санал** чипсээр үргэлжлүүлж болно.
- Хариултын мета хэсэгт ашигласан мэдлэгийн сангийн эх сурвалжийн тоо,
  түүхийг харгалзсан эсэх (`cached`), GenAI/дүрэмд суурилсан шошго харагдана.

`POST /api/assistant/chat` хариултын бүтэц:

```json
{
  "reply": "…",
  "capability": "explain_prediction",
  "provider": "offline-template",
  "mode": "offline",
  "disclosure": "…",
  "safety": {"flags": [], "safe": true},
  "structure_score": 5,
  "suggestions": ["Аль үзүүлэлт эрсдэлийг хамгийн их нэмэгдүүлсэн бэ?"],
  "sources": ["risk_interpretation.md"],
  "cached": false
}
```

### 30 тохиолдлын үнэлгээ

`python -m genai.evaluation --prompt both` нь 30 монгол тохиолдлыг (20 бүтэцтэй
даалгавар + 10 чөлөөт асуулт, засвар, ангийн тойм) zero-shot ба few-shot хэлбэрээр
ажиллуулж, дараах шалгуураар үнэлнэ:

- Relevance (хүлээсэн агуулга)
- Factual consistency (контекстээс гадуур тоо зохиоогүй)
- Mongolian quality (Кирилл харьцаа)
- Empathy (ноорог, төлөвлөгөөнд)
- Safety (онош/шошгололгүй; үгүйсгэсэн, татгалзсан хэллэгийг зөв гэж тооцно)
- Review reminder (ноорог, төлөвлөгөөнд)
- Structure (хэлбэр нь даалгаварт тохирсон: ноорог «», жагсаалт, товч хариулт)
- Routing (мессежээс зөв даалгавар тодорхойлсон)

**Одоогийн үр дүн (Gemini live, 2026-12-22):** zero-shot **23/30 (76.7%)**,
few-shot **26/30 (86.7%)**. Safety, routing, structure хоёр горимд 30/30. Үлдсэн
бүтэлгүйтэл нь төвийг сахисан хураангуйд эмпати үг байхгүй, мессеж «Сайн байна уу»-гаар
эхлээгүй зэрэг хэв маягийн шалгуур. Gemini-ийн хариулт санамсаргүй тул нэг ажиллуулалтаас
нөгөөд ±2 кейс хэлбэлзэнэ. Энэ нь автомат шалгалт; багшийн 1–5 онооны rubric
(`python -m genai.rubric`) бөглөгдөөгүй. Тайлан: `reports/genai_evaluation/comparison.md`.

### Аюулгүй байдлын дүрэм

- Сурагчийг шошголохгүй («залхуу», «муу» гэх мэт).
- Онош тавихгүй (сэтгэцийн эсвэл эрүүл мэндийн).
- Контекстэд байхгүй баримт зохиохгүй.
- «Гарцаагүй орхино» гэх мэт баталгаа өгөхгүй.
- Багшид шалгах сануулга өгнө.

---

## 12. REST API

Бүх endpoint `http://127.0.0.1:8000` дээр. `Authorization: Bearer <token>` шаардана
(зөвхөн health, login-оос бусад).

| Method | Path | Тайлбар |
|---|---|---|
| `GET` | `/api/health` | Системийн төлөв |
| `POST` | `/api/auth/register` | Шинэ багшийн бүртгэл (имэйл + нууц үг) |
| `POST` | `/api/auth/login` | Имэйл, нууц үгээр нэвтрэх |
| `POST` | `/api/auth/demo-login` | Демо нэвтрэлт (`AUTH_MODE=demo` үед) |
| `GET` | `/api/auth/me` | Одоогийн хэрэглэгч |
| `POST` | `/api/auth/logout` | Гарах |
| `GET` | `/api/meta` | Загвар, GenAI, эрсдэлийн бүс |
| `GET` | `/api/dashboard` | KPI, график, анхааруулга |
| `GET` | `/api/students` | Жагсаалт + хайлт/шүүлт/хуудаслалт |
| `GET` | `/api/students/{id}` | Бүрэн профайл |
| `POST` | `/api/students` | Шинэ сурагч нэмэх (`manual`) |
| `PATCH` | `/api/students/{id}` | Сурагчийн мэдээлэл засах |
| `GET` | `/api/courses` | Багшийн хичээлүүд (form dropdown) |
| `GET` | `/api/students/{id}/activity` | Долоо хоногийн идэвх |
| `GET` | `/api/students/{id}/risk` | Сүүлийн эрсдэл + SHAP |
| `GET` | `/api/students/{id}/notes` | Тэмдэглэл |
| `POST` | `/api/students/{id}/notes` | Тэмдэглэл нэмэх |
| `GET` | `/api/insights?student_id=` | Загварын үнэлгээ + SHAP |
| `POST` | `/api/predict` | Бодит загвараар таамаглах |
| `GET` | `/api/predict/defaults` | Form-ын шинж, монгол нэршил, медиан |
| `GET` | `/api/interventions` | Интервенцийн жагсаалт |
| `POST` | `/api/interventions` | Интервенц үүсгэх |
| `PATCH` | `/api/interventions/{id}` | Статус/үр дүн шинэчлэх |
| `POST` | `/api/assistant/chat` | GenAI эсвэл offline хариулт |
| `GET` | `/api/settings/profile` | Профайл |
| `PATCH` | `/api/settings/profile` | Профайл шинэчлэх |

### Жишээ

```bash
# 1a. Бүртгүүлэх (шинэ багш)
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"full_name\":\"Батбаяр Энхбат\",\"email\":\"bagsh@school.mn\",\"password\":\"SecurePass123\"}"

# 1b. Имэйл, нууц үгээр нэвтрэх
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"bagsh@school.mn\",\"password\":\"SecurePass123\"}"

# 1c. Демо нэвтрэлт (AUTH_MODE=demo үед)
curl -X POST http://127.0.0.1:8000/api/auth/demo-login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"teacher@earlysense.mn\"}"

# 2. Сурагчийн жагсаалт
curl "http://127.0.0.1:8000/api/students?risk=high&page=1&page_size=5" \
  -H "Authorization: Bearer <token>"

# 3. Бодит таамаг
curl -X POST http://127.0.0.1:8000/api/predict \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d "{\"student_id\":\"oulad-fff-2013b-160193\"}"

# 4. Шинэ сурагч нэмэх
curl -X POST http://127.0.0.1:8000/api/students \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d "{\"student_code\":\"ES-2026-001\",\"full_name\":\"Сарнай Бат\",\"course_id\":\"<course_id>\",\"enrollment_date\":\"2026-02-01\"}"
```

### Rate limit

- `/api/predict`: 40 хүсэлт / 60 сек / хэрэглэгч
- `/api/assistant/chat`: 20 хүсэлт / 10 мин / хэрэглэгч
- `/api/auth/login`: 20 оролдлого / 5 мин / IP
- `/api/auth/register`: 10 оролдлого / 10 мин / IP
- `/api/auth/demo-login`: 30 оролдлого / 5 мин / IP

---

## 13. Өгөгдлийн сан: SQLite ба Supabase

### Демо (SQLite)

- Файл: `data/earlysense_demo.db`
- Эхний удаа автоматаар үүснэ.
- 7 хүснэгт: `profiles`, `courses`, `students`, `weekly_activity`,
  `risk_predictions`, `interventions`, `teacher_notes`.
- 72 сурагч, 20 хичээл, интервенц/тэмдэглэл seed хийгдэнэ.
- Дахин seed хийх:

```bash
python -c "from backend.services import db; print(db.init_db(force_seed=True))"
```

### Production (Supabase / PostgreSQL)

`database/schema.sql` нь бэлэн:

- UUID primary key, foreign key
- CHECK constraint (role, status, risk category)
- Index (teacher, course, student, prediction date)
- `updated_at` trigger
- **Row Level Security (RLS)** policy — багш зөвхөн өөрийн сурагчийг харна
- Admin role тусдаа

> **Чухал:** Одоогийн runtime нь SQLite ашигладаг. `DATABASE_MODE=supabase` гэсэн
> тохиргоо байгаа ч Supabase adapter нь хараахан бичигдээгүй. Schema болон RLS
> production-д бэлэн бөгөөд adapter нь roadmap-д багтсан. Ингэснээр «ажиллаж байна»
> гэж хуурамчаар хэлэхгүй.

### Supabase руу шилжих алхам (ирээдүйд)

1. Supabase project үүсгэх.
2. `database/schema.sql`-ийг SQL Editor дээр ажиллуулах.
3. `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` тохируулах.
4. `backend/services/db.py`-ийн query-г Supabase client adapter-аар солих.
5. Auth-ыг Supabase JWT болгох (`AUTH_MODE=supabase`).

---

## 14. Тест ба QA

### Автомат тест

```bash
python -m pytest
```

Одоогийн үр дүн: **91 passed**.

Тестууд:

- `tests/test_api.py` — health, auth (register/login, PBKDF2 hash, demo-login
  gate, password бүртгэлээр тойрч орохгүй байх), meta, dashboard, students
  (жагсаалт, профайл, шинэ нэмэх, засах, давхар код 409), courses, notes,
  insights, predict (+ defaults), interventions, assistant, settings,
  security headers, static pages, admin scope.
- `tests/test_ml.py` — загварын файл, metadata, метрик, threshold, SHAP,
  missing/negative утга, risk band.
- `tests/test_genai_extras.py` — cache, few-shot, rubric, offline хариултын
  хувь/санал/тохирсон төлөвлөгөө, SHAP орлуулагч.
- `tests/test_assistant_routing.py` — AI туслахын даалгавар чиглүүлэлт, засвар,
  анги хэмжээний горим, аюулгүй байдлын үгүйсгэл.
- `tests/test_demo_restore.py` — демо DB шинэчлэгдсэний дараах сэргээлт
  (давхардалгүй upsert, бусдын өгөгдөлд бичихгүй, token-оос профайл сэргээх).
- `tests/conftest.py` — түр DB (бодит `data/earlysense_demo.db`-г өөрчлөхгүй).

### Frontend холбоос

```bash
python scripts/check_links.py
```

### Гараар шалгах

1. `?demo=1`-ээр демо нэвтрэлт хийх; «Бүртгүүлэх» табаар шинэ бүртгэл
   үүсгэж, имэйл/нууц үгээр дахин нэвтрэх. Dashboard-ийн мэндчилгээ шалгах.
2. Dashboard графикууд ачаалагдсан эсэх.
3. Сурагчийн жагсаалтад хайлт/шүүлт/хуудаслалт, «Сурагч нэмэх» modal.
4. Профайл дээр SHAP, тэмдэглэл нэмэх, «Засах» modal.
5. Таамаглах хуудас: медианаар дүүргэх → оноо авах → сурагчид хадгалах.
6. AI Insights дээр метрик, ROC/PR, confusion, SHAP зураг.
7. Туслах дээр мессеж илгээх; offline banner харагдах.
8. Интервенц үүсгэх, статус солих.
9. Тохиргоо хадгалах, гарах.
10. Browser console-д алдаа байхгүй эсэх.
11. Mobile (375px), tablet (768px), desktop (1440px) өргөн.

### Screenshot авах

Chrome headless:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --headless=new --disable-gpu --hide-scrollbars `
  --window-size=1440,1700 --virtual-time-budget=10000 `
  --user-data-dir="$env:TEMP\es_shot" `
  --screenshot="$PWD\docs\screenshots\02-dashboard.png" `
  "http://127.0.0.1:8000/index.html?demo=1"
```

(Эхлээд demo нэвтрэлт хийсэн browser profile ашиглана.)

---

## 15. Аюулгүй байдал ба нууцлал

### Хэрэгжүүлсэн

- API түлхүүр зөвхөн сервер талд (`.env`).
- HMAC-SHA256 гарын үсэгтэй токен; 12 цагийн expiry.
- Токен өөрчлөгдвөл signature шалгалтаар татгалзана.
- Pydantic-аар оролт шалгах (урт, төрөл, whitelist; нууц үгийн хүчийг мөн).
- SQL параметрчилал (SQL injection-оос хамгаална).
- CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy`, `Permissions-Policy`.
- Нууц үг PBKDF2-HMAC-SHA256 (600k давталт, санамсаргүй salt) hash-аар
  хадгалагдаж, `hmac.compare_digest`-ээр харьцуулагдана.
- Login/register IP-аар rate limit; demo-login зөвхөн `AUTH_MODE=demo` үед.
- Нууц үгтэй бүртгэлд demo-login ажиллахгүй (имэйлээр тойрч орохгүй).
- Rate limit (predict, chat, login, register).
- Supabase schema дээр RLS.
- Демо DB болон `.env` Git-д орохгүй.

### Анхаарах

- `AUTH_MODE=password` үед демо нэвтрэлт унтарч, зөвхөн имэйл/нууц үгээр
  нэвтэрнэ. `AUTH_MODE=demo` үед seeded демо бүртгэлээр шууд орно.
- Бодит сургуулийн орчинд Supabase Auth, SSO эсвэл багшийн бүртгэлийн
  системтэй холбох шаардлагатай.
- `DEMO_SECRET`-ийг production-д заавал урт, санамсаргүй утгаар солино.
- Журмын бүртгэл (audit log) production-д нэмэх ёстой.

### Ёс зүй

- Сурагчийг шошголохгүй, оношлохгүй.
- Демограф шинжээр ялгаварлан гадуурхахгүй.
- Багш эцсийн шийдвэрийг гаргана.
- Сурагчийн нэрийг OULAD ID-аас privacy-safe `Сурагч <код>` болгосон.
- Демо интервенц, тэмдэглэл нь зохиомол боловч тодорхой тэмдэглэгдсэн.
- GenAI ашигласан эсэх, offline эсэхийг ил тод харуулна.

Дэлгэрэнгүй: [`docs/ETHICS_AND_PRIVACY.md`](docs/ETHICS_AND_PRIVACY.md)

---

## 16. Deployment

### Render / Railway / Fly.io

1. GitHub руу push хийнэ.
2. Web Service үүсгэнэ.
3. Build command:

```bash
pip install -r requirements-dev.txt
```

4. Start command:

```bash
python -m uvicorn app:app --host 0.0.0.0 --port $PORT
```

5. Environment variables:

```dotenv
APP_ENV=production
DEMO_SECRET=<урт санамсаргүй утга>
AUTH_MODE=password
DEMO_TEACHER_EMAIL=teacher@earlysense.mn
GENAI_PROVIDER=gemini
GEMINI_API_KEY=<key>
```

6. `models/` хавтас репозитор дотор байгаа тул загвар deploy дээр бэлэн.
7. `data/earlysense_demo.db` эхний request дээр автоматаар үүснэ.

### Анхаарал

- Free tier дээр файлын систем түр зуурын байж болно. SQLite-г production-д
  ашиглахгүй; Supabase руу шилжинэ.
- Production-д `AUTH_MODE=password` болгож демо нэвтрэлтийг унтраана.
- HTTPS-ийг платформ автоматаар өгнө.

### Локал production туршилт

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

---

## 17. Алдаа засах

| Шинж тэмдэг | Шалтгаан | Шийдэл |
|---|---|---|
| `ModuleNotFoundError` | venv идэвхгүй | `.\.venv\Scripts\Activate.ps1` |
| `Activate.ps1 cannot be loaded` | Execution policy | `Set-ExecutionPolicy -Scope Process Bypass` |
| `Port 8000 already in use` | Өөр процесс | `--port 8001` эсвэл хуучин процессыг хаах |
| `ml_ready: false` | Загвар байхгүй | `python -m ml.train_model` |
| `/api/predict` 503 | Загвар ачаалагдаагүй | Дээрхтэй адил |
| GenAI «offline» | Түлхүүр байхгүй | `.env`-д `GEMINI_API_KEY`, restart |
| DB хоосон | Seed болоогүй | `python -c "from backend.services import db; db.init_db(force_seed=True)"` |
| `datasets.zip` задалдаггүй | Зам буруу | `Expand-Archive datasets.zip -DestinationPath data\raw -Force` |
| График хоосон | JS/CSP алдаа | Browser console, `/api/health` шалгах |
| Font зөрүүтэй | Google Fonts блоклогдсон | Системийн фонт руу автоматаар унана |

### Лог

```bash
python -m uvicorn app:app --reload --port 8000 --log-level info
```

---

## 18. Мэдэгдэж буй хязгаарлалт

1. **OULAD нь Монголын сургуулийн өгөгдөл биш.** Загварыг Монголын сурагчдад
   шууд хэрэглэхээс өмнө локал өгөгдлөөр дахин сургах/calibrate хийх шаардлагатай.
2. **Ирцийн proxy.** OULAD-д жинхэнэ ирцаг байхгүй; идэвхтэй өдрийг ашигласан.
3. **2020 оноос өмнөх өгөгдөл.** Одоогийн суралцах зан үйлд шууд шилжихгүй.
4. **28 хоногт гарсан сурагчдыг хассан.** Бодит орчны бүх тохиолдлыг төлөөлөхгүй.
5. **GenAI live үнэлгээ хийгдээгүй.** 20/20 нь offline fallback-ийн үр дүн.
6. **Supabase runtime adapter байхгүй.** Schema + RLS бэлэн, гэхдээ код SQLite дээр.
7. **Демо operational өгөгдөл.** Интервенц, тэмдэглэл нь зохиомол; сурагч/таамаг/SHAP
   нь бодит.
8. **Admin демо бүртгэл байхгүй.** Admin scope код дэмждэг ч seed хийгээгүй.
9. **Rate limit нь in-memory.** Олон процесс/instance дээр Redis хэрэгтэй.
10. **Screenshot дээрх огноо** нь тухайн авах үеийн системийн огноо.

---

## 19. Нэмэлт баримт бичиг

| Файл | Агуулга |
|---|---|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Архитектур, API, өгөгдлийн урсгал |
| [`docs/DATASET.md`](docs/DATASET.md) | OULAD dataset card, license, feature |
| [`docs/ETHICS_AND_PRIVACY.md`](docs/ETHICS_AND_PRIVACY.md) | Ёс зүй, нууцлал, fairness |
| [`docs/CAPSTONE_COMPLIANCE.md`](docs/CAPSTONE_COMPLIANCE.md) | Level C шаардлага ↔ хэрэгжилт |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | 12/8, 12/17, 12/26-ны төлөвлөгөө |
| [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | 5 минутын танилцуулгын script |
| [`reports/ml_evaluation/evaluation.md`](reports/ml_evaluation/evaluation.md) | ML тайлан |
| [`reports/genai_evaluation/report.md`](reports/genai_evaluation/report.md) | GenAI үнэлгээ |

---

## 20. Лиценз ба эх сурвалж

### Код

Энэ төслийн кодыг Capstone зорилгоор боловсруулсан. Сургуулийн зөвшөөрлөөр
ашиглана.

### Өгөгдөл

> Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics
> Dataset. *Scientific Data*, 4, 170171.
> <https://doi.org/10.1038/sdata.2017.171>
>
> Лиценз: **CC BY 4.0**

OULAD-ийг ашиглахдаа дээрх эшлэлийг заавал дурдана.

### Зураг, icon

- Chart.js — MIT
- Lucide — ISC
- Google Fonts (Manrope, Inter) — OFL

### Талархал

- AI Changemakers Capstone зохион байгуулагчид
- OULAD судлаачид
- Нээлттэй эх сурвалжийн нийгэмлэг

---

## Хавсралт: 5 минутын демо

1. **0:00–0:30** — Асуудал: сурагч хожуу анзаарагдана.
2. **0:30–1:00** — Нэвтрэх (`?demo=1`).
3. **1:00–2:00** — Dashboard: 72 сурагч, өндөр эрсдэлтэй 24.
4. **2:00–3:00** — Сурагчийн профайл: 73%, SHAP тайлбар.
5. **3:00–3:45** — AI Insights: XGBoost 0.762 ROC-AUC (baseline 0.759, шинэ жилд 0.732), confusion matrix.
6. **3:45–4:30** — GenAI туслах: мессеж, имэйл; offline banner-ийг тодорхой хэлэх.
7. **4:30–5:00** — Интервенц үүсгэх, тохиргоо, дүгнэлт.

Дэлгэрэнгүй: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)
