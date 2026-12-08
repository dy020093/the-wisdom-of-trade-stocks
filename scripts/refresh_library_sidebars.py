# -*- coding: utf-8 -*-
"""Rewrite ## 书库 footers on root and all book sidebars."""

from pathlib import Path

from book_library import library_footer_markdown

ROOT = Path(__file__).resolve().parents[1]
FOOTER = library_footer_markdown()


def refresh_sidebar(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    marker = "\n## 书库"
    if marker not in text:
        # root may use ## 书库 without leading newline from start
        idx = text.find("## 书库")
        if idx < 0:
            print("skip (no 书库):", path)
            return
        head = text[:idx].rstrip() + "\n"
    else:
        head = text.split(marker)[0].rstrip() + "\n"
    path.write_text(head + FOOTER, encoding="utf-8")
    print("updated", path.relative_to(ROOT))


def main() -> None:
    refresh_sidebar(ROOT / "sidebar.md")
    for book_sidebar in (ROOT / "books").glob("*/sidebar.md"):
        refresh_sidebar(book_sidebar)


if __name__ == "__main__":
    main()