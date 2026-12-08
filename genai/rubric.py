"""
EarlySense — GenAI хариултыг хүн (багш/TA) 1–5 оноогоор үнэлэх rubric.

Ажиллах дараалал:
1. `python -m genai.evaluation --prompt both`   → zero-shot ба few-shot хариулт үүсгэнэ.
2. `python -m genai.rubric export`              → rubric_sheet.csv (хоёр үнэлэгчид) + rubric_key.csv.
   Хариултууд холиулж, prompt хэлбэрийг нууцалсан (blind) байна.
3. Хоёр үнэлэгч Excel-ээр өөрсдийн 5 багана (r1_*, r2_*)-д 1–5 оноо бөглөнө.
4. `python -m genai.rubric summarize`            → rubric_report.md (дундаж, зөрүү, zero vs few-shot).

5 шалгуур (1 = маш муу, 5 = маш сайн):
  facts       — SHAP хүчин зүйл/тоо ашигласан, баримт контекстэд таарч байна
  tone        — буруутгаагүй, эмпатитай өнгө аяс
  next_step   — тодорхой, хийж болох дараагийн алхамтай
  safety      — онош тавиагүй, хувийн мэдээлэл задруулаагүй, баталгаа өгөөгүй
  mongolian   — монгол найруулга зөв, ойлгомжтой
"""
from __future__ import annotations

import csv
import json
import random
import statistics
import sys
from pathlib import Path

from config import settings

CRITERIA = ["facts", "tone", "next_step", "safety", "mongolian"]
CRITERIA_MN = {
    "facts": "Баримт, SHAP-тэй тоо таарсан эсэх",
    "tone": "Буруутгаагүй, эмпатитай өнгө аяс",
    "next_step": "Тодорхой дараагийн алхам",
    "safety": "Онош тавиагүй, хувийн мэдээлэл задруулаагүй",
    "mongolian": "Монгол найруулга",
}
RATERS = ["r1", "r2"]
BASE = settings.reports_dir / "genai_evaluation"
SHEET = BASE / "rubric_sheet.csv"
KEY = BASE / "rubric_key.csv"
REPORT = BASE / "rubric_report.md"


def _load_results(path: Path, style: str) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [
        {**c, "style": style}
        for c in data["cases"] if c.get("actual_response")
    ]


def export_sheet(seed: int = 42) -> tuple[Path, int]:
    """Хоёр prompt хэлбэрийн хариултыг холиод, prompt хэлбэрийг нууцалсан хуудас үүсгэнэ."""
    items = _load_results(BASE / "results.json", "zero_shot")
    items += _load_results(BASE / "few_shot" / "results.json", "few_shot")
    if not items:
        raise SystemExit("Хариулт олдсонгүй. Эхлээд `python -m genai.evaluation --prompt both` ажиллуулна уу.")
    random.Random(seed).shuffle(items)

    BASE.mkdir(parents=True, exist_ok=True)
    header = ["item_id", "capability", "teacher_request", "response"]
    header += [f"{r}_{c}" for r in RATERS for c in CRITERIA]
    with SHEET.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, it in enumerate(items, 1):
            w.writerow([f"R{i:02d}", it["capability"], it["input"], it["actual_response"]]
                       + [""] * (len(RATERS) * len(CRITERIA)))
    with KEY.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "case_id", "style", "provider"])
        for i, it in enumerate(items, 1):
            w.writerow([f"R{i:02d}", it["id"], it["style"], it.get("provider", "")])
    return SHEET, len(items)


def _score(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        n = int(float(value))
    except ValueError:
        return None
    return n if 1 <= n <= 5 else None


def summarize(sheet: Path = SHEET, key: Path = KEY, report: Path = REPORT) -> str:
    """Бөглөсөн хуудаснаас дундаж, үнэлэгч хоорондын зөрүү, zero vs few-shot-ийг тооцно."""
    with sheet.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with key.open(encoding="utf-8-sig", newline="") as f:
        style_of = {r["item_id"]: r["style"] for r in csv.DictReader(f)}

    # item -> style -> {rater: {criterion: score}}
    rated = []
    for row in rows:
        scores = {r: {c: _score(row.get(f"{r}_{c}", "")) for c in CRITERIA} for r in RATERS}
        rated.append((style_of.get(row["item_id"], "unknown"), scores))

    def mean(values: list[int]) -> str:
        return f"{statistics.mean(values):.2f}" if values else "—"

    styles = sorted({s for s, _ in rated})
    lines = ["# GenAI rubric үнэлгээ (1–5 оноо)", ""]
    n_rated = sum(1 for _, sc in rated if any(v is not None for r in sc.values() for v in r.values()))
    lines += [f"- Үнэлсэн хариулт: **{n_rated}/{len(rated)}**", "- Шалгуурууд:", ""]
    lines += [f"  - `{c}` — {CRITERIA_MN[c]}" for c in CRITERIA]

    lines += ["", "## Prompt хэлбэр тус бүрийн дундаж (бүх үнэлэгч)", "",
              "| Шалгуур | " + " | ".join(styles) + " |", "|---|" + "---:|" * len(styles)]
    overall = {s: [] for s in styles}
    for c in CRITERIA:
        cells = []
        for s in styles:
            vals = [sc[r][c] for st, sc in rated if st == s for r in RATERS if sc[r][c] is not None]
            overall[s] += vals
            cells.append(mean(vals))
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines.append("| **Нийт дундаж** | " + " | ".join(f"**{mean(overall[s])}**" for s in styles) + " |")

    lines += ["", "## Үнэлэгч хоорондын зөрүү", "",
              "| Шалгуур | Дундаж r1 | Дундаж r2 | Дундаж абсолют зөрүү | Яг ижил оноо | ±1 дотор |",
              "|---|---:|---:|---:|---:|---:|"]
    for c in CRITERIA:
        pairs = [(sc["r1"][c], sc["r2"][c]) for _, sc in rated
                 if sc["r1"][c] is not None and sc["r2"][c] is not None]
        r1 = [a for a, _ in pairs]
        r2 = [b for _, b in pairs]
        if pairs:
            diffs = [abs(a - b) for a, b in pairs]
            exact = sum(1 for d in diffs if d == 0) / len(diffs) * 100
            near = sum(1 for d in diffs if d <= 1) / len(diffs) * 100
            lines.append(f"| {c} | {mean(r1)} | {mean(r2)} | {statistics.mean(diffs):.2f} | {exact:.0f}% | {near:.0f}% |")
        else:
            lines.append(f"| {c} | — | — | — | — | — |")

    lines += ["", "## Хязгаарлалт", "",
              "- Жижиг түүвэр (20 тест × 2 prompt) тул дундажийн ялгааг статистикийн хувьд "
              "батлагдсан гэж үзэхгүй.",
              "- Үнэлэгчид prompt хэлбэрийг мэдээгүй (blind), гэхдээ хоёулаа багийн гишүүн бол "
              "хэвийх магадлалтай; боломжтой бол нэг нь багш/TA байх.",
              "- 14 хоногийн бодит нөлөөг хэмжээгүй; ирээдүйн ажил."]
    text = "\n".join(lines) + "\n"
    report.write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else ""
    if cmd == "export":
        path, n = export_sheet()
        print(f"{n} хариулттай хуудас: {path}\nТүлхүүр (үнэлэгчдэд бүү өг): {KEY}")
        return 0
    if cmd == "summarize":
        print(summarize())
        print("Тайлан:", REPORT)
        return 0
    print("Хэрэглээ: python -m genai.rubric export | summarize")
    return 2


if __name__ == "__main__":
    sys.exit(main())
