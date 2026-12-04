# Exploratory scripts

Эдгээр нь Stage 0 аудит болон өгөгдлийн боломжийн **судалгааны** скриптүүд.
Production код биш; `python -m ml.train_model` нь бодит pipeline.

| Файл | Зорилго |
|---|---|
| `_inspect.py` | CSV файлуудын мөр/баганыг хурдан шалгах |
| `_feasibility.py` | 28 хоногийн өгөгдлөөр эхний feasibility загвар |
| `_check2.py` | `_feasibility_features.csv` дээр нэмэлт шалгалт |

> Эдгээрийг төслийн үндсэн хавтсаас ажиллуулна:
> `python scripts/exploratory/_feasibility.py`
>
> `data/_feasibility_features.csv` нь эдгээрийн завсрын гаралт; `.gitignore`-д
> хамаарна. Шаардлагатай бол `_feasibility.py` дахин үүсгэнэ.
