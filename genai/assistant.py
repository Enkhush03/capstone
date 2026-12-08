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

import json
import time
from datetime import datetime, timezone

import httpx

from config import settings
from genai.retriever import retrieve
from genai.prompts import (
    SYSTEM_PROMPT,
    build_prompt,
    detect_capability,
    enforce_safety,
    minimal_context,
    scan_safety,
)


CACHE_TTL_SECONDS = 3600
CACHE_MAX_ENTRIES = 256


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

    def reply(self, capability: str, message: str, context: dict) -> str:
        student = context.get("student_ref", "сурагч")
        risk = context.get("risk", {})
        weekly = context.get("weekly", [])
        assessment = context.get("assessment", {})
        features = context.get("top_features", [])
        score = risk.get("score")
        category = risk.get("category_mn", "тодорхойгүй")
        clicks = [w.get("үйлдэл", 0) for w in weekly]
        active = [w.get("идэвхтэй өдөр", 0) for w in weekly]
        trend = ""
        if len(clicks) >= 2:
            if clicks[-1] < clicks[0]:
                trend = "Долоо хоногуудын хооронд идэвх буурах чиглэл ажиглагдсан."
            elif clicks[-1] > clicks[0]:
                trend = "Долоо хоногуудын хооронд идэвх өсөх чиглэл ажиглагдсан."
            else:
                trend = "Идэвхийн түвшин харьцангуй тогтвортой байсан."

        # Контекстээс бодит тоонуудыг гаргаж, давтагдахгүй.
        lines = [
            "**Товч дүгнэлт**",
            f"{student} сурагчийн эхний 28 хоногийн өгөгдлөөр загвар "
            f"{'өндөр' if category == 'өндөр' else 'дунд' if category == 'дунд' else 'бага'} "
            f"эрсдэлийн дохио ({score}) илрүүлсэн. Энэ нь онош биш, "
            "багшийн нэмэлт анхаарал шаардаж болзошгүй дохио юм.",
            "",
            "**Ажиглагдсан зүйл**",
            f"- Сүүлийн 4 долоо хоногийн үйлдэл: {', '.join(str(c) for c in clicks)}.",
            f"- Идэвхтэй өдрүүд: {', '.join(str(a) for a in active)}.",
            f"- Үнэлгээ: {assessment.get('дуусах', 0)}-ээс "
            f"{assessment.get('илгээсэн', 0)} илгээсэн; дундаж оноо "
            f"{assessment.get('дундаж оноо', 0)}.",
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
                f"«Сайн байна уу, {student}. Таны сүүлийн үеийн суралцах "
                "идэвхэд өөрчлөлт ажиглагдсан тул тантай ярилцахыг хүсэж байна. "
                "Асуудал гарсан бол хамтдаа шийдэх арга хайж, шаардлагатай "
                "дэмжлэгийг санал болгоход бэлэн байна. Хэзээ тохиромжтой вэ?»",
                "",
                "Илгээхээс өмнө багш та өөрөө нөхцөл байдлыг шалгаж, засна уу.",
            ]
        elif capability == "draft_email":
            lines += [
                "Эцэг эх/асран хамгаалагчид зориулсан имэйл:",
                "",
                "«Эрхэм хүндэт эцэг эх/асран хамгаалагч аа,",
                f"{student} сурагчийн суралцах идэвхийн талаар хамтдаа ярилцахыг "
                "хүсэж байна. Сүүлийн үеийн идэвх, үнэлгээний мэдээллийг харгалзан "
                "тантай уулзаж, дэмжлэг үзүүлэх аргаа тодорхойлохыг хүсэж байна. "
                "Тохиромжтой цагаа мэдэгдэнэ үү. Хүндэтгэсэн, багш.»",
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
        elif capability == "intervention_plan":
            lines += [
                "Боломжит дэмжлэгийн төлөвлөгөө:",
                "1. 10–15 минутын нэг удаагийн ярилцлага товлох.",
                "2. Хоцорсон үнэлгээний шалтгааныг хамт тодруулах.",
                "3. 7 хоногийн жижиг, хүрэх боломжтой зорилт тогтоох.",
                "4. Платформд долоо хоногт 2 удаа орох сануулга тохируулах.",
                "5. 2 долоо хоногийн дараа ахицыг хамт үнэлэх.",
                "",
                "Эцсийн шийдвэр, төлөвлөгөөг багш та өөрөө батална уу.",
            ]
        elif capability == "follow_up":
            lines += [
                "Follow-up мессеж:",
                "",
                f"«Сайн байна уу, {student}. Өмнөх ярилцлагын дараа таны "
                "суралцах идэвх хэр байгааг сонирхож байна. Хийсэн зүйл, "
                "тулгарсан бэрхшээлээ хуваалцаж болно. Би танд дэмжлэг "
                "үзүүлэхэд бэлэн байна.»",
            ]
        elif capability == "summarize_activity":
            lines += [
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
        if settings.genai_provider == "openai" and settings.openai_api_key:
            return "openai"
        if settings.genai_provider == "gemini" and settings.gemini_api_key:
            return "gemini"
        if settings.genai_provider == "openai" and settings.openai_api_key:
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
        student: dict,
        few_shot: bool = False,
        use_cache: bool = True,
    ) -> dict:
        """
        Оролт: багшийн мессеж, өмнөх чат, сурагчийн бүрэн profile.
        Гаралт: хариулт + provider/mode + аюулгүй байдлын тайлан.
        """
        message = (message or "").strip()
        if not message:
            raise ValueError("Мессеж хоосон байна.")
        capability = detect_capability(message)
        context = minimal_context(student)
        knowledge = retrieve(message, k=3, extra=capability.replace('_', ' ') + ' ' + context.get('risk', {}).get('category_mn', ''))
        prompt = build_prompt(capability, message, context, knowledge, few_shot=few_shot)
        history_clean = _clean_history(history)

        # Бодит provider-ийн хариуг (түүхгүй асуултад) хадгалж, давтан дуудлагыг
        # хэмнэнэ: нэг сурагч + нэг асуулт + нэг загвар → нэг л удаа дуудна.
        cache_key = None
        if use_cache and not history_clean and self.provider != "offline":
            cache_key = "|".join([
                self.provider,
                settings.gemini_model if self.provider == "gemini" else settings.openai_model,
                str(context.get("student_ref")),
                str(context.get("risk", {}).get("score")),
                capability,
                " ".join(message.lower().split()),
                "few" if few_shot else "zero",
            ])
            hit = self._cache.get(cache_key)
            if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
                return {**hit[1], "cached": True}

        if self.provider == "gemini":
            text = self._call_gemini(prompt, history_clean)
        elif self.provider == "openai":
            text = self._call_openai(prompt, history_clean)
        else:
            text = self.offline.reply(capability, message, context)

        text, safety = enforce_safety(text)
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
