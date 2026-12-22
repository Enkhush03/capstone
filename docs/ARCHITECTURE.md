# EarlySense — Архитектур ба техникийн тайлбар

> Энэ баримт бичиг нь системийн бүтэц, өгөгдлийн урсгал, API, аюулгүй байдлын
> шийдвэрийг тайлбарлана. Кодыг уншиж эхлэх хүнд зориулсан.

---

## 1. Ерөнхий зураг

```mermaid
flowchart TB
    subgraph Browser
        HTML[HTML5 pages]
        CSS[CSS design system]
        JS[Vanilla JS modules]
        CH[Chart.js]
        LU[Lucide icons]
    end

    subgraph Server[FastAPI server]
        APP[app.py]
        MW[Security headers]
        RT[Routes /api/*]
        SC[Pydantic schemas]
        DEP[Bearer auth dependency]
        DB[DB service - SQLite]
        ML[ML prediction service]
        GA[GenAI service]
        FB[Offline fallback]
    end

    subgraph Storage
        SQL[(SQLite demo)]
        JOB[(joblib model)]
        META[(model_metadata.json)]
        SUPA[(Supabase schema)]
    end

    HTML --> JS
    CSS --> HTML
    JS -->|fetch JSON| APP
    JS --> CH
    JS --> LU
    APP --> MW --> RT
    RT --> SC
    RT --> DEP
    RT --> DB --> SQL
    RT --> ML --> JOB
    ML --> META
    RT --> GA
    GA -.no key.-> FB
    DB -.future adapter.-> SUPA
```

---

## 2. Давхаргын үүрэг

### Frontend (`public/`)

- **Frameworkгүй.** React/Next/TypeScript/Streamlit/Gradio ашиглахгүй.
- `scripts/api.js` — fetch wrapper, token, формат, toast, Chart туслах.
- `scripts/app.js` — sidebar, topbar, mobile nav, session guard.
- Хуудас бүр өөрийн JS-тэй (`dashboard.js`, `students.js`, ...).
- `styles/tokens.css` — өнгө, зай, radius, shadow.
- `styles/base.css` — reset, typography, focus, reduced motion.
- `styles/layout.css` — app shell, sidebar, topbar, grid.
- `styles/components.css` — card, button, badge, table, skeleton, modal.
- `styles/pages.css` — хуудас тус бүрийн responsive.

### Backend (`backend/`, `app.py`)

- `app.py` — FastAPI app, lifespan (DB + ML), security middleware,
  validation handler, static mount.
- `backend/deps.py` — Bearer token → `current_user`.
- `backend/schemas.py` — Pydantic оролтын загвар.
- `backend/routes/` — endpoint бүлэг.
- `backend/services/db.py` — SQLite schema, seed, query.
- `backend/utils/security.py` — HMAC token, rate limit.

### ML (`ml/`)

- `data_preprocessing.py` — OULAD CSV → 28 хоногийн modeling frame.
- `feature_engineering.py` — 29 feature, `FEATURE_COLUMNS`.
- `train_model.py` — RF + XGBoost, CV, threshold, SHAP, reports.
- `predict.py` — thread-safe lazy load, `predict_proba`, SHAP.
- `explainability.py` — top contributions, монгол тайлбар.

### GenAI (`genai/`)

- `assistant.py` — Gemini/OpenAI REST + offline fallback + disclosure.
- `prompts.py` — системийн prompt, task төрөл.
- `evaluation.py` — 30 тохиолдлын автомат үнэлгээ (20 бүтэцтэй даалгавар + 10 чөлөөт асуулт, засвар, ангийн тойм).

### Database (`database/schema.sql`)

- Supabase/PostgreSQL schema.
- UUID, FK, CHECK, index, trigger, RLS.

---

## 3. Хүсэлтийн урсгал (жишээ: сурагчийн профайл)

