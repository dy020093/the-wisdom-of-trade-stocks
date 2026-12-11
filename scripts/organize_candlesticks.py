# -*- coding: utf-8 -*-
"""Promote section titles in 日本蜡烛图技术新解 and separate captions / notes.

Reads heading classes from the source EPUB (calibre1 = section, calibre2 = subsection)
and rewrites the already imported Markdown. Does not rebuild chapter bodies.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

from bs4 import BeautifulSoup

from epub_utils import dedupe_consecutive_image_blocks
from import_candlesticks import CHAPTERS, EPUB_PATH

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "books" / "beyond-candlesticks" / "docs"

CAPTION_RE = re.compile(r"^图[\s\u3000]*\d")
FOOTNOTE_RE = re.compile(r"^\[\d+\]")
GLOSSARY_TERM_RE = re.compile(r"^((?:“[^”]{1,80}”|[^：\n]{1,40}))：(.*)$")
NUM_ITEM_RE = re.compile(r"^(\d+)\.(\S.*)$")
LIST_ITEM_RE = re.compile(r"^\d+\. ")


def norm(text: str) -> str:
    text = text.replace("\u3000", "").replace("\xa0", "").replace("\u200b", "")
    return re.sub(r"\s+", "", text)


def heading_level(p) -> int | None:
    classes: set[str] = set()
    for sp in p.find_all("span"):
        classes.update(sp.get("class") or [])
    if "calibre4" in classes:
        return 1
    if "calibre1" in classes:
        return 2
    if "calibre2" in classes:
        return 3
    return None


def load_headings() -> dict[str, list[tuple[str, int]]]:
    if not EPUB_PATH.is_file():
        raise SystemExit(f"EPUB not found: {EPUB_PATH}")
    z = zipfile.ZipFile(EPUB_PATH)
    by_slug: dict[str, list[tuple[str, int]]] = {}
    for slug, _title, hrefs in CHAPTERS:
        found: list[tuple[str, int]] = []
        for href in hrefs:
            html = z.read(href).decode("utf-8", errors="replace")
            soup = BeautifulSoup(html, "html.parser")
            for p in soup.find_all("p"):
                level = heading_level(p)
                if not level:
                    continue
                text = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).replace("\u3000", " ")
                text = re.sub(r" +", " ", text).strip()
                if text:
                    found.append((text, level))
        by_slug[slug] = found
    return by_slug


def apply_headings(text: str, headings: list[tuple[str, int]]) -> tuple[str, int, list[str]]:
    lines = text.split("\n")
    h1 = ""
    for line in lines:
        if line.startswith("# "):
            h1 = norm(line[2:])
            break
    pending = [(title, level) for title, level in headings if not (level == 1 or norm(title) == h1)]
    used = 0
    idx = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith(("!", ">", "*")):
            continue
        if idx >= len(pending):
            break
        title, level = pending[idx]
        if stripped.startswith("#"):
            body = stripped.lstrip("#").strip()
            if norm(body) == norm(title):
                used += 1
                idx += 1
            continue
        if norm(stripped) != norm(title):
            continue
        lines[i] = f"{'#' * level} {stripped}"
        used += 1
        idx += 1
    missed = [title for title, _level in pending[idx:]]
    return "\n".join(lines), used, missed


def polish(text: str, *, glossary: bool) -> str:
    lines = text.split("\n")
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if CAPTION_RE.match(stripped) and not stripped.startswith("*"):
            caption = re.sub(r"\s+", " ", stripped.replace("\u3000", " ")).strip()
            out.append(f"*{caption}*")
            continue
        if FOOTNOTE_RE.match(stripped) and not stripped.startswith(">"):
            out.append("> " + stripped)
            continue
        if glossary and not stripped.startswith(("*", ">", "#", "!", "[")):
            m = GLOSSARY_TERM_RE.match(stripped)
            if m and not m.group(1).startswith("**"):
                out.append(f"**{m.group(1).strip()}**：{m.group(2).strip()}")
                continue
        if NUM_ITEM_RE.match(stripped):
            m = NUM_ITEM_RE.match(stripped)
            out.append(f"{m.group(1)}. {m.group(2)}")
            continue
        out.append(line)
    return dedupe_consecutive_image_blocks(tighten_lists("\n".join(out)))


def tighten_lists(text: str) -> str:
    """Join numbered steps that were split by blank lines."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == "" and out and LIST_ITEM_RE.match(out[-1]):
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            if j < len(lines) and LIST_ITEM_RE.match(lines[j]):
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def main() -> None:
    headings = load_headings()
    total_used = 0
    for slug, _title, _hrefs in CHAPTERS:
        path = DOCS / f"{slug}.md"
        original = path.read_text(encoding="utf-8")
        updated, used, missed = apply_headings(original, headings[slug])
        updated = polish(updated, glossary=(slug == "glossary"))
        if updated != original:
            path.write_text(updated, encoding="utf-8")
        total_used += used
        status = f"{slug}: headings {used}/{len(headings[slug])}"
        if missed:
            status += "  MISSING " + " | ".join(missed)
        print(status)
    print(f"promoted {total_used} headings")


if __name__ == "__main__":
    main()
