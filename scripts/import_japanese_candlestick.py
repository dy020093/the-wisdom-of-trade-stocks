# -*- coding: utf-8 -*-
"""Import 《日本蜡烛图技术（第2版）》 EPUB into a Ditto book shell.

用法：
    python scripts/import_japanese_candlestick.py
依赖：ebooklib、beautifulsoup4
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

from ebooklib import epub

from book_library import library_footer_markdown
from epub_utils import (
    extract_epub_images,
    get_doc_html,
    html_to_markdown,
)
from scaffold_book import scaffold

ROOT = Path(__file__).resolve().parents[1]
EPUB_DIR = Path(
    r"C:\Users\86130\Downloads\10002636\日本蜡烛图技术（第2版）：古老东方投资术的现代指南"
)
SLUG = "japanese-candlestick-techniques"
BOOK_DIR = ROOT / "books" / SLUG

TITLE = "日本蜡烛图技术（第2版）"
AUTHOR_LINE = (
    "作者：史蒂夫·尼森（Steve Nison）｜译者：丁圣元｜湖南文艺出版社 · 2020"
)
NOSCRIPT = (
    "“蜡烛图之父”史蒂夫·尼森的技术分析经典，"
    "由丁圣元翻译：从蜡烛图的画法、反转与持续形态，"
    "到与趋势线、移动平均线、摆动指数、交易量的相互验证。"
)
README = """# 日本蜡烛图技术（第2版）

![封面](docs/images/cover.jpg)

## 内容简介

史蒂夫·尼森（Steve Nison）是把日本蜡烛图技术系统引入西方投资界的第一人，本书即其奠基之作的全新修订版（*Japanese Candlestick Charting Techniques*, 2nd Edition），由丁圣元翻译。

全书分两部分。**第一部分 基本知识**：从蜡烛图的绘制方法讲起，逐一拆解反转形态（伞形线、吞没形态、乌云盖顶、刺透、启明星与黄昏星、流星与倒锤子、孕线、平头、捉腰带线、三只乌鸦、白色三兵、三山三川、反击线、圆形顶底、塔形顶底）、持续形态（窗口、并列阴阳线、上升三法与下降三法、分手线）以及十字线家族的种种变体，并以“蜡烛图技术汇总”收束。

**第二部分 多技术方法共同参照原则**：把蜡烛图信号放回更大的技术背景中，与信号汇聚、趋势线与突破、百分比回撤、移动平均线、摆动指数（RSI、随机指数、MACD 等）、交易量相互验证，最后讨论如何用蜡烛图测算价格目标。

## 作者简介

史蒂夫·尼森，注册市场技术分析师（CMT），尼森研究国际公司创始人。1990 年起在西方推广蜡烛图技术，被誉为“现代蜡烛图技术之父”。本书译者丁圣元，是国内知名的金融翻译家。

## 阅读说明