```text
1. Browser: /pages/student.html?id=oulad-fff-2013b-160193
2. app.js: token шалгана, байхгүй бол login руу.
3. student.js: GET /api/students/<id> + Authorization
4. FastAPI: security headers middleware
5. deps.current_user: Bearer token → verify_token → db.get_profile
6. routes.students.get_student:
   - db.get_student(id, user_id) → SQL (admin эсэхийг шалгана)
   - _decorate: assessment_summary, trend, prediction
7. JSON response
8. student.js: render KPI, Chart.js, SHAP bars, notes
9. lucide.createIcons()
```

### Алдааны урсгал

```text
Pydantic validation → 422 "Оролтын өгөгдөл буруу байна..."
Token дутуу/буруу → 401
Сурагч олдохгүй → 404
ML ачаалагдаагүй → 503
GenAI provider алдаа → 502 (дэлгэрэнгүй browser руу гарахгүй)
Rate limit → 429
```

---

## 4. API загвар

- Бүх endpoint `/api` prefix-тэй.
- JSON request/response.
- Auth: `Authorization: Bearer <HMAC token>`.
- Token payload: `sub`, `role`, `email`, `exp`, `iat`.
- 12 цагийн expiry.
- Stateless — серверт session хадгалахгүй.

### Кодын бүтэц

```text
app.py
 └── include_router(auth|dashboard|students|insights|assistant|interventions|settings)
      └── Depends(current_user)
           └── db.* | prediction_service.* | assistant_service.*
```

---

## 5. Өгөгдлийн сангийн загвар (SQLite демо)

```text
profiles (id, full_name, email, role, language, notify_risk, created_at, updated_at)
  └── courses (id, teacher_id, course_code, course_name, ...)
        └── students (id, course_id, student_code, full_name, is_active, ...)
              ├── weekly_activity (student_id, week_number, activity_count, ...)
              ├── risk_predictions (student_id, risk_score, risk_category,
              │                     contributing_features, feature_snapshot, ...)
              ├── interventions (student_id, teacher_id, type, status, ...)
              └── teacher_notes (student_id, teacher_id, note, created_at)
```

### Seed

- `data/processed/demo_students.json` — 72 бодит OULAD сурагч.
- 24 бага, 24 дунд, 24 өндөр эрсдэл.
- Бодит загварын score, бодит SHAP.
- 20 хичээл.
- Демо интервенц, тэмдэглэл (зохиомол, тодорхой тэмдэглэгдсэн).

### Admin scope

`_user_is_admin(user_id)` нь `profiles.role`-ийг шалгана.

- Admin: бүх курс/сурагч.
- Teacher: зөвхөн өөрийн курс.

---

## 6. ML pipeline

```text
data/raw/*.csv
  │
  ├─ studentInfo ──────────────┐
  ├─ studentRegistration ──────┤
  ├─ studentVle_daily_28d ─────┤ 28 хоногийн цонх
  ├─ studentAssessment ────────┤
  ├─ assessments ──────────────┤
  └─ courses ──────────────────┘
                │
                ▼
      modeling_frame.csv (27,538 × 37)
                │
                ├─ 29 feature
                ├─ target: Fail/Withdrawn
                ├─ exclude date_unregistration <= 28
                │
                ▼
      train/test split (80/20, stratified, сурагчаар бүлэглэсэн)
                │
        ┌───────┴────────┐
        ▼                ▼
   RandomForest      XGBoost
        │                │
        └───────┬────────┘
                ▼
        CV ROC-AUC харьцуулалт
                ▼
        XGBoost сонголт
                ▼
        OOF F1 → threshold 0.34
                ▼
        holdout evaluation
                ▼
        SHAP (global + local)
                ▼
   models/*.joblib + model_metadata.json + reports/*
```

### Thread safety

`PredictionService` нь `threading.Lock` ашиглаж, загварыг нэг л удаа ачаална.
FastAPI-ийн олон request зэрэг ирэхэд аюулгүй.

---

## 7. GenAI интеграц

```text
POST /api/assistant/chat
  → ChatRequest (student_id, message, history[max 20])
  → rate limit (20 / 10 min)
  → db.get_student
  → assistant_service.chat(message, history, student_context)
       ├─ key байвал: provider REST (Gemini/OpenAI)
       └─ key байхгүй: offline fallback
  → { reply, mode, provider, disclosure, model }
```

