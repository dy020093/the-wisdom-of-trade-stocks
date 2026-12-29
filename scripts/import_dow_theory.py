# -*- coding: utf-8 -*-
"""Import 《道氏理论》 EPUB into a Ditto book shell.

用法：
    python scripts/import_dow_theory.py
依赖：ebooklib、beautifulsoup4
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from bs4 import NavigableString, Tag
from ebooklib import epub, ITEM_DOCUMENT, ITEM_IMAGE

from book_library import library_footer_markdown
from scaffold_book import scaffold

ROOT = Path(__file__).resolve().parents[1]
EPUB_PATH = Path(
    r"D:\Documents\qwen-agent\fNOXiAon2g\default\道氏理论\道氏理论.epub"
)
SLUG = "dow-theory"
BOOK_DIR = ROOT / "books" / SLUG

TITLE = "道氏理论"
AUTHOR_LINE = (
    "作者：罗伯特·雷亚（Robert Rhea）｜译者：何平林、孙哲｜天津社会科学院出版社 · 2012"
)
NOSCRIPT = "罗伯特·雷亚系统阐释道氏理论：三种运动、两种指数相互确认、趋势判断、窄幅横盘与量价关系，并汇编《华尔街日报》《巴伦周刊》历年股市点评。"

README = """# 道氏理论

![封面](docs/images/cover.jpeg)

## 内容简介

本书是罗伯特·雷亚对查尔斯·道与威廉·彼得·汉密尔顿所创道氏理论的系统整理与阐释，是道氏理论的经典读本。全书分上下两篇：**上篇 道氏理论**（第 1–19 章）逐条讲解道氏理论的假设与定理——人为操纵、价格指数反映一切、三种运动（主要运动、次级运动、日间波动）、两种指数必须相互确认、趋势判断、窄幅横盘、量价关系、双重顶与双重底等；**下篇 道氏理论评述**（第 20 章）汇编《华尔街日报》与《巴伦周刊》历年股市点评，用以对照理论在实战中的运用。

## 作者简介

罗伯特·雷亚（Robert Rhea，1887–1939），道氏理论的研究和推广先驱，结合成交量解读平均指数的代表人物。十多年卧病在床期间潜心研究道氏理论，1932 年起为大众解读市场行情、发行《道氏理论评论》。

## 出版信息

- 书名：道氏理论（The Dow Theory）
- 作者：[美] 罗伯特·雷亚 著；何平林、孙哲 译
- 出版社：天津社会科学院出版社，2012 年 1 月第 1 版（全球证券投资经典译丛）
- ISBN：978-7-80688-738-7

## 阅读说明

