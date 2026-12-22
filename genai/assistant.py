"""
EarlySense — GenAI туслахын үйлчилгээ.

Дэмжигдэх провайдер:
- Google Gemini (GEMINI_API_KEY)
- OpenAI (OPENAI_API_KEY)

Түлхүүр байхгүй үед `OfflineAssistant` ажиллана. Энэ нь GenAI БИШ,
зөвхөн дүрэмд суурилсан демо хариулт. UI дээр үүнийг тодорхой харуулна.
Тиймээс шүүгчид "GenAI ажиллаж байна" гэж төөрөгдөхгүй.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone

import httpx

from config import settings
from genai.retriever import retrieve
from genai.prompts import (
    CAPABILITY_SUGGESTIONS,
    CLASS_CAPABILITIES,
    REMINDER_CAPABILITIES,
    SYSTEM_PROMPT,
    build_prompt,
    detect_capability,
    enforce_safety,
    minimal_context,
    scan_safety,
)

GREETINGS = ("сайн уу", "сайн байна уу", "сайн байцгаана уу", "hello", "hi ", "мэнд")


def _previous_reply(history: list[dict]) -> str | None:
    """Түүхийн хамгийн сүүлийн AI хариулт (засвар хийхэд хэрэглэнэ)."""
    for item in reversed(history):
        if item.get("role") == "assistant" and item.get("content"):
            return item["content"]
    return None


CACHE_TTL_SECONDS = 3600
CACHE_MAX_ENTRIES = 256


def _percent(value: object) -> str:
    """0–1 магадлалыг багшид ойлгомжтой хувь болгоно."""
    try:
        return f"{round(float(value) * 100)}%"
    except (TypeError, ValueError):
        return "тооцоогүй"


class GenAIError(RuntimeError):
    """Провайдерын алдаа. API давхарга үүнийг 502 болгож буцаана."""


def _clean_history(history: list[dict], limit: int = 8) -> list[dict]:
    """Чатын түүхийг роль, уртаар хязгаарлаж цэвэрлэнэ."""
    cleaned = []
    for item in history[-limit:]:
        role = item.get("role")
        text = str(item.get("content") or item.get("text") or "").strip()
        if role in ("user", "assistant") and text:
            cleaned.append({"role": role, "content": text[:2000]})
    return cleaned


class OfflineAssistant:
    """
    API түлхүүргүй үеийн дүрэмд суурилсан хариулт.
    Зөвхөн контекст дахь бодит тоог ашиглана; шинэ баримт зохиохгүй.
    """

    provider = "offline-template"
    mode = "offline"

    def reply(
        self, capability: str, message: str, context: dict, previous: str | None = None
    ) -> str:
        if "хамгийн эрсдэлтэй сурагчид" in context:
            return self._class_reply(capability, message, context, previous)
        if capability == "revise":
            return self._revise(message, previous)
        if capability == "answer":
            return self._answer(message, context)
        return self._structured(capability, message, context)

    @staticmethod
    def _revise(message: str, previous: str | None) -> str:
        """Дүрэмд суурилсан горим нь зөвхөн товчилж чадна (өнгө аяс, хэлийг өөрчлөхгүй)."""
        if not previous:
            return "Засах өмнөх хариулт олдсонгүй. Эхлээд хүссэн зүйлээ бичнэ үү."
        paragraphs = [p.strip() for p in previous.split("\n\n") if p.strip()]
        quoted = [p for p in paragraphs if "«" in p]
        short = quoted[:1] or paragraphs[:2]
        return (
            "\n\n".join(short)
            + "\n\n(Дүрэмд суурилсан горимд зөвхөн товчилж чадна; өнгө аяс, хэлийг "
            "өөрчлөхийн тулд GenAI түлхүүр тохируулна уу.)"
        )

    @staticmethod
    def _answer(message: str, context: dict) -> str:
        student = context.get("student_ref", "сурагч")
        risk = context.get("risk", {})
        text = " ".join(message.lower().split())
        if any(text.startswith(g) for g in GREETINGS):
            return (
                f"Сайн байна уу! Би {student}-ийн эрсдэлийн дохиог тайлбарлах, мессеж, имэйл, "
                "ярилцлагын асуулт, дэмжлэгийн төлөвлөгөө бэлтгэхэд тусална."
            )
        features = [f.get("нэр") for f in context.get("top_features", [])[:2] if f.get("нэр")]
        assessment = context.get("assessment", {})
        due = int(assessment.get("дуусах") or 0)
        missed = max(0, due - int(assessment.get("илгээсэн") or 0))
        lines = [
            f"{student}-ийн эрсдэлийн дохио {risk.get('category_mn', 'тодорхойгүй')} "
            f"({_percent(risk.get('score'))}) байна."
        ]
        if features:
            lines.append("Хамгийн их нөлөөлсөн үзүүлэлт: " + ", ".join(features) + ".")
        if missed:
            lines.append(f"{due} үнэлгээнээс {missed} нь хоцорсон.")
        lines.append(
            "Дүрэмд суурилсан горим чөлөөт асуултыг бүрэн ойлгохгүй тул доорх "
            "горимуудаас (Тайлбар, Мессеж, Төлөвлөгөө) сонгоно уу."
        )
        return " ".join(lines)

    @staticmethod
    def _class_reply(capability: str, message: str, context: dict, previous: str | None) -> str:
        if capability == "revise":
            return OfflineAssistant._revise(message, previous)
        dist = context.get("эрсдэлийн хуваарилалт", {})
        top = context.get("хамгийн эрсдэлтэй сурагчид", [])
        lines = [
            f"Нийт {context.get('нийт сурагч', 0)} сурагчаас өндөр эрсдэлтэй {dist.get('өндөр', 0)}, "
            f"дунд {dist.get('дунд', 0)}, бага {dist.get('бага', 0)}. "
            f"{context.get('дэмжлэг авч буй', 0)} нь дэмжлэг авч байна.",
        ]
        if top:
            lines += ["", "Эхний ээлжинд анхаарах сурагчид:"]
            for i, s in enumerate(top[:5], start=1):
                note = []
                if s.get("хоцорсон үнэлгээ"):
                    note.append(f"{s['хоцорсон үнэлгээ']} үнэлгээ хоцорсон")
                note.append(f"28 хоногоос {s.get('идэвхтэй өдөр (28-аас)', 0)} өдөр идэвхтэй")
                if s.get("дэмжлэг авч байгаа"):
                    note.append("дэмжлэг авч байгаа")
                lines.append(
                    f"{i}. {s.get('код')} — эрсдэл {_percent(s.get('эрсдэл'))}; " + ", ".join(note) + "."
                )
        lines += ["", "Эрсдэл бол дохио; дарааллыг багш та өөрөө шийднэ."]
        return "\n".join(lines)

    def _structured(self, capability: str, message: str, context: dict) -> str:
        student = context.get("student_ref", "сурагч")
        risk = context.get("risk", {})
        weekly = context.get("weekly", [])
        assessment = context.get("assessment", {})
        features = context.get("top_features", [])
        score = _percent(risk.get("score"))
        category = risk.get("category_mn", "тодорхойгүй")
        clicks = [int(w.get("үйлдэл") or 0) for w in weekly]
        active = [int(w.get("идэвхтэй өдөр") or 0) for w in weekly]
        due = int(assessment.get("дуусах") or 0)
        submitted = int(assessment.get("илгээсэн") or 0)
        missed = max(0, due - submitted)
        avg_score = assessment.get("дундаж оноо")
        last = weekly[-1] if weekly else {}

        if len(clicks) >= 2 and clicks[0] != clicks[-1]:
            direction = "буурсан" if clicks[-1] < clicks[0] else "өссөн"
            trend = (
                f"Долоо хоногуудын хооронд идэвх {direction} "
                f"({clicks[0]} → {clicks[-1]} үйлдэл)."
            )
        elif clicks:
            trend = "Идэвхийн түвшин харьцангуй тогтвортой байсан."
        else:
            trend = "Харьцуулах долоо хоногийн идэвх бүртгэгдээгүй."

        assessment_line = f"- Үнэлгээ: {due}-ээс {submitted} илгээсэн"
        if missed:
            assessment_line += f", {missed} хоцорсон"
        if avg_score is not None:
            try:
                assessment_line += f"; дундаж оноо {round(float(avg_score), 2)}"
            except (TypeError, ValueError):
                pass
        assessment_line += "."

        # Контекстээс бодит тоонуудыг гаргаж, давтагдахгүй.
        lines = [
            "**Товч дүгнэлт**",
            f"{student} сурагчийн эхний 28 хоногийн өгөгдлөөр загвар "
            f"**{category}** эрсдэлийн дохио ({score}) илрүүлсэн. Энэ нь онош биш, "
            "багшийн нэмэлт анхаарал шаардаж болзошгүй дохио юм.",
            "",
            "**Ажиглагдсан зүйл**",
            f"- Сүүлийн 4 долоо хоногийн үйлдэл: {', '.join(str(c) for c in clicks) or '—'}.",
            f"- Идэвхтэй өдрүүд: {', '.join(str(a) for a in active) or '—'}.",
            assessment_line,
            f"- {trend}",
            "- Гэр бүл, эрүүл мэнд, сэтгэцийн байдлын талаарх мэдээлэл "
            "контекстэд байхгүй тул таамаглахгүй; багш ярилцлагаар тодруулна.",
        ]
        if features:
            lines.append("- Загварт хамгийн их нөлөөлсөн шинжүүд:")
            for item in features[:4]:
                lines.append(
                    f"  · {item.get('нэр')} — {item.get('чиглэл')} "
                    f"(утга: {item.get('утга')})"
                )
        lines += ["", "**Санал болгож буй арга**"]

        if capability == "draft_message":
            lines += [
                "Сурагчтай холбоо тогтоох богино мессеж:",
                "",
                "«Сайн байна уу. Таны сүүлийн үеийн суралцах идэвхэд өөрчлөлт "
                "ажиглагдсан тул тантай ярилцахыг хүсэж байна. Асуудал гарсан бол "
                "хамтдаа шийдэх арга хайж, шаардлагатай дэмжлэгийг санал болгоход "
                "бэлэн байна. Хэзээ тохиромжтой вэ?»",
                "",
                "Хүлээн авагчийн нэрийг багш нэмж, илгээхээс өмнө нөхцөл "
                "байдлыг шалгаж засна уу.",
            ]
        elif capability == "draft_email":
            week_info = (
                "Сүүлийн 4 долоо хоногт бүртгэгдсэн үйлдэл: "
                f"{', '.join(str(c) for c in clicks)}. "
                if clicks else ""
            )
            eval_info = (
                f"{due}-ээс {submitted} үнэлгээ илгээсэн."
                if due else "Үнэлгээний мэдээлэл хараахан бүртгэгдээгүй."
            )
            lines += [
                "Эцэг эх/асран хамгаалагчид зориулсан имэйл:",
                "",
                "«Эрхэм хүндэт эцэг эх/асран хамгаалагч аа,",
                "",
                "Таны хүүхдийн суралцах идэвхийн талаар хамтдаа ярилцахыг "
                f"хүсэж байна. {week_info}{eval_info}",
                "",
                "Тантай уулзаж, хүүхдэд үзүүлэх дэмжлэгийн аргаа хамт "
                "тодорхойлохыг хүсэж байна. Тохиромжтой цагаа мэдэгдэнэ үү.",
                "",
                "Хүндэтгэсэн, багш.»",
                "",
                "Илгээхээс өмнө багш та агуулгыг нягтална уу.",
            ]
        elif capability == "conversation_questions":
            lines += [
                "Ярилцлагын нээлттэй асуултууд:",
                "1. Энэ хугацаанд суралцахад тань хамгийн хэцүү байсан зүйл юу вэ?",
                "2. Хичээлийн ажил, хувийн амьдралын тэнцвэр тань ямар байна?",
                "3. Ямар дэмжлэг танд хамгийн их тустай байх вэ?",
                "4. Платформ ашиглахад техникийн саад гарсан уу?",
                "5. Дараагийн 2 долоо хоногт юунд анхаарахыг хүсэж байна?",
            ]
            if missed:
                lines.append(
                    f"6. Хоцорсон {missed} үнэлгээний талаар ярилцахад "
                    "тохиромжтой юу, ямар саад гарсан бэ?"
                )
        elif capability == "intervention_plan":
            steps = ["10–15 минутын нэг удаагийн ярилцлага товлох."]
            if missed:
                steps.append(f"Хоцорсон {missed} үнэлгээний шалтгааныг хамт тодруулах.")
            else:
                steps.append("Одоогийн идэвхийг хадгалах жижиг, хүрэх боломжтой зорилт тогтоох.")
            if "буурсан" in trend:
                steps.append("Идэвх буурсан долоо хоногийн ачаалал, цагийн зохион байгуулалтыг ярилцах.")
            else:
                steps.append("Платформд долоо хоногт 2 удаа орох сануулга тохируулах.")
            steps.append("7 хоногийн дараа ахицыг товч үнэлэх.")
            steps.append("2 долоо хоногийн дараа дахин уулзаж, үр дүнг хамт хянах.")
            lines += ["Боломжит дэмжлэгийн төлөвлөгөө:"]
            lines += [f"{i}. {s}" for i, s in enumerate(steps[:5], start=1)]
            lines += [
                "",
                "Эцсийн шийдвэр, төлөвлөгөөг багш та өөрөө батална уу.",
            ]
        elif capability == "follow_up":
            lines += [
                "Follow-up мессеж:",
                "",
                "«Сайн байна уу. Өмнөх ярилцлагын дараа таны суралцах идэвх "
                "хэр байгааг сонирхож байна. Хийсэн зүйл, тулгарсан бэрхшээлээ "
                "хуваалцаж болно. Би танд дэмжлэг үзүүлэхэд бэлэн байна.»",
                "",
                "Хүлээн авагчийн нэрийг багш нэмж, илгээхээс өмнө засна уу.",
            ]
        elif capability == "summarize_activity":
            lines += [
                (
                    f"Сүүлийн долоо хоногт {last.get('үйлдэл', 0)} үйлдэл, "
                    f"{last.get('идэвхтэй өдөр', 0)} идэвхтэй өдөр бүртгэгдсэн."
                    if last else "Долоо хоногийн идэвх бүртгэгдээгүй."
                ),
                "",
                "Дээрх тоо нь зөвхөн 28 хоногийн бүртгэгдсэн идэвхийн "
                "хураангуй. Гэр бүл, эрүүл мэнд, санхүү зэрэг шалтгааныг "
                "өгөгдөл харуулахгүй. Багш ярилцлагаар тодруулна.",
            ]
        else:
            lines += [
                "Эхлээд сурагчтай богино ярилцаж, идэвх буурах шалтгааныг "
                "нээлттэй асуултаар тодруулна. Дараа нь хичээлийн дэмжлэг, "
                "цагийн зохион байгуулалт, техникийн саад гэсэн чиглэлээр "
                "тохирох дэмжлэгийг санал болгоно.",
            ]
            if missed:
                lines.append(
                    f"Хоцорсон {missed} үнэлгээг нөхөх боломж, хугацааны "
                    "талаар тодруулна."
                )
        lines += [
            "",
            "**Анхаарах зүйл**",
            "Энэ хариулт нь загварын статистик дохио болон бүртгэгдсэн "
            "идэвхэд тулгуурласан санал юм. Сурагчийн хувийн нөхцөл байдлыг "
            "багш өөрөө шалгаж, эцсийн шийдвэрийг гаргана уу.",
        ]
        return "\n".join(lines)


class AssistantService:
    """Провайдер сонгож, prompt илгээж, хариултыг аюулгүй болгоно."""

    def __init__(self) -> None:
        self.offline = OfflineAssistant()
        self._cache: dict[str, tuple[float, dict]] = {}

    @property
    def provider(self) -> str:
        # Сонгосон провайдерын түлхүүр байхгүй бол нөгөөд шилжинэ.
        if settings.genai_provider == "openai" and settings.openai_api_key:
            return "openai"
        if settings.genai_provider == "gemini" and settings.gemini_api_key:
            return "gemini"
        if settings.gemini_api_key:
            return "gemini"
        if settings.openai_api_key:
            return "openai"
        return "offline"

    @property
    def mode(self) -> str:
        return "live" if self.provider != "offline" else "offline"

    def _call_gemini(self, prompt: str, history: list[dict]) -> str:
        # Gemini-ийн REST API. SDK шаардлагагүй тул deployment хөнгөн.
        contents = []
        for item in history:
            contents.append({
                "role": "model" if item["role"] == "assistant" else "user",
                "parts": [{"text": item["content"]}],
            })
        contents.append({"role": "user", "parts": [{"text": prompt}]})
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent"
        )
        try:
            with httpx.Client(timeout=settings.genai_timeout) as client:
                # 429 (хязгаар) болон 503 (ачаалал) үед богино хүлээгээд дахин оролдоно.
                for attempt, delay in enumerate((3, 8, 20, 40, None)):
                    response = client.post(
                        url,
                        params={"key": settings.gemini_api_key},
                        json={
                            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                            "contents": contents,
                            "generationConfig": {
                                "temperature": 0.4,
                                "topP": 0.9,
                                "maxOutputTokens": 1400,
                            },
                        },
                    )
                    if response.status_code in (429, 503) and delay is not None:
                        time.sleep(delay)
                        continue
                    break
            response.raise_for_status()
            data = response.json()
            # Gemini 3.x хариултыг олон part-аар өгч болно; бодол (thought) part-ыг орхиж бүгдийг нэгтгэнэ.
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            if not text:
                raise KeyError("empty")
            return text
        except httpx.HTTPStatusError as exc:
            # URL дахь API түлхүүрийг алдаанд ил гаргахгүй.
            raise GenAIError(
                f"Gemini HTTP {exc.response.status_code} "
                f"(загвар: {settings.gemini_model}): {exc.response.text[:200]}"
            ) from None
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise GenAIError(f"Gemini хариулт авч чадсангүй: {type(exc).__name__}") from None

    def _call_openai(self, prompt: str, history: list[dict]) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages += history
        messages.append({"role": "user", "content": prompt})
        try:
            with httpx.Client(timeout=settings.genai_timeout) as client:
                response = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.openai_model,
                        "messages": messages,
                        "temperature": 0.4,
                        "max_tokens": 1400,
                    },
                )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise GenAIError(f"OpenAI хариулт авч чадсангүй: {exc}") from exc

    def chat(
        self,
        message: str,
        history: list[dict],
        student: dict | None,
        few_shot: bool = False,
        use_cache: bool = True,
        capability: str | None = None,
        class_context: dict | None = None,
    ) -> dict:
        """
        Оролт: багшийн мессеж, өмнөх чат, сурагчийн profile (эсвэл None),
        шаардлагатай үед ангийн хураангуй (`minimal_class_context`).
        Гаралт: хариулт + provider/mode + аюулгүй байдлын тайлан.
        """
        message = (message or "").strip()
        if not message:
            raise ValueError("Мессеж хоосон байна.")
        history_clean = _clean_history(history)
        previous = _previous_reply(history_clean)
        capability = capability or detect_capability(
            message, has_previous=previous is not None, has_student=student is not None
        )
        if capability == "revise" and previous is None:
            capability = "answer"
        if student is None and capability not in CLASS_CAPABILITIES:
            raise ValueError("Энэ даалгаварт эхлээд сурагч сонгоно уу.")

        use_class = student is None or capability == "class_overview"
        if use_class:
            if class_context is None:
                raise ValueError("Ангийн мэдээлэл олдсонгүй.")
            context = dict(class_context)
            if student is not None:
                context["сонгосон сурагч"] = student.get("student_code")
            risk_hint = ""
        else:
            context = minimal_context(student)
            risk_hint = context.get("risk", {}).get("category_mn", "") or ""
        knowledge = retrieve(message, k=3, extra=capability.replace("_", " ") + " " + risk_hint)
        prompt = build_prompt(
            capability, message, context, knowledge, few_shot=few_shot, previous_reply=previous
        )

        # Бодит provider-ийн хариуг (түүхгүй асуултад) хадгалж, давтан дуудлагыг
        # хэмнэнэ. Түлхүүр нь prompt-ийн hash тул контекст, асуулт, даалгавар,
        # few-shot-ийн аль нэг өөрчлөгдвөл шинээр дуудна.
        cache_key = None
        if use_cache and not history_clean and self.provider != "offline":
            normalized = build_prompt(
                capability, " ".join(message.lower().split()), context, knowledge, few_shot=few_shot
            )
            cache_key = "|".join([
                self.provider,
                settings.gemini_model if self.provider == "gemini" else settings.openai_model,
                hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
            ])
            hit = self._cache.get(cache_key)
            if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
                return {**hit[1], "cached": True}

        if self.provider == "gemini":
            text = self._call_gemini(prompt, history_clean)
        elif self.provider == "openai":
            text = self._call_openai(prompt, history_clean)
        else:
            text = self.offline.reply(capability, message, context, previous)

        text, safety = enforce_safety(text, remind=capability in REMINDER_CAPABILITIES)
        # 7 хэсгийн бүтэцтэй эсэхийг UI-д мэдэгдэхээр тооцно.
        structure_hits = sum(
            1 for marker in ["Товч", "Ажиглагдсан", "Санал", "Жишээ", "Дараагийн", "Анхаар"]
            if marker.lower() in text.lower()
        )
        result = {
            "reply": text,
            "capability": capability,
            "provider": self.offline.provider if self.provider == "offline" else self.provider,
            "mode": self.mode,
            "disclosure": (
                "GenAI API түлхүүр тохируулаагүй тул дүрэмд суурилсан демо "
                "хариулт үзүүлж байна. Бодит GenAI хариулт авахын тулд .env "
                "файлд GEMINI_API_KEY эсвэл OPENAI_API_KEY оруулна уу."
                if self.mode == "offline" else
                "AI үүсгэсэн санал. Багш заавал шалгаж, эцсийн шийдвэрийг өөрөө гаргана."
            ),
            "safety": safety,
            "structure_score": structure_hits,
            "suggestions": CAPABILITY_SUGGESTIONS.get(
                "class_overview" if student is None else capability, []
            ),
            "scope": "class" if use_class else "student",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "context_used": context,
            "sources": sorted({k["source"] for k in knowledge}),
            "prompt_style": "few_shot" if few_shot else "zero_shot",
            "cached": False,
        }
        if cache_key:
            if len(self._cache) >= CACHE_MAX_ENTRIES:
                self._cache.pop(next(iter(self._cache)))
            self._cache[cache_key] = (time.time(), result)
        return result


assistant_service = AssistantService()