### Disclosure

- `mode: "live"` + provider нэр → GenAI.
- `mode: "offline"` + `provider: "offline-template"` → дүрэмд суурилсан.
- UI banner болон message badge хоёулаа харуулна.

### Аюулгүй байдлын prompt

- Онош тавихгүй.
- Шошголохгүй.
- Контекстээс гадуур тоо зохиохгүй.
- Багшид шалгуулах сануулга.
- Монгол хэлээр, эмпатитай.

---

## 8. Аюулгүй байдлын шийдвэрүүд

| Шийдвэр | Шалтгаан |
|---|---|
| HMAC token (демо) | API keyгүй, хялбар демо; гарын үсэг шалгана |
| 12 цаг expiry | Урт хугацааны misuse-аас хамгаална |
| Pydantic | Оролтын хэмжээ/төрөл шалгана |
| SQL parameter binding | Injection-оос хамгаална |
| CSP `'self'` | XSS-ийн нөлөөг багасгана |
| `X-Frame-Options: DENY` | Clickjacking |
| Rate limit | API зардал, abuse |
| `.env` gitignore | Secret leak |
| RLS schema | Production-д мөр тус бүрийн эрх |
| GenAI server-side | Түлхүүр browser руу гарахгүй |

### CSP

```text
default-src 'self';
script-src 'self';
style-src 'self' 'unsafe-inline' https://fonts.googleapis.com;
font-src 'self' https://fonts.gstatic.com data:;
img-src 'self' data:;
connect-src 'self';
frame-ancestors 'none';
base-uri 'self';
form-action 'self'
```

> `'unsafe-inline'` нь зөвхөн style-д; script-д биш.

---

## 9. Гүйцэтгэл

- Загвар нэг удаа ачаалагдана (lazy + lock).
- SQLite query-д index:
  - `idx_students_course`
  - `idx_activity_student`
  - `idx_risk_student_date`
  - `idx_interventions_teacher`
  - `idx_notes_student`
- Жагсаалтын query нь N+1-ээс сэргийлж, нэг join-оор trend тооцно.
- Frontend skeleton → render (layout shift бага).
- Chart destroy → re-create (memory leak-аас сэргийлнэ).

---

## 10. Өргөтгөлийн цэгүүд

| Хэрэгцээ | Одоо | Дараа |
|---|---|---|
| DB | SQLite | Supabase adapter |
| Auth | HMAC demo | Supabase Auth JWT |
| Rate limit | in-memory | Redis |
| GenAI | REST + fallback | streaming, function calling |
| Explainability | TreeSHAP | counterfactual, fairness metrics |
| Monitoring | logs | Sentry, Prometheus |
| i18n | монгол | англи, казах |

---

## 11. Файлын хариуцлага

| Файл | Хариуцлага |
|---|---|
| `config.py` | Бүх тохиргоо, зам, env |
| `app.py` | App assembly, middleware, static |
| `backend/routes/*` | HTTP contract |
| `backend/services/db.py` | SQL, seed, scope |
| `ml/predict.py` | Model inference |
| `genai/assistant.py` | Provider + fallback |
| `public/scripts/api.js` | Client contract |
| `tests/*` | Regression guard |

---

## 12. Шийдвэрийн бүртгэл (decision log)

1. **FastAPI + static** — React-оос хөнгөн, шүүгчид шууд ажиллуулна.
2. **SQLite demo** — API key/DB serverгүй.
3. **XGBoost** — CV ROC-AUC, F1, recall-оор RF-ээс илүү.
4. **Threshold 0.34** — OOF F1 максимум; recall-д ач холбогдол өгсөн.
5. **Демограф хасах** — fairness.
6. **Offline fallback** — түлхүүргүй орчинд ч демо ажиллана; хуурамч GenAI
   гэж хэлэхгүй.
7. **Supabase schema** — production бэлэн, runtime adapter дараа.
8. **72 demo student** — 24×3 тэнцвэртэй, бодит OULAD мөр.
