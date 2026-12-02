from pathlib import Path

import pandas as pd


data_path = Path(__file__).resolve().parent / "dataset.csv"
output_path = Path(__file__).resolve().parent / "student_data_cleaned.csv"

# ---------------------------------------------------------
# АЛХАМ 1: ӨГӨГДЛИЙГ УНШИХ
# ---------------------------------------------------------
df = pd.read_csv(data_path)
print(f"\nАнхны өгөгдлийн хэмжээ: {df.shape[0]} мөр, {df.shape[1]} багана")

# ---------------------------------------------------------
# АЛХАМ 2: ЧАНАРЫН ШАЛГУУР 1 - ДАВХАРДЛЫГ ШАЛГАХ БА ЦЭВЭРЛЭХ
# ---------------------------------------------------------
duplicate_count = df.duplicated().sum()
print(f"\n1. Давхардсан мөрийн тоо: {duplicate_count}")

if duplicate_count > 0:
    df = df.drop_duplicates()
    print(f"-> Давхардлыг устгалаа. Үлдсэн мөрийн тоо: {len(df)}")
else:
    print("-> Өгөгдөлд ямар ч давхардсан бичлэг байхгүй (Цэвэр).")

# ---------------------------------------------------------
# АЛХАМ 3: ЧАНАРЫН ШАЛГУУР 2 - ДУТУУ УТГА (MISSING VALUES) ШАЛГАХ
# ---------------------------------------------------------
missing_vals = df.isnull().sum().sum()
print(f"\n2. Нийт дутуу утгын (Null/NaN) тоо: {missing_vals}")

if missing_vals > 0:
    print("Дутуу утгатай баганууд:")
    print(df.isnull().sum()[df.isnull().sum() > 0])
    df = df.dropna()
else:
    print("-> Өгөгдөлд ямар ч дутуу утга байхгүй (Бүрэн бүтэн).")

# ---------------------------------------------------------
# АЛХАМ 4: ТААМАГЛАХ БАГАНА (TARGET) БОЛОВСРУУЛАЛТ
# ---------------------------------------------------------
print("\n3. Зорилтот хувьсагчийн (Target) тархалт:")
print(df["Target"].value_counts())

# Dropout = 1 (Сургууль завсардсан / Эрсдэлтэй)
# Graduate / Enrolled = 0 (Сургуулиа төгссөн эсвэл суралцаж буй / Хэвийн)
df["is_dropout"] = df["Target"].apply(
    lambda value: 1 if str(value).strip().lower() == "dropout" else 0
)

target_dist = df["is_dropout"].value_counts(normalize=True) * 100
print("\nХоёртын ангиллын хувь:")
print(f"Хэвийн (0): {target_dist[0]:.2f}%")
print(f"Эрсдэлтэй (1): {target_dist[1]:.2f}%")

# Анхны Target текст баганыг хасах
X = df.drop(columns=["Target", "is_dropout"])
y = df["is_dropout"]

# ---------------------------------------------------------
# АЛХАМ 5: ТЭНЦВЭРГҮЙ БАЙДЛЫГ ЗАСАХ БЭЛТГЭЛ (CLASS IMBALANCE)
# ---------------------------------------------------------
neg_count = (y == 0).sum()
pos_count = (y == 1).sum()
scale_pos_weight = neg_count / pos_count
print(f"\n4. XGBoost scale_pos_weight жин: {scale_pos_weight:.2f}")

# ---------------------------------------------------------
# АЛХАМ 6: ЦЭВЭРЛЭСЭН ӨГӨГДЛИЙГ ХАДГАЛАХ
# ---------------------------------------------------------
cleaned_df = pd.concat([X, y], axis=1)
cleaned_df.to_csv(output_path, index=False)
print(f"\n✅ '{output_path.name}' файл амжилттай хадгалагдлаа.")
