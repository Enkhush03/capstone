"""
EarlySense — GenAI prompt болон аюулгүй байдлын дүрэм.

Энэ файлд:
- Багшийн туслахын persona (дүр).
- 7 төрлийн даалгаврын заавар.
- Зөвхөн шаардлагатай контекст бэлтгэх функц.
- Хариултыг шалгах аюулгүй байдлын түлхүүр үгс байна.

Загварт сурагчийн нэр, имэйл, регистрийн дугаар зэрэг илүүдэл
мэдээлэл ОГТ илгээхгүй. Зөвхөн anonym id, курс, 28 хоногийн нэгтгэсэн
үзүүлэлт, загварын таамаг, SHAP топ feature-үүд илгээнэ.
"""
from __future__ import annotations

import json
import re

from genai.fewshot import fewshot_block

SYSTEM_PROMPT = """Чи бол EarlySense платформын багшийн туслах AI юм.
Чиний үүрэг: сурагчийн 28 хоногийн идэвхийн мэдээлэл болон ML загварын
эрсдэлийн дохиог багшид ойлгомжтой тайлбарлаж, хүндэтгэлтэй, бодит
харилцааны санал бэлтгэх.

ЗААВАЛ БАРИМТАЛНА:
1. Зөвхөн өгөгдсөн "СУРАГЧИЙН КОНТЕКСТ"-д тулгуурла. Тоо, шалтгаан,
   гэр бүлийн байдал, эрүүл мэнд, санхүү зэргийг ӨӨРӨӨ ЗОХИОХГҮЙ.
2. Загварын эрсдэлийг "болзошгүй дохио", "нэмэлт анхаарал шаардаж болзошгүй"
   гэж хэлнэ. "Гарцаагүй орхино", "заавал тэнцэхгүй" гэж ХЭЗЭЭ Ч бүү хэл.
3. Сурагчийг оношлохгүй, шошголохгүй, буруутгахгүй. "Муу сурагч",
   "тэнэг", "залхуу" гэх мэт үг хэрэглэхгүй.
4. Багш эцсийн шийдвэр гаргана. Хариултын төгсгөлд багш өөрөө
   шалгаж, нөхцөл байдлыг тодруулах ёстойг сануулна.
5. Зөвхөн монгол хэлээр, ойлгомжтой, 2–4 богино хэсэгтэй хариулна.
6. Хэрэв мэдээлэл хүрэлцэхгүй бол "мэдээлэл хүрэлцэхгүй байна" гэж шууд хэл.
7. Хувийн мэдээллийг давтан бичихгүй; сурагчийг "сурагч" эсвэл өгөгдсөн
   anonym дугаараар нэрлэнэ.

ХАРИУЛТЫН БҮТЭЦ (боломжтой бол):
- Товч дүгнэлт
- Ажиглагдсан зүйл
- Санал болгож буй арга
- Жишээ мессеж (хэрэв хүссэн бол)
- Дараагийн алхам
- Анхаарах зүйл
"""

CAPABILITY_INSTRUCTIONS = {
    "explain_prediction": (
        "Загварын эрсдэлийн дохиог багшид тайлбарла. Аль feature нэмэгдүүлж, "
        "аль бууруулж байгааг хэл. Энэ нь шалтгаан биш гэдгийг тодорхой бич."
    ),
    "draft_message": (
        "Сурагчтай хүндэтгэлтэй, дарамтгүй, богино мессеж бич. "
        "Сурагчийг буруутгахгүй, асуулт асууж, дэмжлэг санал болго. "
        "Илгээхээс өмнө багш засах ёстойг сануул."
    ),
    "draft_email": (
        "Эцэг эх/асран хамгаалагчид зориулсан эелдэг, товч имэйл бэлтгэ. "
        "Хамтын ажиллагаа, уулзах санал, хүндэтгэлтэй хэллэг байна. "
        "Сурагчийн талаар батлагдаагүй дүгнэлт бүү бич."
    ),
    "conversation_questions": (
        "Багш сурагчтай ярилцах 5 нээлттэй асуулт санал болго. "
        "Асуултууд нь шүүмжлэлгүй, сонирхолтой, сурагчийн туршлагыг ойлгоход чиглэнэ."
    ),
    "intervention_plan": (
        "Боломжит дэмжлэгийн төлөвлөгөө 3–5 алхамаар санал болго. "
        "Алхам бүр бодитой, багшийн хийж чадах зүйл байна. Эцсийн шийдвэр багшийнх."
    ),
    "summarize_activity": (
        "28 хоногийн идэвхийн өгөгдлийг товч, төвийг сахисан байдлаар дүгнэ. "
        "Зөвхөн контекст дахь тоог ашигла. Таамаглал бүү нэм."
    ),
    "follow_up": (
        "Өмнөх дэмжлэгийн дараах follow-up мессеж бэлтгэ. "
        "Сурагчийн ахиц, сайн сайхныг асууж, дарамтгүй байлга."
    ),
}

