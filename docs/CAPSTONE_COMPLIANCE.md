# EarlySense — Capstone Level C нийцлийн матриц

> Энэхүү баримт бичиг нь AI Changemakers Capstone-ийн Level C шаардлагыг
> EarlySense-ийн хэрэгжилттэй харьцуулна. Төлөв:
> ✅ бүрэн · ⚠️ хэсэгчлэн · ❌ дутуу.

---

## 1. Ерөнхий шаардлага

| # | Шаардлага | Төлөв | Нотолгоо | Тайлбар |
|---|---|---|---|---|
| 1 | Бодит өгөгдөл (≥1,000 мөр) | ✅ | `data/raw/*.csv`, `docs/DATASET.md` | OULAD 32,593 enrollment; 27,538 modeling |
| 2 | Лиценз тодорхой | ✅ | `docs/DATASET.md`, README §20 | CC BY 4.0, DOI |
| 3 | 28 хоногийн таамаглалын цонх | ✅ | `ml/data_preprocessing.py` | 0–28 хоног |
| 4 | Leakage хяналт | ✅ | `ml/data_preprocessing.py`, metadata | 5,055 эрт гарсан хассан |
| 5 | Random Forest + XGBoost | ✅ | `ml/train_model.py`, `models/*.joblib` | Хоёулаа сургасан |
| 6 | Accuracy/Precision/Recall/F1/CM/ROC-AUC | ✅ | `reports/ml_evaluation/*` | Бүрэн |
| 7 | Загварыг joblib-аар хадгалах | ✅ | `models/earlysense_model.joblib` | — |
| 8 | Бодит загварыг API-аар ашиглах | ✅ | `POST /api/predict` | `predict_proba` |
| 9 | SHAP тайлбар | ✅ | `ml/explainability.py`, insights | Global + local |
| 10 | Хуурамч метрик/таамаггүй | ✅ | `models/model_metadata.json` | Бүх тоо бодит |

---

## 2. GenAI шаардлага

| # | Шаардлага | Төлөв | Нотолгоо | Тайлбар |
|---|---|---|---|---|
| 11 | Gemini эсвэл OpenAI | ✅ | `genai/assistant.py` | REST интеграц |
| 12 | Монгол хэлээр | ✅ | `genai/prompts.py`, UI | Кирилл |
| 13 | ≥20 үнэлгээний тохиолдол | ✅ | `genai/evaluation_cases.json` | 20 |
| 14 | Бодит үр дүн | ⚠️ | `reports/genai_evaluation/*` | 20/20 нь **offline fallback**; live key байхгүй |
| 15 | Ил тод байдал | ✅ | UI banner, badge, report | Offline гэж тодорхой |
| 16 | Аюулгүй байдал | ✅ | `genai/prompts.py` | Онош/шошго хориг |

> **Чухал:** Live GenAI үнэлгээ хийгдээгүй. `GEMINI_API_KEY` нэмсний дараа
> `python -m genai.evaluation` ажиллуулж, бодит үр дүнг тайланд нэмнэ.

---

## 3. Frontend шаардлага

| # | Шаардлага | Төлөв | Нотолгоо |
|---|---|---|---|
| 17 | HTML5/CSS3/vanilla JS | ✅ | `public/` |
| 18 | React/Next/TS/Streamlit/Gradio байхгүй | ✅ | `public/` шалгасан |
| 19 | Dashboard | ✅ | `pages/dashboard.html` |
| 20 | Student Monitoring | ✅ | `pages/students.html` |
| 21 | Student Profile | ✅ | `pages/student.html` |
| 22 | AI Insights | ✅ | `pages/insights.html` |
| 23 | GenAI Assistant | ✅ | `pages/assistant.html` |
| 24 | Intervention Tracking | ✅ | `pages/interventions.html` |
| 25 | Settings | ✅ | `pages/settings.html` |
| 26 | Responsive | ✅ | `pages.css` media queries |
| 27 | Accessibility | ⚠️ | ARIA, focus, reduced-motion; бүрэн audit дутуу |
| 28 | Loading/empty/error | ✅ | skeleton, emptyState, errorState |

---

## 4. Backend/DB шаардлага

