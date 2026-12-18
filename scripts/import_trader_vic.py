# -*- coding: utf-8 -*-
"""Re-import 专业投机原理 (Trader Vic) from the newly supplied EPUB.

The supplied EPUB TOC only exposes three top-level links (上卷 / 下卷 / 后记),
so chapters are mapped directly to the split HTML documents.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from ebooklib import epub, ITEM_DOCUMENT

from book_library import library_footer_markdown
from epub_utils import (
    extract_epub_images,
    get_doc_html,
    html_to_markdown,
    write_chapter,
)

ROOT = Path(__file__).resolve().parents[1]
BOOK_DIR = ROOT / "books" / "trader-vic"
EPUB_PATH = Path(
    r"C:\Users\网络部\Downloads\专业投机原理_9787111610083\专业投机原理[lunarora.com].epub"
)

TITLE = "专业投机原理"
AUTHOR_LINE = "作者：[维克多·斯波朗迪](https://book.douban.com/subject/26912345/)（Victor Sperandeo）"

# EPUB split document -> (slug, 侧边栏标题)。
# 000 书名页、001 目录、002 题献跳过；004 起为正文。
DOC_PLAN: list[tuple[str, str, str]] = [
    ("index_split_003.html", "foreword", "上卷 卷首语"),
    ("index_split_004.html", "ch01", "第1章 从赌徒到市场宗师：一位专业投机者的历程"),
    ("index_split_005.html", "ch02", "第2章 鳄鱼原则：重点思考的必要性"),
    ("index_split_006.html", "ch03", "第3章 一致性成功的事业经营哲学"),
    ("index_split_007.html", "ch04", "第4章 在混沌的市场中寻找秩序：道氏理论"),
    ("index_split_008.html", "ch05", "第5章 趋势的定义"),
    ("index_split_009.html", "ch06", "第6章 技术分析的优点与缺点"),
    ("index_split_010.html", "ch07", "第7章 创造财富的契机：辨识趋势的改变"),
    ("index_split_011.html", "ch08", "第8章 失败可能来自于分析报告未提供的资料"),
    ("index_split_012.html", "ch09", "第9章 世界真正的运作方式：经济学的基本知识"),
    ("index_split_013.html", "ch10", "第10章 繁荣与衰退：谁拿唧筒？谁拿刺针"),
    ("index_split_014.html", "ch11", "第11章 衡量风险以管理资金"),
    ("index_split_015.html", "ch12", "第12章 让你发生亏损的方法至少有50种"),
    ("index_split_016.html", "part1-conclusion", "第一篇结论：综合整理"),
    ("index_split_017.html", "ch13", "第13章 史波克症候群：理性与情绪之间的战争"),
    ("index_split_018.html", "ch14", "第14章 成功之道"),
    ("index_split_019.html", "ch15", "第15章 改变才能坚持"),
    ("index_split_020.html", "ch16", "第16章 克服谬误的自尊"),
    ("index_split_021.html", "ch17", "第17章 追寻个人的自由"),
    ("index_split_022.html", "afterword-vol2", "下卷 卷首语"),
    ("index_split_023.html", "ch18", "第18章 健全投资哲学的基本原则"),
    ("index_split_024.html", "ch19", "第19章 市场预测的经济原则"),
    ("index_split_025.html", "ch20", "第20章 货币、信用与经济循环"),
    ("index_split_026.html", "ch21", "第21章 政治对经济循环的影响"),
    ("index_split_027.html", "ch22", "第22章 20世纪90年代的展望：总体基本面分析的经济预测"),
    ("index_split_028.html", "ch23", "第23章 美元的历史走势与未来发展"),
    ("index_split_029.html", "ch24", "第24章 波动程度、交易机会以及GNP的增长"),
    ("index_split_030.html", "ch25", "第25章 股票市场是一项经济预测指标：历史的启示"),
    ("index_split_031.html", "ch26", "第26章 风险——回报分析的技术性基础"),
    ("index_split_032.html", "ch27", "第27章 市场分析的技术性原则"),
    ("index_split_033.html", "ch28", "第28章 技术分析原则的运用"),
    ("index_split_034.html", "ch29", "第29章 期权：三位数回报率的交易工具"),
    ("index_split_035.html", "ch30", "第30章 当日冲销的专业交易方法"),
    ("index_split_036.html", "ch31", "第31章 交易者的特质与个性"),
    ("index_split_037.html", "epilogue", "后记 财富的道德观"),
]


def wipe_docs() -> None:
    docs_dir = BOOK_DIR / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    for p in docs_dir.glob("*.md"):
        p.unlink()
    images_dir = docs_dir / "images"
    if images_dir.is_dir():
        shutil.rmtree(images_dir)


def strip_duplicate_heading(md_body: str, title: str) -> str:
    """Drop the body's repeated plain-text title that duplicates the H1."""
    lines = md_body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    skipped = False
    for line in lines:
        if not skipped and line.strip() == title:
            skipped = True
            continue
        out.append(line)
    return "\n".join(out).rstrip() + "\n"


def write_sidebar(entries: list[tuple[str, str]]) -> None:
    lines = [
        f"# [{TITLE}]()",
        "",
        AUTHOR_LINE,
        "",
        "## 目录",
        "1. [简介](#README)",
    ]
    for title, slug in entries:
        lines.append(f"1. [{title}](#docs/{slug})")
    lines.append(library_footer_markdown())
    (BOOK_DIR / "sidebar.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    if not EPUB_PATH.is_file():
        raise SystemExit(f"未找到 EPUB：{EPUB_PATH}")

    book = epub.read_epub(str(EPUB_PATH))
    available = {
        it.get_name(): it
        for it in book.get_items()
        if it.get_type() == ITEM_DOCUMENT
    }

    wipe_docs()
    image_map = extract_epub_images(book, BOOK_DIR / "docs" / "images")

    entries: list[tuple[str, str]] = []
    for href, slug, title in DOC_PLAN:
        if href not in available:
            print("SKIP 缺失文档:", href)
            continue
        html = available[href].get_content().decode("utf-8", errors="replace")
        md = html_to_markdown(html, doc_href=href, image_map=image_map)
        md = strip_duplicate_heading(md, title)
        if len(md.strip()) < 30:
            print(f"SKIP 内容过短: {slug} ({title})")
            continue
        write_chapter(BOOK_DIR / "docs" / f"{slug}.md", title, md)
        entries.append((title, slug))
        print(f"{slug}.md  {title}  chars={len(md)}")

    write_sidebar(entries)
    print(f"\n章节数: {len(entries)}  图片: {len(image_map)}")
    print("书籍目录:", BOOK_DIR)


if __name__ == "__main__":
    main()
