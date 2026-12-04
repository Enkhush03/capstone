"""
EarlySense — frontend болон баримт бичгийн холбоосын шалгагч.

1. HTML файлууд дахь `<script src>`, `<link href>`, `<img src>` locals.
2. Markdown файлууд дахь `[текст](зам)` locals.

Ажиллуулах:
    python scripts/check_links.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"

HTML_PATTERN = re.compile(r'(?:src|href)="([^"#]+)"')
MD_PATTERN = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SKIP_PREFIXES = (
    "http://", "https://", "mailto:", "tel:", "data:", "/api", "javascript:", "#",
)


def _exists(base: Path, raw: str) -> bool:
    """Холбоосын зам байгаа эсэхийг шалгана (query/fragment-ийг хасна)."""
    path_part = raw.split("?", 1)[0].split("#", 1)[0].strip()
    if not path_part:
        return True
    if path_part.startswith("/"):
        target = PUBLIC / path_part.lstrip("/")
    else:
        target = base / path_part
    return target.exists()


def check_html() -> list[tuple[str, str]]:
    missing: list[tuple[str, str]] = []
    for html in sorted(PUBLIC.glob("*.html")) + sorted(PUBLIC.glob("pages/*.html")):
        text = html.read_text(encoding="utf-8")
        for raw in HTML_PATTERN.findall(text):
            if raw.startswith(SKIP_PREFIXES):
                continue
            if not _exists(html.parent, raw):
                missing.append((str(html.relative_to(ROOT)), raw))
    return missing


def check_markdown() -> list[tuple[str, str]]:
    missing: list[tuple[str, str]] = []
    files = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    for md in files:
        if not md.exists():
            continue
        text = md.read_text(encoding="utf-8")
        for raw in MD_PATTERN.findall(text):
            if raw.startswith(SKIP_PREFIXES):
                continue
            if not _exists(md.parent, raw):
                missing.append((str(md.relative_to(ROOT)), raw))
    return missing


def main() -> int:
    missing = check_html() + check_markdown()
    if missing:
        print("Эвдэрсэн холбоос олдлоо:")
        for source, link in missing:
            print(f"  - {source} -> {link}")
        return 1

    html_count = len(list(PUBLIC.glob("*.html"))) + len(list(PUBLIC.glob("pages/*.html")))
    md_count = 1 + len(list((ROOT / "docs").glob("*.md")))
    print(f"OK — {html_count} HTML, {md_count} Markdown файлын бүх локал холбоос хүчинтэй.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