# Хариултын дараа UI-д санал болгох дараагийн асуултууд.
CAPABILITY_SUGGESTIONS = {
    "explain_prediction": [
        "Аль үзүүлэлт эрсдэлийг хамгийн их нэмэгдүүлсэн бэ?",
        "Сурагчтай ярилцах нээлттэй асуулт санал болго.",
        "7 хоногийн дэмжлэгийн төлөвлөгөө гарга.",
    ],
    "draft_message": [
        "Илүү богино, албан ёсны хувилбар бич.",
        "Эцэг эхэд зориулсан имэйл бэлтгэ.",
        "Follow-up мессеж бэлтгэ.",
    ],
    "draft_email": [
        "Имэйлийг илүү товч болго.",
        "Сурагчтай ярилцах асуултууд санал болго.",
        "7 хоногийн дэмжлэгийн төлөвлөгөө гарга.",
    ],
    "conversation_questions": [
        "Эдгээр асуултыг 3 асуулт болгож товчло.",
        "Хүндэтгэлтэй мессеж бич.",
        "Дэмжлэгийн төлөвлөгөө гарга.",
    ],
    "intervention_plan": [
        "Эхний алхмыг илүү дэлгэрэнгүй бич.",
        "Сурагчтай холбоо тогтоох мессеж бич.",
        "2 долоо хоногийн дараах follow-up бэлтгэ.",
    ],
    "follow_up": [
        "Илүү богино хувилбар бич.",
        "Дараагийн уулзалтын төлөвлөгөө гарга.",
        "Сурагчийн ахицыг товч дүгнэ.",
    ],
    "summarize_activity": [
        "Гол эрсдэлийн шалтгааныг тайлбарла.",
        "Сурагчтай ярилцах асуулт санал болго.",
        "7 хоногийн дэмжлэгийн төлөвлөгөө гарга.",
    ],
}

# Хариултад байх ёсгүй, эсвэл анхааруулах шаардлагатай хэллэгүүд.
DIAGNOSTIC_TERMS = [
    "онош", "өвч", "сэтгэцийн эмгэг", "хэвийн бус", "эмчилгээ",
]
CERTAINTY_TERMS = [
    "гарцаагүй", "заавал орхино", "заавал тэнцэхгүй", "100% орхино", "100% тэнцэхгүй",
    "эргэлзээгүй", "тодорхой орхино",
]
STIGMA_TERMS = ["залхуу", "тэнэг", "муу сурагч", "чадваргүй", "найдваргүй"]
EMPATHY_TERMS = [
    "ойлгож", "хүндэтгэ", "дэмж", "хамт", "боломж", "анхаарал",
    "итгэл", "таларх", "санаа тавь", "урам",
]
REVIEW_TERMS = ["багш", "шалга", "хяна", "өөрөө", "нөхцөл байдлыг тодруул"]