内容取自 EPUB 版本，共 **17 章 + 前言、译者序、结语、两份术语表**；原书图表已一并导出至 `docs/images/`（术语表 A 含大量形态示意图）。如需重新导入，运行 `python scripts/import_japanese_candlestick.py`。
"""

CHAPTERS: list[tuple[str, str, list[str]]] = [
    ("preface", "前言 “咬人的狗不叫唤”", ["Text/part0003.xhtml"]),
    ("translator-preface", "译者序 东、西方技术分析的融合", ["Text/part0004.xhtml"]),
    ("about-book", "关于本书 “要知山下路，须问过来人”", ["Text/part0005.xhtml"]),
    (
        "ch01",
        "第一章 引论",
        [
            f"Text/part{i:04d}.xhtml"
            for i in range(6, 14)
        ],
    ),
    ("ch02", "第二章 历史背景", ["Text/part0014.xhtml"]),
    ("part-one", "第一部分 基本知识", ["Text/part0015.xhtml"]),
    ("ch03", "第三章 蜡烛图的绘制方法", ["Text/part0016.xhtml", "Text/part0017.xhtml"]),
    (
        "ch04",
        "第四章 反转形态",
        [f"Text/part{i:04d}.xhtml" for i in range(18, 23)],
    ),
    (
        "ch05",
        "第五章 星线",
        [f"Text/part{i:04d}.xhtml" for i in range(23, 28)],
    ),
    (
        "ch06",
        "第六章 其他反转形态",
        [f"Text/part{i:04d}.xhtml" for i in range(28, 39)],
    ),
    (
        "ch07",
        "第七章 持续形态",
        [f"Text/part{i:04d}.xhtml" for i in range(39, 44)],
    ),
    (
        "ch08",
        "第八章 神奇的十字线",
        [f"Text/part{i:04d}.xhtml" for i in range(44, 48)],
    ),
    ("ch09", "第九章 蜡烛图技术汇总", ["Text/part0048.xhtml"]),
    ("part-two", "第二部分 多技术方法共同参照原则", ["Text/part0049.xhtml"]),
    ("ch10", "第十章 蜡烛图信号的汇聚", ["Text/part0050.xhtml"]),
    (
        "ch11",
        "第十一章 蜡烛图与趋势线",
        [f"Text/part{i:04d}.xhtml" for i in range(51, 54)],
    ),
    ("ch12", "第十二章 蜡烛图与百分比回撤水平", ["Text/part0054.xhtml"]),
    (
        "ch13",
        "第十三章 蜡烛图与移动平均线",
        [f"Text/part{i:04d}.xhtml" for i in range(55, 60)],
    ),
    (
        "ch14",
        "第十四章 蜡烛图与摆动指数",
        [f"Text/part{i:04d}.xhtml" for i in range(60, 65)],
    ),
    ("ch15", "第十五章 蜡烛图与交易量", ["Text/part0065.xhtml"]),
    (
        "ch16",
        "第十六章 测算价格目标",
        [f"Text/part{i:04d}.xhtml" for i in range(66, 69)],
    ),
    ("ch17", "第十七章 东西方技术珠联璧合", ["Text/part0069.xhtml"]),
    ("conclusion", "结语 “不积跬步，无以至千里”", ["Text/part0070.xhtml"]),
    ("acknowledgments", "致谢 “滴水之恩，当涌泉相报”", ["Text/part0071.xhtml"]),
    ("glossary-a", "术语表A 蜡烛图技术术语及示意图小词典", ["Text/part0072.xhtml"]),
    ("glossary-b", "术语表B 西方技术分析术语", ["Text/part0073.xhtml"]),
    ("bibliography", "参考书目", ["Text/part0074.xhtml"]),
    ("about-candlecharts", "关于 Candlecharts.com", ["Text/part0075.xhtml"]),
]


def find_epub(directory: Path) -> Path:
    files = sorted(directory.glob("*.epub"))
    if not files:
        raise SystemExit(f"No EPUB found in {directory}")
    return files[0]


def strip_leading_heading(md: str) -> str:
    """去掉正文开头的重复标题行（章节名已由 write_chapter 统一写入）。"""
    lines = md.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].lstrip().startswith("#"):
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    return "\n".join(lines)


def shift_headings(md: str) -> str:
    """把 EPUB 的 h3/h4 章节小节标题上调一级，与其他书的层级保持一致。"""
    out = []
    for line in md.split("\n"):
        m = re.match(r"^(#{3,6})\s+(.*)$", line)
        if m:
            out.append("#" * (len(m.group(1)) - 1) + " " + m.group(2))
        else:
            out.append(line)
    return "\n".join(out)


def write_chapter(path: Path, title: str, body: str) -> None:
    body = body.strip()
    if not body:
        raise ValueError("empty chapter: " + title)
    path.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")


def main() -> None:
    epub_path = find_epub(EPUB_DIR)
    book = epub.read_epub(str(epub_path))

    docs_dir = BOOK_DIR / "docs"
    if docs_dir.is_dir():
        shutil.rmtree(docs_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)

    image_map = extract_epub_images(book, docs_dir / "images")
    print(f"images: {len(image_map)}")

    entries: list[tuple[str, str]] = []
    for slug, title, hrefs in CHAPTERS:
        blocks: list[str] = []
        for idx, href in enumerate(hrefs):
            try:
                html = get_doc_html(book, href)
            except KeyError:
                print("  ! missing", href)
                continue
            md = html_to_markdown(html, doc_href=href, image_map=image_map)
            if idx == 0:
                # 章首文件的开头大标题由 write_chapter 统一写入，避免重复
                md = strip_leading_heading(md)
            md = md.strip()
            if md:
                blocks.append(md)
        body = shift_headings("\n\n".join(blocks)).strip()
        if not body:
            print("  ! empty", slug)
            continue
        write_chapter(docs_dir / f"{slug}.md", title, body)
        entries.append((slug, title))
        imgs = body.count("\n![")
        print(f"  {slug}.md chars={len(body):6d} imgs~{imgs:3d} <- {len(hrefs)} file(s)")

    # 封面
    cover_src = EPUB_DIR / "日本蜡烛图技术.jpeg"
    if cover_src.is_file():
        shutil.copyfile(cover_src, docs_dir / "images" / "cover.jpg")
        print("cover: copied")

    # 侧边栏
    lines = [f"# [{TITLE}]()", "", AUTHOR_LINE, "", "## 目录", "1. [简介](#README)"]
    for slug, title in entries:
        lines.append(f"1. [{title}](#docs/{slug})")
    lines.append(library_footer_markdown())
    (BOOK_DIR / "sidebar.md").write_text("\n".join(lines), encoding="utf-8")

    # 阅读页骨架
    scaffold(
        BOOK_DIR,
        title=TITLE,
        slug=SLUG,
        readme=README,
        noscript=NOSCRIPT,
    )

    print(f"\nchapters: {len(entries)}  book dir: {BOOK_DIR}")


if __name__ == "__main__":
    main()
