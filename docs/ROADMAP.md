# EarlySense — 2026 оны 12 сарын замын зураг

> Огноо: 2026-12-04 · Эзэмшигч: Capstone баг
> Зорилго: 12/26-нд бүрэн ажилладаг, баримт бичигтэй, танилцуулахад бэлэн
> Level C бүтээгдэхүүн гаргах.

---

## Тойм

| Огноо | Milestone | Гол үр дүн |
|---|---|---|
| **12/08** | Demo freeze | Бүх хуудас ажилладаг, тест ногоон, screenshot бэлэн |
| **12/17** | Production readiness | Supabase adapter, live GenAI, deploy, fairness |
| **12/26** | Final delivery | Эцсийн тайлан, танилцуулга, handover |

---

## 12/08 — Demo freeze (4 хоног)

### Зорилго

Шүүгчид харуулахад бэлэн, тогтвортой локал демо.

### Даалгавар

| # | Даалгавар | Эзэмшигч | Төлөв |
|---|---|---|---|
| 1 | 7 хуудас + login бүрэн ажиллах | Frontend | ✅ |
| 2 | 33 автомат тест ногоон | Backend | ✅ |
| 3 | 10 screenshot (`docs/screenshots/`) | UI/UX | ✅ |
| 4 | README + 5 баримт бичиг | Docs | ✅ |
| 5 | Console алдаа 0 | Frontend | ⏳ |
| 6 | Mobile 375px шалгах | UI/UX | ⏳ |
| 7 | GenAI key нэмж live 20 тест | AI | ⏳ |
| 8 | `python -m genai.evaluation` дахин ажиллуулах | AI | ⏳ |
| 9 | Demo script 2 удаа давтах | Бүгд | ⏳ |

### Хүлээгдэх үр дүн

- `pytest`: 33 passed.
- `check_links.py`: OK.
- Бүх screenshot шинэчлэгдсэн.
- GenAI тайланд live эсвэл offline гэдэг нь тодорхой.

### Эрсдэл

| Эрсдэл | Магадлал | Бууруулах |
|---|---|---|
| GenAI key олдохгүй | Дунд | Offline-оор үзүүлж, ил тод хэлэх |
| Сүүлийн минутын UI эвдрэл | Бага | Freeze 12/08-аас хойш зөвхөн bugfix |

---

## 12/17 — Production readiness (9 хоног)

### Зорилго

Бодит орчинд нэвтрүүлэхэд бэлэн байдал.

### Даалгавар

| # | Даалгавар | Эзэмшигч | Төлөв |
|---|---|---|---|
| 1 | Supabase adapter (`backend/services/supabase_db.py`) | Backend | ⏳ |
| 2 | `DATABASE_MODE=supabase` бодитоор ажиллуулах | Backend | ⏳ |
| 3 | Supabase Auth JWT интеграц | Backend | ⏳ |
| 4 | Public deployment (Render/Railway) | DevOps | ⏳ |
| 5 | HTTPS + env secret | DevOps | ⏳ |
| 6 | Fairness: бүлэг тус бүрийн recall/precision | ML | ⏳ |
| 7 | Accessibility: axe audit + засвар | UI/UX | ⏳ |
| 8 | Load test (50 concurrent) | Backend | ⏳ |
| 9 | Audit log (intervention, profile) | Backend | ⏳ |
| 10 | Backup/restore процедур | DevOps | ⏳ |

### Хүлээгдэх үр дүн

- Public URL ажилладаг.
- Supabase дээр RLS-тэй өгөгдөл.
- Fairness тайлан.
- Accessibility оноо ≥ 90.

### Эрсдэл

| Эрсдэл | Магадлал | Бууруулах |
|---|---|---|
| Supabase adapter хугацаа хэтрэх | Дунд | SQLite-г fallback болгох |
| Deployment эвдрэл | Дунд | Локал demo нөөц |
| Fairness асуудал илрэх | Бага | Threshold/feature дахин үнэлэх |

---

## 12/26 — Final delivery (9 хоног)

### Зорилго

Эцсийн бүтээгдэхүүн, тайлан, танилцуулга.

### Даалгавар

| # | Даалгавар | Эзэмшигч | Төлөв |
|---|---|---|---|
| 1 | Эцсийн README/баримт бичиг | Docs | ⏳ |
| 2 | Capstone compliance matrix шинэчлэх | Docs | ⏳ |
| 3 | 10–12 слайд танилцуулга | UI/UX | ⏳ |
| 4 | 5 мин demo 3 удаа давтах | Бүгд | ⏳ |
| 5 | Q&A бэлтгэх (20 асуулт) | Бүгд | ⏳ |
| 6 | Handover гарын авлага | Docs | ⏳ |
| 7 | Monitoring/alert төлөвлөгөө | DevOps | ⏳ |
| 8 | Сурагчийн дэмжлэгийн пилот төлөвлөгөө | Product | ⏳ |
| 9 | Эцсийн тест + screenshot | QA | ⏳ |
| 10 | Repository cleanup + tag `v1.0` | Backend | ⏳ |

### Хүлээгдэх үр дүн

- `v1.0` tag.
- Public URL + demo account.
- Бүрэн баримт бичиг.
- Танилцуулга + Q&A.
- Handover.

---

## Ажилгүйцэтгэлийн үзүүлэлт

| Үзүүлэлт | Зорилт | Одоо |
|---|---|---|
| Автомат тест | 33+ | 33 ✅ |
| Frontend хуудас | 8 | 8 ✅ |
| API endpoint | 20 | 20 ✅ |
| ML ROC-AUC | > 0.70 | 0.7532 ✅ (шинэ жилд 0.7208) |
| ML Recall | > 0.75 | 0.7980 ✅ |
| GenAI live eval | 20/20 | offline 20/20 ⚠️ |
| Public URL | 1 | 0 ❌ |
| Accessibility | ≥ 90 | хэмжээгүй ⏳ |
| Response time (p95) | < 500ms | хэмжээгүй ⏳ |

---

## Тэргүүлэх чиглэл

1. **GenAI live үнэлгээ** — хамгийн том зөрүү.
2. **Public deployment** — демо хүртээмж.
3. **Supabase adapter** — production.
4. **Fairness** — ёс зүйн бүрэн байдал.
5. **Accessibility** — UX оноо.

---

## Хариуцлагын хуваарь

| Хүн | Хариуцлага |
|---|---|
| UI/UX дизайнер | Хуудас, responsive, accessibility, screenshot, slides |
| Backend | API, DB, tests, Supabase adapter |
| ML | Загвар, метрик, fairness, SHAP |
| AI | GenAI, evaluation, prompts |
| Docs | README, compliance, demo script |

> Багийн бүрэлдэхүүнээр нэрсийг солино.

---

## Тэмдэглэл

- 12/08-аас хойш **зөвхөн bugfix**; шинэ feature нэмэхгүй.
- 12/17-оос хойш **зөвхөн documentation/presentation**.
- 12/26-нд `v1.0` tag, public URL, handover.
