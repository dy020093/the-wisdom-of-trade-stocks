# -*- coding: utf-8 -*-
"""Shared EPUB → Markdown helpers."""

import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin

from bs4 import BeautifulSoup, NavigableString, Tag
from ebooklib import epub, ITEM_DOCUMENT, ITEM_IMAGE


def flatten_links(toc):
    links = []
    for item in toc:
        if isinstance(item, epub.Link):
            links.append({"title": item.title, "href": item.href})
        elif isinstance(item, tuple):
            _section, children = item
            links.extend(flatten_links(children))
        elif isinstance(item, list):
            links.extend(flatten_links(item))
    return links


def clean_title(title: str) -> str:
    title = re.sub(r"\d+\s*$", "", title or "").strip()
    return title


def resolve_epub_path(doc_href: str, asset_href: str) -> str:
    doc_href = (doc_href or "").split("#")[0]
    asset_href = (asset_href or "").split("#")[0]
    doc_dir = doc_href.rsplit("/", 1)[0] + "/" if "/" in doc_href else ""
    joined = urljoin(doc_dir, asset_href)
    return unquote(joined).lstrip("/")


def extract_epub_images(book: epub.EpubBook, images_dir: Path) -> dict[str, str]:
    """Write EPUB image items to images_dir; return epub_path -> markdown rel path."""
    images_dir.mkdir(parents=True, exist_ok=True)
    mapping: dict[str, str] = {}
    used_names: dict[str, int] = {}

    for item in book.get_items():
        if item.get_type() != ITEM_IMAGE:
            continue
        epub_path = unquote(item.get_name()).replace("\\", "/")
        basename = PurePosixPath(epub_path).name
        if not basename:
            continue
        stem = PurePosixPath(basename).stem
        suffix = PurePosixPath(basename).suffix
        if basename in used_names:
            used_names[basename] += 1
            basename = f"{stem}_{used_names[basename]}{suffix}"
        else:
            used_names[basename] = 0
        out_path = images_dir / basename
        out_path.write_bytes(item.get_content())
        mapping[epub_path] = f"images/{basename}"
        alt = epub_path.lower()
        if alt not in mapping:
            mapping[alt] = mapping[epub_path]

    return mapping


_IMAGE_LINE = re.compile(r"^!\[[^\]]*\]\(([^)]+)\)\s*$")


def dedupe_consecutive_image_blocks(md: str) -> str:
    """Remove back-to-back duplicate ![alt](images/...) blocks (blank lines allowed)."""
    lines = md.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _IMAGE_LINE.match(line.strip()) if line.strip() else None
        if not m:
            out.append(line)
            i += 1
            continue
        src = m.group(1)
        out.append(line)
        i += 1
        while i < len(lines):
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j >= len(lines):
                break
            m2 = _IMAGE_LINE.match(lines[j].strip())
            if m2 and m2.group(1) == src:
                i = j + 1
                continue
            break
    result = "\n".join(out)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return (result.strip() + "\n") if result.strip() else ""


def _image_markdown(img: Tag, doc_href: str, image_map: dict[str, str]) -> str | None:
    src = (img.get("src") or "").strip()
    if not src or src.startswith("data:"):
        return None
    epub_path = resolve_epub_path(doc_href, src)
    md_path = image_map.get(epub_path) or image_map.get(epub_path.lower())
    if not md_path:
        md_path = f"images/{PurePosixPath(epub_path).name}"
    alt = (img.get("alt") or "").strip() or "figure"
    return f"![{alt}]({md_path})"


def _text_block_md(el: Tag, doc_href: str, image_map: dict[str, str]) -> list[str]:
    blocks: list[str] = []
    imgs = el.find_all("img")
    text_only = re.sub(r"\s+", " ", el.get_text(" ", strip=True))

    if imgs and not text_only:
        for img in imgs:
            line = _image_markdown(img, doc_href, image_map)
            if line:
                blocks.append(line)
        return blocks

    if imgs:
        for child in el.children:
            if isinstance(child, Tag) and child.name == "img":
                line = _image_markdown(child, doc_href, image_map)
                if line:
                    blocks.append(line)
            elif isinstance(child, NavigableString):
                t = re.sub(r"\s+", " ", str(child)).strip()
                if t:
                    blocks.append(t)
            elif isinstance(child, Tag):
                t = re.sub(r"\s+", " ", child.get_text(" ", strip=True))
                if t:
                    blocks.append(t)
        return blocks

    if not text_only or re.fullmatch(r"\d+", text_only):
        return blocks

    if el.name == "h1":
        blocks.append("# " + text_only)
    elif el.name == "h2":
        blocks.append("## " + text_only)
    elif el.name == "h3":
        blocks.append("### " + text_only)
    elif el.name == "h4":
        blocks.append("#### " + text_only)
    elif el.name == "blockquote":
        blocks.append("> " + text_only)
    else:
        blocks.append(text_only)
    return blocks


def html_to_markdown(html: str, doc_href: str = "", image_map: dict[str, str] | None = None) -> str:
    image_map = image_map or {}
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "sup"]):
        tag.decompose()

    root = soup.find("body") or soup
    blocks: list[str] = []
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "blockquote", "img"]):
        if el.name == "img":
            if el.find_parent(["p", "blockquote", "td", "th", "li", "a", "h1", "h2", "h3", "h4"]):
                continue
            line = _image_markdown(el, doc_href, image_map)
            if line:
                blocks.append(line)
            continue
        if el.find_parent(["p", "blockquote", "h1", "h2", "h3", "h4"]):
            continue
        blocks.extend(_text_block_md(el, doc_href, image_map))

    if not blocks:
        text = re.sub(r"\s+", " ", root.get_text(" ", strip=True))
        if text:
            blocks.append(text)

    md = "\n\n".join(blocks)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return dedupe_consecutive_image_blocks(md.strip() + "\n")


def get_doc_html(book: epub.EpubBook, href: str) -> str:
    path = href.split("#")[0]
    for item in book.get_items():
        if item.get_type() == ITEM_DOCUMENT and item.get_name() == path:
            return item.get_content().decode("utf-8", errors="replace")
    raise KeyError(path)


def merge_hrefs(entries):
    """Merge consecutive TOC entries into one markdown (same href deduped)."""
    merged = []
    for e in entries:
        if not e.get("href"):
            continue
        href = e["href"].split("#")[0]
        if merged and merged[-1]["href_base"] == href:
            merged[-1]["titles"].append(e["title"])
            continue
        merged.append(
            {
                "href_base": href,
                "href": e["href"],
                "titles": [e["title"]],
                "title": clean_title(e["title"]),
            }
        )
    return merged


def write_chapter(out_path, title, md_body):
    if not md_body.startswith("#"):
        md_body = f"# {title}\n\n{md_body}"
    else:
        parts = md_body.split("\n", 1)
        md_body = f"# {title}\n\n" + (parts[1] if len(parts) > 1 else "")
    out_path.write_text(md_body, encoding="utf-8")