| # | Шаардлага | Төлөв | Нотолгоо |
|---|---|---|---|
| 29 | FastAPI backend | ✅ | `app.py`, `backend/` |
| 30 | REST API | ✅ | 20 endpoint |
| 31 | SQLite demo | ✅ | `data/earlysense_demo.db` |
| 32 | Supabase schema | ✅ | `database/schema.sql` |
| 33 | UUID/FK/index/constraint | ✅ | `database/schema.sql` |
| 34 | RLS | ✅ | `database/schema.sql` |
| 35 | `.env` secret хамгаалалт | ✅ | `.gitignore`, `.env.example` |
| 36 | Supabase runtime | ❌ | Adapter бичигдээгүй (roadmap) |

---

## 5. Чанар/инженерчлэл

| # | Шаардлага | Төлөв | Нотолгоо |
|---|---|---|---|
| 37 | Автомат тест | ✅ | `tests/`, 33 passed |
| 38 | Security headers | ✅ | `app.py` middleware |
| 39 | Rate limit | ✅ | `backend/utils/security.py` |
| 40 | Input validation | ✅ | `backend/schemas.py` |
| 41 | Error handling | ✅ | handlers, UI states |
| 42 | README (дэлгэрэнгүй) | ✅ | `README.md` |
| 43 | Screenshots | ✅ | `docs/screenshots/` |
| 44 | Architecture doc | ✅ | `docs/ARCHITECTURE.md` |
| 45 | Dataset card | ✅ | `docs/DATASET.md` |
| 46 | Ethics doc | ✅ | `docs/ETHICS_AND_PRIVACY.md` |
| 47 | Roadmap | ✅ | `docs/ROADMAP.md` |

---

## 6. Демо/танилцуулга

| # | Шаардлага | Төлөв | Нотолгоо |
|---|---|---|---|
| 48 | Ажилладаг демо | ✅ | `python -m uvicorn app:app` |
| 49 | Демо нэвтрэлт | ✅ | `teacher@earlysense.mn`, `?demo=1` |
| 50 | 5 мин script | ✅ | `docs/DEMO_SCRIPT.md` |
| 51 | Public URL | ❌ | Одоогоор локал; deploy шаардлагатай |

---

## 7. Санал болгож буй оноо (өөрийн үнэлгээ)

> Энэ нь албан ёсны rubric биш; дотоод чанарын үнэлгээ.

| Хэсэг | Жин | Оноо | Тайлбар |
|---|---:|---:|---|
| Бодит өгөгдөл ба ML | 25 | 24 | Бүрэн; fairness бүлгийн тест дутуу |
| GenAI | 15 | 11 | Интеграц бэлэн; live үнэлгээ дутуу |
| Frontend/UX | 20 | 19 | 7 хуудас, responsive, төлөв |
| Backend/API | 15 | 14 | Бүрэн; Supabase adapter дутуу |
| Аюулгүй байдал/ёс зүй | 10 | 9 | Сайн; audit log дутуу |
| Баримт бичиг | 10 | 10 | Дэлгэрэнгүй |
| Демо/танилцуулга | 5 | 3 | Локал; public URL дутуу |
| **Нийт** | **100** | **90** | — |

### 90 → 100 болгох

1. GenAI API түлхүүр нэмж live 20 тест ажиллуулах (+3).
2. Public deployment URL байгуулах (+2).
3. Supabase adapter бичих (+2).
4. Бүлэг тус бүрийн fairness тест (+2).
5. Accessibility audit (axe) + засвар (+1).

---

## 8. Шүүгчид харуулах нотолгооны дараалал

1. `README.md` — ерөнхий зураг.
2. `docs/screenshots/` — 10 зураг.
3. `python -m pytest` — 33 passed.
4. `/api/docs` — API contract.
5. `reports/ml_evaluation/evaluation.md` — ML тоо.
6. `reports/genai_evaluation/report.md` — GenAI (offline гэдгийг тэмдэглэх).
7. `database/schema.sql` — RLS.
8. `docs/CAPSTONE_COMPLIANCE.md` — энэ файл.

---

## 9. Мэдэгдэж буй зөрүү

| Зөрүү | Нөлөө | Төлөв |
|---|---|---|
| Live GenAI үнэлгээ | GenAI хэсгийн оноо | Key нэмэх |
| Supabase runtime | Production DB | Adapter |
| Public URL | Демо хүртээмж | Deploy |
| Fairness бүлгийн тест | Ёс зүйн бүрэн байдал | Нэмэх |
| Audit log | Production compliance | Нэмэх |
| Accessibility бүрэн audit | UX оноо | axe ажиллуулах |
