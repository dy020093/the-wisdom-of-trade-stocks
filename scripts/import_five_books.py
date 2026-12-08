# -*- coding: utf-8 -*-
"""Import five new EPUBs and scaffold book shells."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from ebooklib import epub

from book_library import library_footer_markdown
from epub_utils import (
    clean_title,
    extract_epub_images,
    flatten_links,
    get_doc_html,
    html_to_markdown,
    merge_hrefs,
    write_chapter,
)
from scaffold_book import scaffold

ROOT = Path(__file__).resolve().parents[1]

SKIP_TITLE = re.compile(
    r"^(书名页|封面页?|版权页?|内容简介|内容提要|目\s*录|目录)$"
)
SKIP_MIN_CHARS = 80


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
    lines.append(library_footer_markdown())
    path.write_text("\n".join(lines), encoding="utf-8")


def import_book(
    epub_dir: Path,
    book_dir: Path,
    slug_plan: list[str | None] | None = None,
) -> tuple[int, int]:
    epub_path = find_epub(epub_dir)
    book = epub.read_epub(str(epub_path))
    merged = merge_hrefs(flatten_links(book.toc))
    docs_dir = book_dir / "docs"

    if slug_plan is None:
        slug_plan = [slug_from_href(e["href_base"]) for e in merged]
    elif len(slug_plan) != len(merged):
        raise SystemExit(f"{book_dir.name}: slug plan {len(slug_plan)} != toc {len(merged)}")

    wipe_docs(docs_dir)
    image_map = extract_epub_images(book, docs_dir / "images")

    sidebar: list[tuple[str, str]] = []
    for idx, entry in enumerate(merged):
        slug = slug_plan[idx]
        if slug is None:
            continue
        href = entry["href_base"]
        md = html_to_markdown(get_doc_html(book, href), doc_href=href, image_map=image_map)
        title = clean_title(entry["title"])
        if should_skip(title, len(md)):
            continue
        write_chapter(docs_dir / f"{slug}.md", title, md)
        sidebar.append((title, slug))

    return len(sidebar), len(image_map)


NEW_BOOKS = [
    {
        "slug": "turtle-trading-rules",
        "title": "海龟交易法则",
        "epub_dir": Path(r"c:\Users\网络部\Downloads\1468-海龟交易法则（珍藏版）"),
        "author": "作者：[柯蒂斯·费思](https://book.douban.com/subject/26889132/)（Curtis Faith）",
        "noscript": "柯蒂斯·费思记录传奇海龟实验，讲解趋势跟踪、头寸管理与交易心理。",
        "readme": """# 海龟交易法则

## 内容简介

柯蒂斯·费思（Curtis Faith）以亲历者视角记述理查德·丹尼斯与威廉·埃克哈特的「海龟」实验：如何用一套可复制的趋势跟踪规则，在期货市场中管理流动性、价格、情绪与破产四类风险，并建立完整交易系统。

## 阅读说明

正文与插图来自您提供的 EPUB（珍藏版），使用本站 Ditto 阅读器浏览；重新导入可执行 `py -3 scripts/import_five_books.py`。
""",
    },
    {
        "slug": "graham-security-analysis",
        "title": "格雷厄姆精解证券分析",
        "epub_dir": Path(r"c:\Users\网络部\Downloads\11256-格雷厄姆精解证券分析"),
        "author": "编者：杰森·茨威格、罗德尼·沙利文 · [本杰明·格雷厄姆](https://book.douban.com/subject/26714837/) 文选",
        "noscript": "格雷厄姆经典文章精编，探讨证券分析的方法论与专业性。",
        "slug_plan_override": "graham",
        "readme": """# 格雷厄姆精解证券分析

## 内容简介

本书汇编本杰明·格雷厄姆关于证券分析的多篇重要文章与访谈（1940–1970 年代），由杰森·茨威格、罗德尼·沙利文选编，从分析基础、估值、股东与管理层关系、宏观与货币等角度呈现「价值投资之父」的思想演变。

## 阅读说明

目录按 EPUB 四大部分与各章编排；插图位于 `docs/images/`。
""",
    },
    {
        "slug": "alchemy-of-finance",
        "title": "金融炼金术",
        "epub_dir": Path(r"c:\Users\网络部\Downloads\1382-金融炼金术"),
        "author": "作者：[乔治·索罗斯](https://book.douban.com/subject/26998740/)（George Soros）",
        "noscript": "索罗斯阐述反身性理论及其在金融市场与政策实验中的应用。",
        "readme": """# 金融炼金术

## 内容简介

乔治·索罗斯在本书中提出并运用 **反身性** 理论，分析股票、外汇、信贷周期与国际债务等问题，并以 1985–1987 年量子基金实验日记与 1987 年崩盘反思，探讨市场、管制与全球金融体系。

## 阅读说明

正文对应 EPUB 新版结构（理论、日记与后记章节）。
""",
    },
    {
        "slug": "trader-vic",
        "title": "专业投机原理",
        "epub_dir": Path(r"c:\Users\网络部\Downloads\779-专业投机原理（珍藏版）"),
        "author": "作者：[维克多·斯波朗迪](https://book.douban.com/subject/26912345/)（Victor Sperandeo）",
        "noscript": "维克多·斯波朗迪综合趋势、经济周期与交易心理学，构筑投机框架。",
        "readme": """# 专业投机原理