正文、插图与书影来自 EPUB 版本，共 **序言、前言 + 第 1–19 章 + 下篇第 20 章股市点评**；第 10 章的三张统计表已转为表格，插图位于 `docs/images/`。重新导入可执行 `python scripts/import_dow_theory.py`。
"""

# EPUB 里的图片 -> docs/images 下的文件名（只导出用到的图）
IMAGE_PLAN = {
    "cover.jpeg": "cover.jpeg",
    "images/00003.jpeg": "logo-chart.jpeg",
    "images/00004.jpeg": "bear-market-bottoms.jpeg",
}

CHAPTERS: list[tuple[str, str, list[str]]] = [
    ("preface", "序言", ["text/part0006.html"]),
    ("foreword", "前言", ["text/part0007.html"]),
    ("ch01", "第1章 一个理论的演变", ["text/part0009.html"]),
    ("ch02", "第2章 汉密尔顿讲述的道氏理论", ["text/part0010.html"]),
    ("ch03", "第3章 人为操纵", ["text/part0011.html"]),
    ("ch04", "第4章 价格指数反映一切", ["text/part0012.html"]),
    ("ch05", "第5章 道氏理论并非万能钥匙", ["text/part0013.html"]),
    ("ch06", "第6章 道氏理论定义的三种运动", ["text/part0014.html"]),
    ("ch07", "第7章 主要运动", ["text/part0015.html"]),
    ("ch08", "第8章 熊市", ["text/part0016.html"]),
    ("ch09", "第9章 牛市", ["text/part0017.html"]),
    ("ch10", "第10章 次级运动", ["text/part0018.html"]),
    ("ch11", "第11章 日间波动", ["text/part0019.html"]),
    ("ch12", "第12章 两种指数必须确认", ["text/part0020.html"]),
    ("ch13", "第13章 判断趋势", ["text/part0021.html"]),
    ("ch14", "第14章 窄幅横盘", ["text/part0022.html"]),
    ("ch15", "第15章 量价关系", ["text/part0023.html"]),
    ("ch16", "第16章 双重顶和双重底", ["text/part0024.html"]),
    ("ch17", "第17章 论个股", ["text/part0025.html"]),
    ("ch18", "第18章 论投机", ["text/part0026.html"]),
    ("ch19", "第19章 论股市哲学", ["text/part0027.html"]),
    (
        "ch20",
        "第20章 《华尔街日报》与《巴伦周刊》股市点评",
        [
            "text/part0029_split_000.html",
            "text/part0029_split_001.html",
            "text/part0029_split_002.html",
            "text/part0029_split_003.html",
        ],
    ),
]

# 侧边栏里保留原书上下篇的分隔标题（不可点击）
PART_DIVIDERS = [
    ("ch01", "上篇 道氏理论"),
    ("ch20", "下篇 道氏理论评述"),
]


def norm(text: str) -> str:
    return re.sub(r"[ \t\r\n\u00a0\u3000]+", " ", text).strip()


def inline_text(el, image_md: dict[str, str]) -> str:
    """Convert inline children to markdown text (bold, images, footnote refs)."""
    parts: list[str] = []
    for child in el.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag):
            name = child.name
            if name in ("b", "strong"):
                inner = inline_text(child, image_md).strip()
                if inner:
                    parts.append(f"**{inner}**")
            elif name in ("br", "hr"):
                parts.append(" ")
            elif name == "img":
                src = (child.get("src") or "").strip()
                key = src.lstrip("../")
                if key in image_md:
                    parts.append(f"![{child.get('alt') or ''}]({image_md[key]})")
            elif name in ("sup",):
                parts.append(inline_text(child, image_md).strip())
            else:
                parts.append(inline_text(child, image_md))
    return "".join(parts)


def is_bold_only(p: Tag) -> bool:
    kids = [c for c in p.children if not (isinstance(c, NavigableString) and not c.strip())]
    return len(kids) == 1 and isinstance(kids[0], Tag) and kids[0].name in ("b", "strong")


def _cell_text(tag: Tag, image_md: dict[str, str]) -> str:
    return norm(inline_text(tag, image_md)).replace("|", "\\|")


def convert_table(table: Tag, image_md: dict[str, str]) -> tuple[list[str], list[str]]:
    """HTML table -> markdown pipe table. Returns (md lines, notes)."""
    rows = []
    for tr in table.find_all("tr"):
        cells = []
        for c in tr.find_all(["td", "th"]):
            span = int(c.get("colspan") or 1)
            cells.append({"text": _cell_text(c, image_md), "span": span})
        if cells:
            rows.append(cells)

    ncols = max(sum(c["span"] for c in r) for r in rows)

    def expand(row: list[dict]) -> list[str]:
        out: list[str] = []
        for c in row:
            out.append(c["text"])
            out.extend([""] * (c["span"] - 1))
        return out

    def is_underscore_row(row: list[dict]) -> bool:
        """原书用一条下划线行分隔表内不同时段，无实际文字，转换时丢弃。"""
        texts = [c["text"] for c in row if c["text"]]
        return bool(texts) and all(set(t) <= {"_"} for t in texts)

    notes: list[str] = []
    body: list[list[str]] = []
    for r in rows:
        if len(r) == 1 and r[0]["span"] == ncols:
            notes.append(r[0]["text"])
            continue
        if is_underscore_row(r):
            continue
        body.append(expand(r))

    def md_row(cells: list[str]) -> str:
        cells = (cells + [""] * ncols)[:ncols]
        return "| " + " | ".join(cells) + " |"

    lines = [md_row(body[0]), "|" + "|".join(["---"] * ncols) + "|"]
    lines.extend(md_row(r) for r in body[1:])
    return lines, notes


def convert_doc(html: str, image_md: dict[str, str], article_titles: bool) -> list[str]:
    """Convert one EPUB XHTML doc to a list of markdown blocks (no H1)."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    root = soup.find("div", id="chapter") or soup.find("body") or soup
    blocks: list[str] = []
    notes: list[str] = []

    def handle_p(p: Tag) -> None:
        pid = p.get("id") or ""
        text = norm(inline_text(p, image_md))
        if not text:
            return
        if pid.startswith("fn"):
            notes.append(text)
            return
        cls = p.get("class") or []
        if "right" in cls and re.match(r"^《(华尔街日报|巴伦周刊)》", text):
            blocks.append("### " + text)
            return
        if article_titles and is_bold_only(p):
            plain = text
            if plain.startswith("**") and plain.endswith("**"):
                plain = plain[2:-2].strip()
            blocks.append("#### " + plain)
            return
        blocks.append(text)

    def handle_figure(div: Tag) -> None:
        img = div.find("img")
        caption = ""
        cap_p = div.find("p", class_="title")
        if cap_p:
            caption = norm(inline_text(cap_p, image_md))
        if img is not None:
            src = (img.get("src") or "").strip().lstrip("../")
            if src in image_md:
                alt = caption or img.get("alt") or "figure"
                blocks.append(f"![{alt}]({image_md[src]})")
        if caption:
            blocks.append(f"*{caption}*")

    def handle_table_block(div: Tag) -> None:
        cap_p = div.find("p", class_="title")
        if cap_p:
            caption = norm(inline_text(cap_p, image_md))
            if caption:
                blocks.append(f"**{caption}**")
        table = div.find("table")
        if table is not None:
            lines, tnotes = convert_table(table, image_md)
            blocks.append("\n".join(lines))
            for note in tnotes:
                clean = re.sub(r"^[*＊]\s*", "", note)
                blocks.append(f"注：{clean}")

    def walk(el: Tag) -> None:
        for child in el.children:
            if not isinstance(child, Tag):
                continue
            name = child.name
            if name in ("h1", "h2", "h3", "h4"):
                continue  # 章节标题由文件名/侧边栏给出
            if name == "p":
                handle_p(child)
            elif name == "div":
                cls = child.get("class") or []
                if "image" in cls:
                    handle_figure(child)
                elif "table" in cls:
                    handle_table_block(child)
                else:
                    walk(child)
            elif name == "table":
                lines, tnotes = convert_table(child, image_md)
                blocks.append("\n".join(lines))
                for note in tnotes:
                    clean = re.sub(r"^[*＊]\s*", "", note)
                    blocks.append(f"注：{clean}")
            elif name == "img":
                src = (child.get("src") or "").strip().lstrip("../")
                if src in image_md:
                    blocks.append(f"![figure]({image_md[src]})")

    walk(root)

    for note in notes:
        blocks.append("> " + note)

    return [b for b in (x.strip() for x in blocks) if b]


