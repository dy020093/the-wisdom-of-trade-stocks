# -*- coding: utf-8 -*-
"""Import 日本蜡烛图技术新解 EPUB into a Ditto book shell."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from ebooklib import epub

from book_library import library_footer_markdown
from epub_utils import (
    extract_epub_images,
    get_doc_html,
    html_to_markdown,
    write_chapter,
)
from scaffold_book import scaffold

ROOT = Path(__file__).resolve().parents[1]
EPUB_PATH = Path(r"C:\Users\网络部\Downloads\蜡烛图技术\蜡烛图技术.epub")
BOOK_DIR = ROOT / "books" / "beyond-candlesticks"

TITLE = "日本蜡烛图技术新解"
AUTHOR_LINE = "作者：[史蒂夫·尼森](https://book.douban.com/subject/6801745/)（Steve Nison）｜译者：梁超群、陈辉"
NOSCRIPT = (
    "史蒂夫·尼森继《日本蜡烛图技术》之后的进阶之作，"
    "系统讲解蜡烛图单线形态、组合形态、与市场整体技术面的结合，"
    "以及差异指数、三线反向突破图、砖形图与钥匙图等日本新价图技术。"
)
README = """# 日本蜡烛图技术新解

## 内容简介

《日本蜡烛图技术新解》（*Beyond Candlesticks*）是"蜡烛图之父"史蒂夫·尼森在《日本蜡烛图技术》之后的进阶之作。

上篇聚焦蜡烛图本身：蜡烛图的结构与实体、上下影线，单根与双根、三根以上蜡烛线构成的组合形态，"窗口"（跳空）的威力，以及蜡烛图如何与趋势线、支撑阻力、风险收益权衡和市场整体技术面结合使用——尼森反复强调，任何蜡烛图信号都必须放回此前的市场技术形态这个大背景中观察。

下篇转向日本的其他价图工具：差异指数与偏离指数（对西方双移动均线体系的日本改良）、三线反向突破图、砖形图（也称乃日图、拖曳图）与钥匙图（百分比钥匙图，也称钩型图、增量图），各章配有练习题，帮助读者亲手画图、巩固判断。

## 作者简介

史蒂夫·尼森（Steve Nison），注册市场技术分析师（CMT），尼森研究国际公司创始人、总裁。他在 1990 年把古老的日本蜡烛图技术系统引入西方投资界，被誉为"现代蜡烛图技术之父"。本书由梁超群、陈辉翻译，机械工业出版社出版。

## 阅读说明

内容取自用户提供的 EPUB（华章经典·金融投资版），共 **上篇 4 章 + 下篇 4 章**，含致谢、作者简介、结论与术语解释。原书图表已一并导出至 `docs/images/`。
"""

CHAPTERS: list[tuple[str, str, list[str]]] = [
    ("preface", "致谢", ["index_split_002.html"]),
    ("author", "作者简介", ["index_split_003.html"]),
    ("part-one-intro", "上篇 蜡烛图 · 引言", ["index_split_004.html", "index_split_005.html"]),
    ("ch01", "第1章 概述", ["index_split_006.html"]),
    ("ch02", "第2章 基本知识", ["index_split_007.html", "index_split_008.html", "index_split_009.html", "index_split_010.html"]),
    ("ch03", "第3章 蜡烛图组合形态", ["index_split_011.html", "index_split_012.html", "index_split_013.html", "index_split_014.html", "index_split_015.html"]),
    ("ch04", "第4章 蜡烛图与市场的整体技术面", ["index_split_016.html", "index_split_017.html", "index_split_018.html", "index_split_019.html", "index_split_020.html"]),
    ("part-two-intro", "下篇 差异指数与新价图 · 引言", ["index_split_021.html", "index_split_022.html"]),
    ("ch05", "第5章 日本人如何使用移动平均线", ["index_split_023.html", "index_split_024.html", "index_split_025.html"]),
    ("ch06", "第6章 三线反向突破图", ["index_split_026.html", "index_split_027.html", "index_split_028.html"]),
    ("ch07", "第7章 砖形图", ["index_split_029.html", "index_split_030.html", "index_split_031.html"]),
    ("ch08", "第8章 钥匙图", ["index_split_032.html", "index_split_033.html", "index_split_034.html", "index_split_035.html"]),
    ("conclusion", "结论", ["index_split_036.html"]),
    ("glossary", "术语解释", ["index_split_037.html"]),
]


def strip_leading_h1(md: str) -> str:
    lines = md.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].lstrip().startswith("#"):
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    return "\n".join(lines)


def drop_repeated_title(md: str, title: str) -> str:
    """去掉正文开头与 H1 重复的纯文本章名（EPUB 里常以普通段落出现）。"""
    keys = {re.sub(r"[\s\u3000·]+", "", title)}
    if "章" in title:
        keys.add(re.sub(r"[\s\u3000]+", "", title.split("章", 1)[1]))
    if "·" in title:
        keys.add(re.sub(r"[\s\u3000]+", "", title.split("·", 1)[0]))
    lines = md.split("\n")
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or lines[i].lstrip().startswith("#"):
        return md
    if re.sub(r"[\s\u3000]+", "", lines[i].strip()) in keys:
        lines.pop(i)
        while lines and not lines[0].strip():
            lines.pop(0)
    return "\n".join(lines)


def main() -> None:
    if not EPUB_PATH.is_file():
        raise SystemExit(f"EPUB not found: {EPUB_PATH}")

    book = epub.read_epub(str(EPUB_PATH))
    docs_dir = BOOK_DIR / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    image_map = extract_epub_images(book, docs_dir / "images")

    entries: list[tuple[str, str]] = []
    for slug, title, hrefs in CHAPTERS:
        blocks = []
        for href in hrefs:
            md = html_to_markdown(get_doc_html(book, href), doc_href=href, image_map=image_map)
            md = strip_leading_h1(md).strip()
            if md:
                blocks.append(md)
        body = drop_repeated_title("\n\n".join(blocks), title)
        if not body.strip():
            print("SKIP empty:", slug)
            continue
        write_chapter(docs_dir / f"{slug}.md", title, body)
        entries.append((slug, title))
        print(f"{slug}.md  chars={len(body)}  <- {len(hrefs)} file(s)")

    lines = [
        f"# [{TITLE}]()",
        "",
        AUTHOR_LINE,
        "",
        "## 目录",
        "1. [简介](#README)",
    ]
    for slug, title in entries:
        lines.append(f"1. [{title}](#docs/{slug})")
    lines.append(library_footer_markdown())
    (BOOK_DIR / "sidebar.md").write_text("\n".join(lines), encoding="utf-8")

    scaffold(
        BOOK_DIR,
        title=TITLE,
        slug="beyond-candlesticks",
        readme=README,
        noscript=NOSCRIPT,
    )
    print(f"\nchapters: {len(entries)}  images: {len(image_map)}")
    print("book dir:", BOOK_DIR)


if __name__ == "__main__":
    main()
