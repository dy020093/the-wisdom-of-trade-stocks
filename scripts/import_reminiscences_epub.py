# -*- coding: utf-8 -*-
"""Import 股票作手回忆录 EPUB into books/reminiscences-of-a-stock-operator/docs."""

import json
import os
import re
from pathlib import Path

from bs4 import BeautifulSoup
from ebooklib import epub, ITEM_DOCUMENT

DOWNLOAD_DIR = Path(r"c:\Users\网络部\Downloads\6588-股票作手回忆录")
OUT_DIR = Path(__file__).resolve().parents[1] / "books" / "reminiscences-of-a-stock-operator" / "docs"
SIDEBAR_PATH = (
    Path(__file__).resolve().parents[1]
    / "books"
    / "reminiscences-of-a-stock-operator"
    / "sidebar.md"
)

CHAPTER_SLUGS = [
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


def clean_title(title: str) -> str:
    title = re.sub(r"\d+\s*$", "", title).strip()
    title = re.sub(r"^第(\d+)章\s*", r"第\1章 ", title)
    return title


def flatten_toc(toc):
    out = []
    for item in toc:
        if isinstance(item, epub.Link):
            out.append({"title": item.title, "href": item.href})
        elif isinstance(item, tuple):
            for sub in item:
                out.extend(flatten_toc([sub]))
        elif isinstance(item, list):
            out.extend(flatten_toc(item))
        elif isinstance(item, epub.Section):
            out.extend(flatten_toc(item))
    return out


def html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "img", "sup", "a"]):
        tag.decompose()

    root = soup.find("body") or soup
    blocks = []
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "blockquote"]):
        text = el.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        if not text or re.fullmatch(r"\d+", text):
            continue
        if el.name == "h1":
            blocks.append("# " + text)
        elif el.name == "h2":
            blocks.append("## " + text)
        elif el.name == "h3":
            blocks.append("### " + text)
        elif el.name == "h4":
            blocks.append("#### " + text)
        elif el.name == "blockquote":
            blocks.append("> " + text)
        else:
            blocks.append(text)

    if not blocks:
        text = root.get_text(" ", strip=True)
        blocks.append(re.sub(r"\s+", " ", text))

    md = "\n\n".join(blocks)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip() + "\n"


def get_doc_html(book: epub.EpubBook, href: str) -> str:
    path = href.split("#")[0]
    for item in book.get_items():
        if item.get_type() == ITEM_DOCUMENT and item.get_name() == path:
            return item.get_content().decode("utf-8", errors="replace")
    raise KeyError(path)


def main():
    epub_path = next(DOWNLOAD_DIR.glob("*.epub"))
    book = epub.read_epub(str(epub_path))
    toc = flatten_toc(book.toc)

    entries = [e for e in toc if e.get("href")]
    preface = next((e for e in entries if e["title"].startswith("序")), None)
    chapters = [e for e in entries if re.match(r"第\d+章", e["title"])]

    if len(chapters) != 24:
        raise SystemExit(f"Expected 24 chapters, got {len(chapters)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if preface:
        md = html_to_markdown(get_doc_html(book, preface["href"]))
        title = clean_title(preface["title"])
        (OUT_DIR / "translator-preface.md").write_text(
            f"# {title}\n\n" + md.split("\n", 1)[-1] if md.startswith("#") else md,
            encoding="utf-8",
        )

    sidebar_lines = [
        "# [股票大作手回忆录]()",
        "",
        "作者：埃德温·勒菲弗 · 原型 [杰西·利弗莫尔](https://book.douban.com/subject/30379291/)",
        "",
        "## 目录",
        "1. [简介](#README)",
        f"1. [{clean_title(preface['title'])}](#docs/translator-preface)" if preface else "",
    ]
    sidebar_lines = [ln for ln in sidebar_lines if ln]

    for idx, (entry, slug) in enumerate(zip(chapters, CHAPTER_SLUGS)):
        title = clean_title(entry["title"])
        md_body = html_to_markdown(get_doc_html(book, entry["href"]))
        if not md_body.startswith("#"):
            md_body = f"# {title}\n\n{md_body}"
        else:
            lines = md_body.split("\n", 1)
            md_body = f"# {title}\n\n" + (lines[1] if len(lines) > 1 else "")
        out_path = OUT_DIR / f"{slug}.md"
        out_path.write_text(md_body, encoding="utf-8")
        sidebar_lines.append(f"1. [{title}](#docs/{slug})")

    sidebar_lines.extend(
        [
            "",
            "## 书库",
            "- [炒股的智慧](/)",
            "- [笑傲股市](/books/how-to-make-money-in-stocks/)",
            "- [股票魔法师](/books/stock-market-wizard/)",
            "- [股票大作手回忆录](/books/reminiscences-of-a-stock-operator/)",
            "",
            "## 其他",
            "- [源码](https://github.com/codeyu/the-wisdom-of-trade-stocks)",
            "- [反馈意见](https://github.com/codeyu/the-wisdom-of-trade-stocks/issues)",
            "",
        ]
    )
    SIDEBAR_PATH.write_text("\n".join(sidebar_lines) + "\n", encoding="utf-8")

    meta = {
        "source": str(epub_path),
        "chapters": [{"slug": s, "title": clean_title(c["title"])} for s, c in zip(CHAPTER_SLUGS, chapters)],
    }
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
