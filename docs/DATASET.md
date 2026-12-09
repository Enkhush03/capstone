# OULAD Dataset Card — EarlySense

> Энэхүү dataset card нь EarlySense-д ашигласан өгөгдлийн гарал үүсэл, лиценз,
> бүтэц, чанар, хязгаарлалтыг нэг дор тайлбарлана.

---

## 1. Ерөнхий мэдээлэл

| Талбар | Утга |
|---|---|
| Нэр | Open University Learning Analytics Dataset (OULAD) |
| Зохиогчид | Jakub Kuzilek, Martin Hlosta, Zdenek Zdrahal |
| Нийтлэгдсэн | 2017, *Scientific Data* |
| DOI | <https://doi.org/10.1038/sdata.2017.171> |
| Лиценз | **CC BY 4.0** |
| Эх сурвалж | Open University (UK) |
| Хугацаа | 2013–2014 оны presentation |
| Хэл | Англи |
| Анхны мөр | 32,593 enrollment |
| Хичээл | 22 модуль |

### Эшлэл

```text
Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017).
Open University Learning Analytics Dataset.
Scientific Data, 4, 170171. https://doi.org/10.1038/sdata.2017.171
```

---

## 2. Файлууд

`datasets.zip` дотор 7 CSV байна. `data/raw/` руу задална.

| Файл | Мөр | Тайлбар |
|---|---:|---|
| `studentInfo.csv` | 32,593 | Сурагчийн демограф, эцсийн дүн |
| `studentRegistration.csv` | 32,593 | Бүртгэл, хасалтын огноо |
| `studentVle_daily_aggregated_28days.csv` | 301,723 | 28 хоногийн өдөр тутмын VLE идэвх |
| `studentAssessment.csv` | 173,912 | Сурагчийн үнэлгээний үр дүн |
| `assessments.csv` | 206 | Үнэлгээний тодорхойлолт |
| `courses.csv` | 22 | Модуль, presentation |
| `vle.csv` | 6,364 | VLE нөөцийн тодорхойлолт |

> `studentVle_daily_aggregated_28days.csv` нь эх OULAD-ийн `studentVle.csv`-ээс
> эхний 28 хоногоор нэгтгэж бэлтгэсэн файл. Энэ нь сургалтын цонхыг тодорхой
> болгож, leakage-аас сэргийлнэ.

---

## 3. Зорилтот хувьсагч

```text
final_result ∈ {Fail, Withdrawn} → 1  (эрсдэлтэй)
final_result ∈ {Pass, Distinction} → 0 (эрсдэлгүй)
```

### Анхны тархалт

| Дүн | Тоо | Хувь |
|---|---:|---:|
| Pass | 12,361 | 37.9% |
| Withdrawn | 10,156 | 31.2% |
| Fail | 7,052 | 21.6% |
| Distinction | 3,024 | 9.3% |

### Сургалтын дараах тархалт (27,538 мөр)

| Анги | Тоо | Хувь |
|---|---:|---:|
| Эерэг (Fail/Withdrawn) | 12,153 | 44.13% |
| Сөрөг (Pass/Distinction) | 15,385 | 55.87% |

---

## 4. 28 хоногийн цонх ба leakage хяналт

### Цонх

- Хичээл эхэлснээс хойш **0–28 хоног**.
- Зөвхөн энэ хугацааны VLE идэвх, үнэлгээ.
- 28 хоногийн дараах үйлдэл, эцсийн дүн, `date_unregistration`-ийн ирээдүйн
  утга feature болохгүй.

### Хасалт

- `date_unregistration <= 28` → **5,055 мөр** хасагдана.
- Шалтгаан: эдгээр сурагч аль хэдийн гарсан; таамаглах нь leakage болно.
- Үлдсэн: **27,538 мөр**.

### Хуваалт

| Хэсэг | Мөр | Хувь |
|---|---:|---:|
| Train | 22,029 | 80% |
| Test | 5,509 | 20% |
| Stratified | тийм | — |
| Сурагчаар бүлэглэсэн (`id_student`) | тийм, дундах сурагч 0 | — |
| Random state | 42 | — |

---

## 5. Feature (29)

### Идэвх (19)

