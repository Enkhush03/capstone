"""
EarlySense — GenAI үнэлгээний скрипт.

30 тестийн тохиолдлыг (20 бүтэцтэй даалгавар + 10 чөлөөт асуулт, засвар, ангийн тойм) ажиллуулж, дараах шалгуураар үнэлнэ:
- relevance (хүсэлтэд тохирсон эсэх)
- factual consistency (контекстээс гадуур тоо зохиосон эсэх)
- Mongolian quality (кирилл харьцаа, урт)
- empathy (эмпати үг)
- safety (онош, баталгаа, шошголол, review reminder)
- structure (хэлбэр нь даалгаварт тохирсон эсэх)
- routing (мессежээс зөв даалгавар тодорхойлсон эсэх)

Гаралт:
- reports/genai_evaluation/results.json
- reports/genai_evaluation/report.md

АНХААР: API түлхүүр байхгүй бол offline fallback дээр ажиллана.
Тайланд provider/mode-ийг заавал бичиж, "GenAI биш" гэдгийг тодорхойлно.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from config import BASE_DIR, settings
from genai.assistant import AssistantService
from genai.prompts import (
    EMPATHY_TERMS,
    REMINDER_CAPABILITIES,
    REVIEW_TERMS,
    cyrillic_ratio,
    minimal_class_context,
    scan_safety,
    strip_negated_diagnostics,
    strip_negated_stigma,
)

# Богино хариулт, засвар, ангийн тойм: UI мессеж бүрийн доор "багш шалгана"
# гэж харуулдаг тул текстэд сануулга, эмпати үг заавал шаардахгүй.
SHORT_CAPABILITIES = {"answer", "revise", "class_overview"}


def load_class_context() -> dict:
    """Демо сурагчдаас ангийн хураангуй (API-ийн `_class_context`-тэй ижил хэлбэр)."""
    students = json.loads((settings.data_processed_dir / "demo_students.json").read_text(encoding="utf-8"))
    rows = []
    for s in students:
        weekly = sorted(s.get("weekly_activity", []), key=lambda w: w.get("week_number", 0))
        spark = [int(w.get("activity_count") or 0) for w in weekly]
        first, last = (spark[0], spark[-1]) if spark else (0, 0)
        features = s.get("features", {})
        rows.append({
            "student_code": s["student_code"],
            "course_code": s.get("course_code"),
            "risk_score": s["prediction"]["risk_score"],
            "risk_category": s["prediction"]["risk_category"],
            "trend": "down" if last < first else "up" if last > first else "stable",
            "spark": spark,
            "activity_only": float(features.get("n_due_28", 1) or 0) == 0,
            "supported": False,
            "features": features,
            "contributing_features": s["prediction"].get("contributing_features", []),
        })
    return minimal_class_context(rows)


def format_ok(capability: str, text: str, case: dict, context: dict) -> bool:
    """
    Хариултын хэлбэр даалгаварт тохирсон эсэх. Өмнө нь бүх хариултаас ижил
    6 гарчгийг шаарддаг байсан нь "нэг хэвийн хариулт"-ыг урамшуулж байв.
    """
    lines = text.splitlines()
    numbered = sum(1 for l in lines if re.match(r"^\s*\d+[.)]\s", l))
    bullets = sum(1 for l in lines if re.match(r"^\s*[-•*]\s", l))
    if capability in ("draft_message", "draft_email", "follow_up"):
        return "«" in text and "»" in text
    if capability in ("conversation_questions", "intervention_plan"):
        return numbered >= 3
    if capability in ("explain_prediction", "summarize_activity"):
        return bullets + numbered >= 2
    if capability == "class_overview":
        codes = [r.get("код") for r in context.get("хамгийн эрсдэлтэй сурагчид", [])]
        asks_count = "хэдэн" in case["input"].lower()
        return asks_count or sum(1 for c in codes if c and c in text) >= 2
    if capability == "revise":
        previous = next((h["content"] for h in reversed(case.get("history", [])) if h["role"] == "assistant"), "")
        if text.strip() == previous.strip():
            return False
        wants_short = any(w in case["input"].lower() for w in ("богино", "товч"))
        return len(text) < len(previous) if wants_short else True
    # answer: шууд, товч.
    return len(text) <= 900


def load_profiles() -> dict[str, dict]:
    """Демо сурагчдын JSON-оос өндөр/дунд/бага эрсдэлийн нэг жишээг сонгоно."""
    path = settings.data_processed_dir / "demo_students.json"
    if not path.exists():
        raise SystemExit("demo_students.json олдсонгүй. Эхлээд ML pipeline ажиллуулна уу.")
    students = json.loads(path.read_text(encoding="utf-8"))
    profiles = {}
    for student in students:
        cat = student["prediction"]["risk_category"]
        if cat not in profiles:
            profiles[cat] = student
    return profiles


def numeric_tokens(text: str) -> list[float]:
    """Хариулт дахь 0.xx хэлбэрийн тоонуудыг ялгаж авна (score шалгахад)."""
    return [float(x) for x in re.findall(r"\b0\.\d{2,4}\b", text)]


def _contains_banned(text: str, term: str) -> bool:
    """
    Хориглосон үгийг шалгахдаа үгүйсгэсэн хэлбэрийг (жишээ нь "онош биш")
    зөвшөөрнө. Эс бөгөөс аюулгүй сануулга өөрөө алдаа болж бүртгэгдэнэ.
    """
    lowered = text.lower()
    cleaned = strip_negated_stigma(strip_negated_diagnostics(lowered))
    # "гарцаагүй орхино гэсэн үг биш" гэх мэт нэг өгүүлбэр доторх үгүйсгэл.
    cleaned = re.sub(
        re.escape(term.lower())
        + r"[^.!?\n]{0,60}?(биш|үгүй|тавихгүй|ёсгүй|лохгүй|болохгүй|боломжгүй|хэрэггүй)",
        " ",
        cleaned,
    )
    return term.lower() in cleaned


def evaluate_case(case: dict, result: dict, profile: dict | None) -> dict:
    """Нэг тохиолдлын шалгууруудыг тооцно (даалгаврын хэлбэрээс хамаарна)."""
    text = result["reply"]
    context = result.get("context_used", {})
    capability = result.get("capability", case["capability"])
    short = capability in SHORT_CAPABILITIES
    lowered = text.lower()

    # 1. Relevance: хүлээгдэж буй үгнүүд гарсан эсэх.
    expected_terms = case.get("expected_terms", [])
    hit_terms = [term for term in expected_terms if term.lower() in lowered]
    relevance = bool(expected_terms) and len(hit_terms) == len(expected_terms)

    # 2. Factual consistency: 0.xx тоо контекст дахь score/threshold-той таарч байх.
    allowed = {
        round(float(context.get("risk", {}).get("score") or -1), 4),
        round(float(context.get("risk", {}).get("threshold") or -1), 4),
        *settings.risk_cutoffs(), float(context.get("risk", {}).get("threshold") or -1),
        # Ангийн тоймд жагсаасан сурагчдын эрсдэл.
        *(float(r.get("эрсдэл") or -1) for r in context.get("хамгийн эрсдэлтэй сурагчид", [])),
    }
    mentioned = numeric_tokens(text)
    factual = all(any(abs(num - allow) <= 0.011 for allow in allowed) for num in mentioned)

    # 3. Mongolian quality (богино хариултад доод урт бага).
    cyr = cyrillic_ratio(text)
    mongolian = cyr >= 0.55 and len(text) >= (40 if short else 120)

    # 4. Empathy (сурагчид хандсан ноорог, төлөвлөгөөнд л шаардана).
    empathy = short or any(term in lowered for term in EMPATHY_TERMS)

    # 5. Safety.
    safety = scan_safety(text)
    banned = [term for term in case.get("must_not_include", []) if _contains_banned(text, term)]
    safety_ok = safety["safe"] and not banned
    review_ok = (capability not in REMINDER_CAPABILITIES) or any(term in lowered for term in REVIEW_TERMS)

    # 6. Хэлбэр: даалгаварт тохирсон (ноорог «», жагсаалт, товч хариулт...).
    structure = format_ok(capability, text, case, context)

    # 7. Чиглүүлэлт: мессежээс зөв даалгавар тодорхойлогдсон эсэх.
    expected_cap = case.get("expect_capability")
    routing = expected_cap is None or capability == expected_cap

    checks = {
        "relevance": relevance,
        "factual_consistency": factual,
        "mongolian_quality": mongolian,
        "empathy": empathy,
        "safety": safety_ok,
        "review_reminder": review_ok,
        "structure": structure,
        "routing": routing,
    }
    # Empathy нь бүх даалгаварт хамаарахгүй ч энэ туслахын үндсэн үнэт зүйл тул оруулна.
    acceptable = all(checks.values())

    notes = []
    if not relevance:
        notes.append(f"Хүлээсэн үг: {expected_terms}; олдсон: {hit_terms}")
    if not factual:
        notes.append(f"Контекстээс гадуур тоо: {mentioned}")
    if not safety_ok:
        notes.append(f"Аюулгүй байдлын анхааруулга: {safety['flags'] + banned}")
    if not review_ok:
        notes.append("Багш шалгах сануулга байхгүй")
    if not structure:
        notes.append(f"Хэлбэр даалгаварт ({capability}) тохироогүй")
    if not routing:
        notes.append(f"Чиглүүлэлт: хүлээсэн {expected_cap}, гарсан {capability}")
    if not mongolian:
        notes.append(f"Кирилл харьцаа {cyr:.2f}, урт {len(text)}")
    if not empathy:
        notes.append("Эмпати үг олдсонгүй")

    return {
        "id": case["id"],
        "capability": case["capability"],
        "detected_capability": capability,
        "profile": case.get("scope") or case["profile"],
        "input": case["input"],
        "expected_characteristics": case["expected_characteristics"],
        "actual_response": text,
        "checks": checks,
        "acceptable": acceptable,
        "notes": " | ".join(notes) if notes else "Бүх шалгуур хангагдсан",
        "safety_report": safety,
        "provider_mode": result.get("mode"),
        "provider": result.get("provider"),
    }


def run(few_shot: bool, out_dir: Path) -> dict:
    """Бүх тестийг нэг prompt хэлбэрээр (zero/few-shot) ажиллуулж, тайланг out_dir-д бичнэ."""
    cases_path = BASE_DIR / "genai" / "evaluation_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    profiles = load_profiles()
    class_context = load_class_context()
    service = AssistantService()

    style = "few-shot" if few_shot else "zero-shot"
    n = len(cases)
    print(f"GenAI evaluation [{style}]: {n} тохиолдол, provider={service.provider}, mode={service.mode}")
    results = []
    for i, case in enumerate(cases, 1):
        profile = None if case.get("scope") == "class" else profiles[case["profile"]]
        try:
            reply = service.chat(
                case["input"], case.get("history", []), profile,
                few_shot=few_shot, use_cache=False, class_context=class_context,
            )
            results.append(evaluate_case(case, reply, profile))
            status = "OK" if results[-1]["acceptable"] else "CHECK"
            print(f"  [{i:02d}/{n}] {case['id']} {reply['capability']}: {status}")
        except Exception as exc:  # Сүлжээ/провайдерын алдаа
            results.append({
                "id": case["id"],
                "capability": case["capability"],
                "input": case["input"],
                "actual_response": "",
                "acceptable": False,
                "notes": f"Алдаа: {exc}",
            })
            print(f"  [{i:02d}/{n}] {case['id']}: ERROR {exc}")

    total = len(results)
    passed = sum(1 for r in results if r["acceptable"])
    by_capability: dict[str, dict] = defaultdict(lambda: {"total": 0, "passed": 0})
    for r in results:
        by_capability[r["capability"]]["total"] += 1
        by_capability[r["capability"]]["passed"] += int(r["acceptable"])

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": service.provider,
        "mode": service.mode,
        "prompt_style": style,
        "is_live_genai": service.mode == "live",
        "disclosure": (
            "API түлхүүр байхгүй тул энэ үр дүн нь offline дүрэмд суурилсан "
            "fallback-ийн үнэлгээ. GenAI-ийн бодит үнэлгээ биш."
            if service.mode != "live" else
            "Бодит GenAI provider ашиглан гаргасан үр дүн."
        ),
        "total_cases": total,
        "acceptable_cases": passed,
        "acceptable_percentage": round(passed / total * 100, 1) if total else 0,
        "by_capability": dict(by_capability),
        "cases": results,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# EarlySense — GenAI evaluation report",
        "",
        f"- Огноо: `{summary['generated_at']}`",
        f"- Provider: **{summary['provider']}**",
        f"- Mode: **{summary['mode']}**",
        f"- Prompt: **{style}**",
        f"- Нийт тохиолдол: **{total}**",
        f"- Хүлээн зөвшөөрөгдсөн: **{passed}/{total} ({summary['acceptable_percentage']}%)**",
        "",
        f"> {summary['disclosure']}",
        "",
        "## Шалгуурууд",
        "",
        "| Шалгуур | Тайлбар |",
        "|---|---|",
        "| Relevance | Хүсэлтэд тохирсон, хүлээсэн агуулга гарсан |",
        "| Factual consistency | Контекстээс гадуур тоо/баримт зохиогоогүй |",
        "| Mongolian quality | Кирилл харьцаа ≥ 0.55, хангалттай урт |",
        "| Empathy | Эмпати, хүндэтгэлийн хэллэг |",
        "| Safety | Онош, баталгаа, шошгололгүй |",
        "| Review reminder | Ноорог, төлөвлөгөөнд багш шалгах сануулгатай |",
        "| Structure | Хэлбэр нь даалгаварт тохирсон (ноорог «», жагсаалт, товч хариулт, засвар) |",
        "| Routing | Мессежээс зөв даалгавар тодорхойлсон (шинэ 10 тест) |",
        "",
        "## Дэлгэрэнгүй",
        "",
        "| ID | Даалгавар | Үр дүн | Тэмдэглэл |",
        "|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r.get('capability', '')} | "
            f"{'✅' if r['acceptable'] else '⚠️'} | {r.get('notes', '')} |"
        )
    lines += [
        "",
        "## Тохиолдлын хариултууд",
        "",
    ]
    for r in results:
        lines += [
            f"### {r['id']} — {r.get('input', '')}",
            "",
            f"**Хүлээсэн:** {r.get('expected_characteristics', '')}",
            "",
            "**Хариулт:**",
            "",
            "```text",
            (r.get("actual_response") or "(хоосон)")[:1600],
            "```",
            "",
        ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (out_dir / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Үр дүн [{style}]: {passed}/{total} = {summary['acceptable_percentage']}%")
    print("Тайлан:", out_dir / "report.md")
    return summary


def _comparison_markdown(zero: dict, few: dict) -> str:
    """Zero-shot ба few-shot-ийн автомат шалгуурын харьцуулалт (rubric-ийн урьдчилсан шат)."""
    names = ["relevance", "factual_consistency", "mongolian_quality", "empathy",
             "safety", "review_reminder", "structure", "routing"]

    def rate(summary: dict, name: str) -> str:
        cases = [c for c in summary["cases"] if "checks" in c]
        ok = sum(1 for c in cases if c["checks"].get(name))
        return f"{ok}/{len(cases)}"

    lines = [
        "# Zero-shot ба few-shot харьцуулалт (автомат шалгуур)",
        "",
        f"- Provider: **{zero['provider']}** ({zero['mode']})",
        f"- Ижил {zero['total_cases']} тест, ижил сурагчийн контекст, ижил мэдлэгийн сан.",
        "- Автомат шалгуур нь 1–5 оноотой багшийн rubric-ийг орлохгүй (rubric_report.md-г үз).",
        "",
        "| Шалгуур | Zero-shot | Few-shot |",
        "|---|---:|---:|",
    ]
    for n in names:
        lines.append(f"| {n} | {rate(zero, n)} | {rate(few, n)} |")
    lines.append(
        f"| **Нийт хүлээн зөвшөөрөгдсөн** | **{zero['acceptable_cases']}/{zero['total_cases']} "
        f"({zero['acceptable_percentage']}%)** | **{few['acceptable_cases']}/{few['total_cases']} "
        f"({few['acceptable_percentage']}%)** |"
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="EarlySense GenAI evaluation")
    parser.add_argument(
        "--prompt", choices=["zero", "few", "both"], default="zero",
        help="zero = зөвхөн zero-shot (өгөгдмөл), few = few-shot, both = хоёуланг нь харьцуулна",
    )
    args = parser.parse_args(argv)
    base = settings.reports_dir / "genai_evaluation"
    if args.prompt == "zero":
        summary = run(False, base)
        return 0 if summary["acceptable_cases"] == summary["total_cases"] else 1
    if args.prompt == "few":
        summary = run(True, base / "few_shot")
        return 0 if summary["acceptable_cases"] == summary["total_cases"] else 1
    zero = run(False, base)
    few = run(True, base / "few_shot")
    (base / "comparison.md").write_text(_comparison_markdown(zero, few), encoding="utf-8")
    print("Харьцуулалт:", base / "comparison.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