## 内容简介

维克多·斯波朗迪（Trader Vic）将道氏理论、趋势线与均线、经济周期、基本面与风险管理结合，讨论交易者心理、资本保障与个人哲学，是系统化学习与实战对照的经典著作之一。

## 阅读说明

本 EPUB 目录为珍藏版拆分结构，已按 TOC 逐篇导入正文与插图。
""",
    },
    {
        "slug": "technical-analysis-futures-markets",
        "title": "期货市场技术分析",
        "epub_dir": Path(r"c:\Users\网络部\Downloads\2221-期货市场技术分析"),
        "author": "作者：[约翰·墨菲](https://book.douban.com/subject/26943125/)（John J. Murphy）",
        "noscript": "约翰·墨菲期货市场技术分析经典导读，涵盖图表、形态与交易系统。",
        "readme": """# 期货市场技术分析

## 内容简介

约翰·墨菲《期货市场技术分析》系统介绍道氏理论、图表分析、趋势与形态、成交量与持仓、艾略特波浪、周期分析以及资金管理与交易策略，是期货与衍生品技术分析的奠基之作。

## 阅读说明

当前 EPUB 含 **第 1–16 章** 主体内容（与您提供的文件一致）。若需全书其余章节，请换用完整版 EPUB 后重新运行 `scripts/import_five_books.py`。
""",
        "slug_plan": [f"ch{i + 1:02d}" for i in range(16)],
    },
]


def build_graham_slug_plan() -> list[str | None]:
    plan: list[str | None] = [None] * 34
    plan[1] = "preface-science-or-art"
    plan[3] = "foreword-masters-voice"
    plan[4] = "part-01-foundation"
    for i in range(5, 9):
        plan[i] = f"ch{i - 4:02d}"
    plan[9] = "part-02-professionalism"
    for i in range(10, 18):
        plan[i] = f"ch{i - 5:02d}"
    plan[18] = "part-03-broadening"
    for i in range(19, 25):
        plan[i] = f"ch{i - 6:02d}"
    plan[25] = "part-04-professionals"
    for i in range(26, 32):
        plan[i] = f"ch{i - 7:02d}"
    plan[32] = "notes"
    plan[33] = "translator-afterword"
    return plan


def main() -> None:
    for meta in NEW_BOOKS:
        book_dir = ROOT / "books" / meta["slug"]
        scaffold(
            book_dir,
            title=meta["title"],
            slug=meta["slug"],
            readme=meta["readme"],
            noscript=meta["noscript"],
        )
        slug_plan = meta.get("slug_plan")
        if meta.get("slug_plan_override") == "graham":
            slug_plan = build_graham_slug_plan()
        elif slug_plan is None and meta["slug"] == "turtle-trading-rules":
            slug_plan = [
                "preface",
                "foreword",
                "introduction",
                "liquidity-and-price-risk",
                "emotional-traps",
                "bankruptcy-risk",
                "avoid-outcome-bias",
                "three-elements-of-edge",
                "support-and-resistance",
                "four-risks",
                "keep-it-simple",
                "trend-following-building-blocks",
                "historical-testing",
                "trader-effect",
                "sample-validity",
                "unknowable-future",
                "overcome-ego",
                "your-own-path",
                "complete-trading-system",
                "acknowledgments",
            ]
        elif slug_plan is None and meta["slug"] == "alchemy-of-finance":
            slug_plan = [
                "new-preface",
                "new-foreword",
                "new-introduction",
                "ch01-reflexivity-stocks",
                "ch02-reflexivity-fx",
                "ch03-credit-cycle",
                "ch04-international-debt",
                "ch05-loan-syndicate",
                "ch06-reagan-supercycle",
                "ch07-banking-evolution",
                "ch08-corporate-restructuring",
                "ch09-start-aug-1985",
                "ch10-phase-one-1985",
                "ch11-control-period-1986",
                "ch12-phase-two-1986",
                "ch13-conclusion-nov-1986",
                "ch14-experiment-judgment",
                "ch16-free-markets-regulation",
                "ch17-international-central-bank",
                "ch18-reform-paradox",
                "ch19-crash-1987",
                "epilogue",
            ]

        n_sec, n_img = import_book(meta["epub_dir"], book_dir, slug_plan)
        sidebar_path = book_dir / "sidebar.md"
        # rebuild sidebar from disk order in slug_plan
        from ebooklib import epub as _epub

        epub_path = find_epub(meta["epub_dir"])
        book = _epub.read_epub(str(epub_path))
        merged = merge_hrefs(flatten_links(book.toc))
        entries: list[tuple[str, str]] = []
        for idx, entry in enumerate(merged):
            if not slug_plan or slug_plan[idx] is None:
                continue
            slug = slug_plan[idx]
            if not (book_dir / "docs" / f"{slug}.md").is_file():
                continue
            entries.append((clean_title(entry["title"]), slug))
        write_sidebar(sidebar_path, meta["title"], meta["author"], entries)
        print(f"{meta['title']}: {n_sec} sections, {n_img} images")

    print("Done.")


if __name__ == "__main__":
    main()