```text
total_clicks
active_days
inactive_days
mean_daily_clicks
max_daily_clicks
click_std
week_1_clicks
week_2_clicks
week_3_clicks
week_4_clicks
click_trend_w1_w2
click_trend_w3_w4
week34_vs_week12
activity_decline_ratio
active_days_last14
inactive_last14
last_activity_day
days_since_last_activity
attendance_rate (active_days / 28 proxy)
```

### Үнэлгээ (7)

```text
n_due_28
n_submitted_28
missed_28
submit_rate_28
avg_score_28
min_score_28
weighted_score_28
late_days_mean
has_score
```

> Дээрх жагсаалт нь бүлэглэл; бүрэн 29 нэр `models/model_metadata.json` дотор.

### Суралцал (2)

```text
studied_credits
num_of_prev_attempts
```

### Оруулаагүй (fairness)

- `gender`
- `region`
- `imd_band`
- `age_band`
- `disability`
- `final_result` (target)
- `date_unregistration` (leakage)

---

## 6. Чанар ба цэвэрлэгээ

| Асуудал | Тоо | Шийдэл |
|---|---:|---|
| `imd_band` хоосон | 1,111 | Feature-д ашиглаагүй |
| `date_unregistration` хоосон | 22,521 | Тасалдсан = бүртгэлээс гараагүй |
| `inactive_days` хоосон | 1,246 | 0 эсвэл median |
| `total_weight` хоосон | 7,521 | Үнэлгээ байхгүй тохиолдол |
| Давхардсан мөр | 0 | — |
| Сөрөг утга | шалгасан | 0 болгож хязгаарлана |

### Огнооны боловсруулалт

- `date_registration` → хичээл эхлэхээс хойш хоног.
- `date_submitted` → эхний 28 хоногийн дотор эсэх.
- `date_unregistration` → 28 хоногийн дотор гарсан эсэх.

---

## 7. Хязгаарлалт

1. **Газар зүй.** OULAD нь UK-ийн нээлттэй их сургууль; Монголын сурагчдыг
   төлөөлөхгүй.
2. **Ирц.** Жинхэнэ ирцийн мэдээлэл байхгүй; `active_days / 28` proxy.
3. **Хугацаа.** 2013–2014; одоогийн зан үйл өөр байж болно.
4. **Сонголтын bias.** 28 хоногт гарсан сурагчдыг хассан.
5. **Хэмжээ.** 27,538 мөр нь том биш; гүнзгий загварт хангалтгүй.
6. **Шошго.** `Fail` ба `Withdrawn`-ийг нэгтгэсэн; ялгаа нь чухал байж болно.
7. **Контекст.** Гэр бүл, эрүүл мэнд, санхүүгийн мэдээлэл байхгүй.

---

## 8. Ёс зүйн тэмдэглэл

- OULAD нь хувь хүнийг таних мэдээлэл агуулаагүй (ID pseudonym).
- Гэхдээ сурагчийн зан үйлийн өгөгдөл мэдээлэлтэй.
- EarlySense нь демограф шинж ашиглахгүй.
- Сурагчийг шошголохгүй; багшид дэмжлэг үзүүлэхэд туслах зорилготой.
- CC BY 4.0 — эшлэл заавал.

---

## 9. Дахин үүсгэх

```bash
# 1. CSV задалнах
Expand-Archive datasets.zip -DestinationPath data\raw -Force   # Windows
unzip -o datasets.zip -d data/raw                              # macOS/Linux

# 2. Боловсруулах + сургах
python -m ml.train_model

# 3. Шалгах
python -m pytest tests/test_ml.py
```

Гаралт:

```text
data/processed/modeling_frame.csv
data/processed/demo_students.json
models/*.joblib
models/model_metadata.json
reports/ml_evaluation/*
```

---

## 10. Лицензийн шаардлага

- CC BY 4.0 — ашиглах, хуваалцах, өөрчлөх боломжтой.
- **Attribution заавал:** зохиогч, гарчиг, DOI, лиценз.
- Өөрчлөлт хийсэн бол тэмдэглэнэ (жишээ: 28 хоногийн нэгтгэл).
- Комерц зориулалтаар ашиглаж болно, гэхдээ эшлэл хэвээр.
