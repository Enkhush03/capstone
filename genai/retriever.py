"""
EarlySense — мэдлэгийн сангийн (RAG) энгийн retriever.

genai/knowledge/*.md файлуудыг догол мөрөөр хувааж, түлхүүр үгийн
давхцлаар (префикс тулгалттай) эрэмбэлж, хамгийн ойр хэсгүүдийг буцаана.
Гадны сан, embedding шаардахгүй тул offline орчинд ажиллана.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"
_STOP = {"бол", "нь", "ба", "бас", "энэ", "тэр", "уу", "юу", "вэ", "байна", "гэж", "болон", "дээр", "аа"}


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[а-яөүёa-z0-9]+", text.lower())
    return [w[:5] for w in words if len(w) > 2 and w not in _STOP]


@lru_cache(maxsize=1)
def _load() -> list[dict]:
    chunks = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
        for para in [p.strip() for p in text.split("\n") if p.strip() and not p.startswith("#")]:
            chunks.append({"source": path.name, "title": title, "text": para, "tokens": set(_tokens(para + " " + title))})
    return chunks


def retrieve(query: str, k: int = 3, extra: str = "") -> list[dict]:
    """Асуулт (+ чадамжийн нэмэлт түлхүүр)-тэй хамгийн ойр k хэсгийг буцаана."""
    q = set(_tokens(query + " " + extra))
    scored = []
    for chunk in _load():
        score = len(q & chunk["tokens"])
        if score:
            scored.append((score, chunk))
    scored.sort(key=lambda x: -x[0])
    return [{"source": c["source"], "title": c["title"], "text": c["text"]} for _, c in scored[:k]]