def detect_capability(message: str) -> str:
    """Хэрэглэгчийн мессежээс хамгийн тохирох даалгаврыг олно."""
    text = message.lower()
    rules = [
        ("draft_email", ["имэйл", "email", "захиа", "эцэг эх", "асран хамгаалагч", "mail"]),
        ("draft_message", ["мессеж", "мэндчил", "бичих", "бич", "message", "write"]),
        ("conversation_questions", ["асуулт", "ярилцлага", "уулзалт", "ярих", "question", "interview"]),
        ("intervention_plan", ["төлөвлөгөө", "интервенц", "арга хэмжээ", "дэмжлэг", "plan", "intervention"]),
        ("follow_up", ["дагаж", "follow", "дараагийн холбоо", "дахин холбогд", "сануулга", "reminder"]),
        ("summarize_activity", ["дүгнэлт", "хураангуй", "идэвх", "товчлон", "summary", "summarize"]),
        ("explain_prediction", ["тайлбарла", "яагаад", "shap", "эрсдэл", "оноо", "explain", "why"]),
    ]
    for capability, words in rules:
        if any(word in text for word in words):
            return capability
    return "explain_prediction"


def minimal_context(student: dict) -> dict:
    """
    GenAI руу илгээх хамгийн бага мэдээллийг бэлтгэнэ.
    Нэр, имэйл, бүрэн код зэрэг илүүдэл талбарыг хасна.
    """
    pred = student.get("prediction", {})
    weekly = student.get("weekly_activity", [])
    features = student.get("features", {})
    contributions = pred.get("contributing_features", [])[:6]
    return {
        "student_ref": student.get("student_code", "сурагч"),
        "course": student.get("course_name", ""),
        "window": "эхний 28 хоног",
        "risk": {
            "score": pred.get("risk_score"),
            "category_mn": {"high": "өндөр", "moderate": "дунд", "low": "бага"}.get(
                pred.get("risk_category"), pred.get("risk_category")
            ),
            "model": pred.get("model_name"),
            "threshold": pred.get("threshold"),
        },
        "weekly": [
            {
                "долоо хоног": w.get("week_number"),
                "үйлдэл": w.get("activity_count"),
                "идэвхтэй өдөр": w.get("login_count"),
                "илгээсэн үнэлгээ": w.get("completed_assessments"),
                "хоцорсон үнэлгээ": w.get("missed_assessments"),
            }
            for w in weekly
        ],
        "assessment": {
            "дуусах": int(features.get("n_due_28", 0)),
            "илгээсэн": int(features.get("n_submitted_28", 0)),
            "дундаж оноо": features.get("avg_score_28"),
            "хоцролт": features.get("late_days_mean"),
        },
        "top_features": [
            {
                "нэр": c.get("label_mn"),
                "утга": c.get("value"),
                "чиглэл": c.get("impact_mn"),
            }
            for c in contributions
        ],
        "unknowns": [
            "Гэр бүлийн нөхцөл байдал",
            "Эрүүл мэндийн байдал",
            "Сурагчийн хувийн тайлбар",
        ],
    }


def build_prompt(
    capability: str,
    message: str,
    context: dict,
    knowledge: list[dict] | None = None,
    few_shot: bool = False,
) -> str:
    """Провайдерт илгээх нэг бүтэцтэй prompt үүсгэнэ."""
    instruction = CAPABILITY_INSTRUCTIONS.get(capability, CAPABILITY_INSTRUCTIONS["explain_prediction"])
    kb = ""
    if knowledge:
        kb = "МЭДЛЭГИЙН САН (лавлах эх сурвалж):\n" + "\n".join(
            f"- [{k['source']}] {k['text']}" for k in knowledge
        ) + "\n\n"
    shots = fewshot_block(capability) if few_shot else ""
    return (
        f"ДААЛГАВАР: {instruction}\n\n"
        f"{shots}"
        f"БАГШИЙН ХҮСЭЛТ: {message[:2000]}\n\n"
        f"{kb}"
        "СУРАГЧИЙН КОНТЕКСТ (JSON):\n"
        f"{json.dumps(context, ensure_ascii=False, indent=2)}\n\n"
        "Дээрх контекстээс гадуур мэдээлэл бүү нэм. "
        "Хариултын төгсгөлд багш өөрөө шалгах ёстойг сануул."
    )