def write_chapter(path: Path, title: str, blocks: list[str]) -> None:
    body = "\n\n".join(blocks)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    path.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")


def write_sidebar(entries: list[tuple[str, str]]) -> None:
    lines = [
        f"# [{TITLE}]()",
        "",
        AUTHOR_LINE,
        "",
        "## 目录",
        "1. [简介](#README)",
    ]
    dividers = dict(PART_DIVIDERS)
    for slug, title in entries:
        if slug in dividers:
            lines.append(f"1. {dividers[slug]}")
        lines.append(f"1. [{title}](#docs/{slug})")
    lines.append(library_footer_markdown())
    (BOOK_DIR / "sidebar.md").write_text("\n".join(lines), encoding="utf-8")


def export_images(book: epub.EpubBook, images_dir: Path) -> dict[str, str]:
    images_dir.mkdir(parents=True, exist_ok=True)
    items = {
        it.get_name().replace("\\", "/"): it
        for it in book.get_items()
        if it.get_type() == ITEM_IMAGE
    }
    mapping: dict[str, str] = {}
    for epub_name, out_name in IMAGE_PLAN.items():
        item = items.get(epub_name)
        if item is None:
            print("WARN 缺图:", epub_name)
            continue
        (images_dir / out_name).write_bytes(item.get_content())
        mapping[epub_name] = f"images/{out_name}"
    return mapping


def main() -> None:
    if not EPUB_PATH.is_file():
        raise SystemExit(f"未找到 EPUB：{EPUB_PATH}")

    book = epub.read_epub(str(EPUB_PATH))
    docs = {
        it.get_name(): it.get_content().decode("utf-8", errors="replace")
        for it in book.get_items()
        if it.get_type() == ITEM_DOCUMENT
    }

    docs_dir = BOOK_DIR / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    for p in docs_dir.glob("*.md"):
        p.unlink()
    images_dir = docs_dir / "images"
    if images_dir.is_dir():
        shutil.rmtree(images_dir)
    image_md = export_images(book, images_dir)

    entries: list[tuple[str, str]] = []
    for slug, title, hrefs in CHAPTERS:
        blocks: list[str] = []
        for href in hrefs:
            if href not in docs:
                print("SKIP 缺失文档:", href)
                continue
            blocks.extend(
                convert_doc(
                    docs[href],
                    image_md,
                    article_titles=slug == "ch20",
                )
            )
        if not blocks:
            print("SKIP 空章节:", slug)
            continue
        write_chapter(docs_dir / f"{slug}.md", title, blocks)
        entries.append((slug, title))
        print(f"{slug}.md  {title}  blocks={len(blocks)} chars={sum(len(b) for b in blocks)}")

    scaffold(
        BOOK_DIR,
        title=TITLE,
        slug=SLUG,
        readme=README,
        noscript=NOSCRIPT,
    )
    cfg = BOOK_DIR / "config.js"
    cfg.write_text(
        cfg.read_text(encoding="utf-8").replace("20251207-epub", "20261229-epub"),
        encoding="utf-8",
    )
    write_sidebar(entries)

    print(f"\n章节数: {len(entries)}  图片: {len(image_md)}")
    print("书籍目录:", BOOK_DIR)


if __name__ == "__main__":
    main()
