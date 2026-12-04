# -*- coding: utf-8 -*-
"""Import three EPUBs from Downloads into books/*/docs and regenerate sidebars."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from ebooklib import epub

from epub_utils import (
    clean_title,
    extract_epub_images,
    flatten_links,
    get_doc_html,
    html_to_markdown,
    merge_hrefs,
    write_chapter,
)

ROOT = Path(__file__).resolve().parents[1]

SKIP_TITLE = re.compile(
    r"^(书名页|封面页?|版权页?|内容简介|内容提要|目\s*录|目录)$"
)
SKIP_MIN_CHARS = 80

LIBRARY_FOOTER = """
## 书库
- [炒股的智慧](/)
- [笑傲股市](/books/how-to-make-money-in-stocks/)
- [股票魔法师](/books/stock-market-wizard/)
- [股票大作手回忆录](/books/reminiscences-of-a-stock-operator/)

## 其他
- [源码](https://github.com/codeyu/the-wisdom-of-trade-stocks)
- [反馈意见](https://github.com/codeyu/the-wisdom-of-trade-stocks/issues)
"""


def find_epub(directory: Path) -> Path:
    files = sorted(directory.glob("*.epub"))
    if not files:
        raise FileNotFoundError(f"No EPUB in {directory}")
    return files[0]


def slug_from_href(href_base: str) -> str:
    name = href_base.rsplit("/", 1)[-1]
    return re.sub(r"\.(html|xhtml|htm)$", "", name, flags=re.I)


def should_skip(title: str, char_count: int) -> bool:
    t = clean_title(title)
    if SKIP_TITLE.match(t):
        return True
    if char_count < SKIP_MIN_CHARS and t in {"一", "二", "三", "四", "五", "六", "七", "八", "九"}:
        return True
    return False


def wipe_docs(docs_dir: Path) -> None:
    docs_dir.mkdir(parents=True, exist_ok=True)
    for p in docs_dir.glob("*.md"):
        p.unlink()
    images_dir = docs_dir / "images"
    if images_dir.is_dir():
        shutil.rmtree(images_dir)


def write_sidebar(path: Path, book_title: str, author_line: str, entries: list[tuple[str, str]]) -> None:
    lines = [
        f"# [{book_title}]()",
        "",
        author_line,
        "",
        "## 目录",
        "1. [简介](#README)",
    ]
    for title, slug in entries:
        lines.append(f"1. [{title}](#docs/{slug})")
    lines.append("")
    lines.append(LIBRARY_FOOTER.strip())
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def import_entries(
    book: epub.EpubBook,
    merged: list[dict],
    docs_dir: Path,
    slug_plan: list[str | None],
    image_map: dict[str, str],
    *,
    merge_slugs: dict[str, list[int]] | None = None,
) -> list[tuple[str, str]]:
    """Return (title, slug) for sidebar."""
    merge_slugs = merge_slugs or {}
    merge_into: dict[int, str] = {}
    for target_slug, indices in merge_slugs.items():
        for i in indices:
            merge_into[i] = target_slug

    bodies: dict[str, list[str]] = {}
    titles: dict[str, str] = {}
    sidebar: list[tuple[str, str]] = []

    for idx, entry in enumerate(merged):
        slug = slug_plan[idx] if idx < len(slug_plan) else None
        if slug is None:
            continue

        href = entry["href_base"]
        md = html_to_markdown(get_doc_html(book, href), doc_href=href, image_map=image_map)
        title = clean_title(entry["title"])
        if should_skip(title, len(md)):
            continue

        target = merge_into.get(idx, slug)
        if target not in bodies:
            bodies[target] = []
            titles[target] = title
        bodies[target].append(md)
        if target not in [s for _, s in sidebar]:
            sidebar.append((titles[target], target))

    for slug, parts in bodies.items():
        combined = "\n\n".join(p.strip() for p in parts if p.strip())
        write_chapter(docs_dir / f"{slug}.md", titles[slug], combined)

    return sidebar


def import_hmis() -> None:
    epub_dir = Path(r"c:\Users\网络部\Downloads\30-笑傲股市（原书第四版）")
    book_dir = ROOT / "books" / "how-to-make-money-in-stocks"
    docs_dir = book_dir / "docs"
    epub_path = find_epub(epub_dir)
    book = epub.read_epub(str(epub_path))
    merged = merge_hrefs(flatten_links(book.toc))

    slugs = [
        "translator-preface",
        "part1-introduction",
        "ch01-stock-selection-secrets",
        "ch02-chart-reading",
        "ch03-c-current-quarter-earnings",
        "ch04-a-annual-earnings-growth",
        "ch05-n-new-products-new-highs",
        "ch06-s-supply-and-demand",
        "ch07-l-leaders-vs-laggards",
        "ch08-i-institutional-sponsorship",
        "ch09-m-market-direction",
        "ch10-selling-stop-losses",
        "ch11-selling-take-profits",
        "ch12-portfolio-management",
        "ch13-investor-mistakes",
        "success-stories",
        "ch15-winning-industries",
        "ch16-using-investors-business-daily",
        "ch17-acting-on-market-changes",
        "ch18-mutual-funds",
        "ch19-professional-money-management",
        "success-stories",
        "ch20-important-guidelines",
    ]
    if len(slugs) != len(merged):
        raise SystemExit(f"笑傲股市: expected {len(slugs)} parts, EPUB has {len(merged)}")

    wipe_docs(docs_dir)
    image_map = extract_epub_images(book, docs_dir / "images")
    sidebar = import_entries(
        book,
        merged,
        docs_dir,
        slugs,
        image_map,
        merge_slugs={"success-stories": [15, 21]},
    )
    # Fix sidebar title for merged success stories
    sidebar = [
        ("投资领域的成功范例", "success-stories") if s == "success-stories" else (t, s)
        for t, s in sidebar
    ]
    seen = set()
    deduped = []
    for t, s in sidebar:
        if s in seen:
            continue
        seen.add(s)
        deduped.append((t, s))

    write_sidebar(
        book_dir / "sidebar.md",
        "笑傲股市",
        "作者：[威廉·欧奈尔](https://book.douban.com/subject/30289854/)",
        deduped,
    )
    print(f"笑傲股市: {len(deduped)} sections, {len(image_map)} images from {epub_path.name}")


def import_wizard() -> None:
    epub_dir = Path(r"c:\Users\网络部\Downloads\2353-股票魔法师")
    book_dir = ROOT / "books" / "stock-market-wizard"
    docs_dir = book_dir / "docs"
    epub_path = find_epub(epub_dir)
    book = epub.read_epub(str(epub_path))
    merged = merge_hrefs(flatten_links(book.toc))

    slug_by_index = {
        3: "foreword-recommend",
        4: "translator-preface",
        5: "author-preface",
        7: "ch01-reading-guidelines",
        8: "ch02-what-you-need-to-know",
        9: "ch03-sepa-strategy",
        10: "ch04-value-and-price",
        11: "ch05-trade-with-trends",
        12: "ch06-industry-catalysts",
        13: "ch07-fundamentals",
        14: "ch08-earnings-quality",
        15: "ch09-follow-leaders",
        16: "ch10-million-dollar-charts",
        17: "ch11-beyond-familiar-names",
        18: "ch12-nature-of-risk",
        19: "ch13-managing-risk",
        20: "acknowledgments",
        21: "about-author",
    }
    slugs = [slug_by_index.get(i) for i in range(len(merged))]

    wipe_docs(docs_dir)
    image_map = extract_epub_images(book, docs_dir / "images")
    sidebar = import_entries(book, merged, docs_dir, slugs, image_map)
    write_sidebar(
        book_dir / "sidebar.md",
        "股票魔法师",
        "副标题：纵横天下股市的奥秘\n\n作者：[马克·米勒维尼](https://book.douban.com/subject/36362047/)",
        sidebar,
    )
    print(f"股票魔法师: {len(sidebar)} sections, {len(image_map)} images from {epub_path.name}")


def import_livermore_3248() -> None:
    epub_dir = Path(r"c:\Users\网络部\Downloads\3248-股票大作手回忆录")
    book_dir = ROOT / "books" / "reminiscences-of-a-stock-operator"
    docs_dir = book_dir / "docs"
    epub_path = find_epub(epub_dir)
    book = epub.read_epub(str(epub_path))
    merged = merge_hrefs(flatten_links(book.toc))

    chapter_slugs = [
        "ch01-bucket-shops",
        "ch02-first-new-york-defeat",
        "ch03-fifty-thousand-lost",
        "ch04-healing-home",
        "ch05-third-time-wall-street",
        "ch06-trust-others",
        "ch07-probe-and-scale",
        "ch08-timing",
        "ch09-money-panic-king",
        "ch10-line-of-least-resistance",
        "ch11-cotton-manipulation",
        "ch12-lost-millions",
        "ch13-tricked",
        "ch14-five-years-comeback",
        "ch15-government-intervention",
        "ch16-tips",
        "ch17-professional-training",
        "ch18-history-repeats",
        "ch19-corner-battles",
        "ch20-distribution",
        "ch21-steel-oil",
        "ch22-tipsters",
        "ch23-insiders",
        "ch24-traps-advice",
    ]

    slug_by_index: list[str | None] = [None] * len(merged)
    if len(merged) < 39:
        raise SystemExit(f"回忆录 3248: unexpected TOC size {len(merged)}")

    slug_by_index[12] = "revised-preface"
    for j, slug in enumerate(chapter_slugs):
        slug_by_index[13 + j] = slug
    slug_by_index[37] = "appendix-lifecycle"
    slug_by_index[38] = "appendix-trading-rules"

    wipe_docs(docs_dir)
    image_map = extract_epub_images(book, docs_dir / "images")
    sidebar = import_entries(book, merged, docs_dir, slug_by_index, image_map)
    write_sidebar(
        book_dir / "sidebar.md",
        "股票大作手回忆录",
        "作者：埃德温·勒菲弗 · 原型 [杰西·利弗莫尔](https://book.douban.com/subject/30379291/)",
        sidebar,
    )
    print(f"股票大作手回忆录: {len(sidebar)} sections, {len(image_map)} images from {epub_path.name}")


def main() -> None:
    import_hmis()
    import_wizard()
    import_livermore_3248()
    print("Done.")


if __name__ == "__main__":
    main()