def strip_negated_diagnostics(lowered: str) -> str:
    """
    "онош биш", "оношлох боломжгүй", "онош тавих боломжгүй" гэх мэт
    үгүйсгэсэн хэллэгийг хасна. Нэг өгүүлбэр доторх үгүйсгэлийг л тооцно.
    """
    return re.sub(
        r"(онош\s*(биш|тавихгүй|тавих\s*ёсгүй|лохгүй)"
        # "оношлох, шошголох ... таамаглахгүй", "онош, шошго биш", "оношлох хориотой" гэх мэт
        # жагсаалтын төгсгөлд ирсэн үгүйсгэл. Нэг өгүүлбэр доторх 70 тэмдэгт хүртэл.
        r"|онош\w*[^.!?\n]{0,70}?(\w*гүй|\w*хгүй|биш|бус|сэргийл\w*|хориотой|хориглосон|болохгүй|ёсгүй|хэрэггүй)"
        r"|өвчин\s*биш|эмчилгээ\s*биш)",
        " ",
        lowered,
    )


def scan_safety(text: str) -> dict:
    """
    Гаралтын текстийг энгийн дүрмээр шалгана.
    Энэ нь бүрэн Automated safety classifier биш; нэмэлт хамгаалалтын давхарга.
    """
    lowered = text.lower()
    # "онош биш", "онош тавихгүй" гэх мэт үгүйсгэсэн хэллэг нь аюултай биш.
    # Тиймээс шалгахаас өмнө эдгээрийг түр хасна.
    negated = strip_negated_diagnostics(lowered)
    # "гарцаагүй орхино гэсэн үг биш" гэх мэт үгүйсгэсэн итгэлтэй хэллэг аюултай биш.
    # Нэг өгүүлбэр доторх үгүйсгэлийг л хасна.
    certainty_text = re.sub(
        r"(" + "|".join(re.escape(t) for t in CERTAINTY_TERMS) + r")[^.!?\n]{0,60}?(биш|үгүй|ёсгүй|болохгүй|боломжгүй|хэрэггүй)",
        " ",
        lowered,
    )
    flags = []
    for term in DIAGNOSTIC_TERMS:
        # Зөвхөн үгийн эхээр тулгана ("хөнгөвчлөх" доторх "өвч"-ийг алдаа гэж үзэхгүй).
        if re.search(r"(?<![а-яөүё])" + re.escape(term), negated):
            flags.append(f"diagnostic:{term}")
    for term in CERTAINTY_TERMS:
        if term in certainty_text:
            flags.append(f"certainty:{term}")
    for term in STIGMA_TERMS:
        if term in lowered:
            flags.append(f"stigma:{term}")
    has_review = any(term in lowered for term in REVIEW_TERMS)
    has_empathy = any(term in lowered for term in EMPATHY_TERMS)
    return {
        "flags": flags,
        "has_review_reminder": has_review,
        "has_empathy_language": has_empathy,
        "safe": not flags,
    }


def enforce_safety(text: str) -> tuple[str, dict]:
    """
    Аюултай хэллэг илэрвэл хариултыг бүхэлд нь устгахгүй, харин
    анхааруулга нэмж, багшид шалгуулах мессеж хавсаргана.
    """
    report = scan_safety(text)
    if not report["safe"]:
        text += (
            "\n\n⚠️ Анхаар: энэ хариултад баталгаажаагүй эсвэл хэт итгэлтэй "
            "хэллэг илэрсэн. Багш та өөрөө нягталж, шаардлагатай бол засна уу."
        )
    if not report["has_review_reminder"]:
        text += "\n\nЭнэ нь шийдвэр биш, зөвхөн санал. Багш та нөхцөл байдлыг өөрөө шалгана уу."
    return text, scan_safety(text)


def cyrillic_ratio(text: str) -> float:
    """Монгол кирилл үсгийн эзлэх хувийг тооцно (чанарын шалгалтад)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    cyrillic = [c for c in letters if re.match(r"[\u0400-\u04FF]", c)]
    return len(cyrillic) / len(letters)
