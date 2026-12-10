# -*- coding: utf-8 -*-
"""Remove consecutive duplicate image lines in books/*/docs/*.md"""

from pathlib import Path

from epub_utils import dedupe_consecutive_image_blocks

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    changed = 0
    for md_path in (ROOT / "books").glob("*/docs/**/*.md"):
        text = md_path.read_text(encoding="utf-8")
        cleaned = dedupe_consecutive_image_blocks(text)
        if cleaned != text:
            md_path.write_text(cleaned, encoding="utf-8")
            changed += 1
            print("deduped", md_path.relative_to(ROOT))
    print(f"Done. {changed} file(s) updated.")


if __name__ == "__main__":
    main()