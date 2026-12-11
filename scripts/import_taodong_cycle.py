# -*- coding: utf-8 -*-
"""Import 涛动周期论（PDF 解析产物）into a Ditto book shell.

源 PDF 是扫描/排版混合版，经 file-read 解析成单个 Markdown。本脚本负责：
  1. 去掉 `## 第 N 页` 分页标记；
  2. 清除排版者夹带的广告水印（`>>【看书累了吗？…】`）；
  3. 修正可确认的 OCR 错字（人牛→人生、巾国→中国）；
  4. 把 PDF 硬断行归并成完整段落（解析结果中空行即段落边界）；
  5. 重映射图片链接到 docs/images/ 并只拷贝被引用的图；
  6. 按原书 18 篇切分为独立章节，生成 sidebar.md / README.md / index.html / config.js。
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path, PurePosixPath

from book_library import library_footer_markdown
from scaffold_book import scaffold

ROOT = Path(__file__).resolve().parents[1]
SRC_MD = Path(r"D:\Temp\file-read\taodong-cycle.md")
SRC_IMAGES = Path(r"D:\Temp\file-read\taodong-cycle_images")
BOOK_DIR = ROOT / "books" / "taodong-cycle-theory"
IMG_SUBDIR = "images"

TITLE = "涛动周期论"
AUTHOR_LINE = "作者：[周金涛 等](https://book.douban.com/subject/27599114/)｜机械工业出版社（2017）"
NOSCRIPT = (
    "周金涛经济周期研究文集，以康德拉季耶夫长波为主线，"
    "讲清人生与财富的周期坐标，并给出大类资产配置与房地产、黄金、商品的周期判断框架。"
)
README = """# 涛动周期论

## 内容简介

《涛动周期论：经济周期决定人生财富命运》是"周期天王"周金涛的研究文集，由机械工业出版社于 2017 年出版（ISBN 978-7-111-58397-4）。全书以时间轴为线索，把他多年来的宏观策略报告与演讲访谈编纂成册，核心是以经济周期研究和结构主义为核心的逻辑框架。

**第一部分 涛动周期论**（第 1–9 篇）是理论主干：从《人生就是一场康波》出发，讲康德拉季耶夫长波的回升、繁荣、衰退、萧条四阶段如何决定人生发财的机会窗口；再以"繁荣的起点""色即是空""长波衰退中的增长与通胀""走向成熟"等报告，讨论中国股市大繁荣、世界经济共生模式、衰退期的增长与通胀转化，以及罗斯托经济增长阶段论下的中国经济位置；最后落到三周期嵌套（康德拉季耶夫长波、朱格拉中周期、基钦库存周期）的分析框架与价格波动规律。

**第二部分 大类资产配置**（第 10–14 篇）是应用：改造"美林投资时钟"以适配长波阶段，讨论美元破百的冲击、世界大宗商品周期、房地产周期与康波体系下的黄金定价。

**第三部分 先生言谈**（第 15–18 篇）收录演讲与采访实录，包括"中国经济已经接近底部""宿命与反抗""一波三折"等，是理解其判断方法最直接的入口。

## 作者简介

周金涛（1972—2016），中信建投首席经济学家、证券研究部董事总经理，中国康德拉季耶夫周期理论研究的开拓者。从 2005 年"繁荣起点论"到 2016 年对大宗商品年度反弹的判断，他多次预测出大级别行情拐点，被誉为"周期天王"。2016 年 12 月 27 日病逝，本书是其研究成果的结集。

## 阅读说明

内容取自用户提供的 PDF 扫描件解析结果，共 **18 篇**，按原书三部分顺序编排，插图 430 余幅已导出至 `docs/images/`。

解析过程中做了如下处理，需要留意：

- 清除了原扫描文件中排版者夹带的分享广告水印；
- 修正了两处明显 OCR 错字（"人牛就是一场康波"→"人生就是一场康波"、"冲击巾国"→"冲击中国"）；
- PDF 的图表在本版中以图片形式呈现，未能还原为可复制的表格；
- 原书页眉、页码与分页标记已去除，段落按 PDF 断行归并，个别页边图注的归属可能与原书略有出入。

本书为周期性研究文集，其中的市场判断均为作者基于其理论框架在当时时点做出的分析，具体点位与时间结论有强烈的时代背景，请勿直接作为当下投资决策依据。
"""

IMAGE_LINK = re.compile(r"!\[([^\]]*)\]\((?:taodong-cycle_images/)?([^)]+)\)")
PAGE_MARK = re.compile(r"^## 第 \d+ 页$")
AD_MARK = re.compile(r">>【[^】]*】", re.S)
CJK_END = re.compile(r"[一-鿿”’》〉…～0-9a-zA-Z%]$")
TERM_END = "。？！；：”’』）》〉…～.!?%】"
FIXES = [
    ("人牛就是一场康波", "人生就是一场康波"),
    ("人牛发财靠康波", "人生发财靠康波"),
    ("冲击巾国", "冲击中国"),
    ("神—般的预测", "神一般的预测"),
]

# (slug, 侧边栏标题, 正文标题行起始索引)
CHAPTERS: list[tuple[str, str, int]] = [
    ("ch01", "1 人生就是一场康波", 217),
    ("ch02", "2 繁荣的起点——中国股市大繁荣时代来临", 762),
    ("ch03", "3 “色即是空”——世界经济的共生模式", 2004),
    ("ch04", "4 长波衰退中的增长与通胀", 2827),
    ("ch05", "5 走向成熟——中国经济即将V形反转", 3841),
    ("ch06", "6 结构主义的薪火——周期波动、结构演进与制度变革", 5042),
    ("ch07", "7 三周期嵌套——从熊彼特到罗斯托", 6298),
    ("ch08", "8 康波衰退二次冲击正在靠近", 7172),
    ("ch09", "9 人生发财靠康波——康波中的价格波动", 7320),
    ("ch10", "10 改造“美林投资时钟”——全球大类资产配置框架研究", 8523),
    ("ch11", "11 美元破百，冲击中国", 9614),
    ("ch12", "12 世界大宗商品周期研究", 10180),
    ("ch13", "13 康波中的房地产周期研究", 11232),
    ("ch14", "14 康波体系下的黄金价格", 11945),
    ("ch15", "15 周金涛演讲实录：中国经济已经接近底部", 13137),
    ("ch16", "16 周金涛演讲实录：宿命与反抗——2016全球大类资产配置", 13238),
    ("ch17", "17 周金涛演讲实录：一波三折——周期反弹节奏研究", 13487),
    ("ch18", "18 周金涛采访实录合集", 13815),
]
CH18_END = 14251  # `## 第 331 页`（封底作者简介图），不计入正文
PREFACE_RANGE = (0, 0)  # 占位，运行时按页标记计算


def load_lines() -> list[str]:
    if not SRC_MD.is_file():
        raise SystemExit(f"未找到解析结果：{SRC_MD}")
    return SRC_MD.read_text(encoding="utf-8").split("\n")


def page_line(lines: list[str], page: int) -> int:
    pat = f"## 第 {page} 页"
    for i, ln in enumerate(lines):
        if ln.strip() == pat:
            return i
    raise SystemExit(f"未找到页标记：{pat}")


def _split_paragraphs(lines: list[str]) -> list[str]:
    """按空行分段，段内硬断行归并。"""
    paragraphs: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if not buffer:
            return
        joined = "".join(seg.strip() for seg in buffer).strip()
        buffer.clear()
        if joined:
            paragraphs.append(joined)

    for ln in lines:
        s = ln.strip()
        if not s:
            flush()
            continue
        if IMAGE_LINK.fullmatch(s):
            flush()
            paragraphs.append(s)
            continue
        buffer.append(s)
    flush()
    return paragraphs


CAPTION_PREFIX = ("数据来源", "资料来源", "图", "表", "注", "（续")


def _is_text(para: str) -> bool:
    return not para.startswith("![") and not para.startswith(CAPTION_PREFIX)


def clean_block(raw_lines: list[str]) -> list[str]:
    """水印清理 + 逐页分段 + 跨页断句拼接 + 图片链接重映射。

    源文件按 PDF 分页，正文段落常在页底被硬切断；这里只在分页处尝试拼接，
    且要求前段足够长、末字不是句末标点，尽量避免误粘小标题与图表出处。
    """
    text = AD_MARK.sub("", "\n".join(raw_lines))
    for bad, good in FIXES:
        text = text.replace(bad, good)

    pages: list[list[str]] = [[]]
    for ln in text.split("\n"):
        if PAGE_MARK.match(ln.strip()):
            pages.append([])
            continue
        pages[-1].append(ln)

    blocks: list[list[str]] = []
    for page in pages:
        paras = _split_paragraphs(page)
        if not paras:
            continue
        if blocks:
            tail = blocks[-1][-1]
            head = paras[0]
            if (
                len(tail) >= 30
                and len(head) >= 20
                and tail[-1] not in TERM_END
                and _is_text(tail)
                and _is_text(head)
            ):
                blocks[-1][-1] = tail + head
                paras = paras[1:]
        blocks.append(paras)

    out: list[str] = []
    for para in (p for group in blocks for p in group):
        m = IMAGE_LINK.fullmatch(para)
        if m:
            alt = m.group(1) or "figure"
            out.append(f"![{alt}]({IMG_SUBDIR}/{m.group(2)})")
        else:
            out.append(para)
        out.append("")
    return out


def dedupe_images(paras: list[str]) -> list[str]:
    """删除紧挨着的重复图片段。"""
    result: list[str] = []
    prev_img: str | None = None
    for line in paras:
        if not line:
            result.append(line)
            continue
        if line.startswith("!["):
            if line == prev_img:
                continue
            prev_img = line
            result.append(line)
            continue
        prev_img = None
        result.append(line)
    text = "\n".join(result)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip("\n").split("\n")


def write_md(path: Path, title: str, paras: list[str]) -> int:
    body = "\n".join(paras).strip()
    key = re.sub(r"[\s　]+", "", title)
    while body:
        head, sep, rest = body.partition("\n\n")
        if re.sub(r"[\s　]+", "", head.strip()) == key:
            body = rest.strip()
            continue
        break
    if not body:
        return 0
    path.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
    return len(body)


def main() -> None:
    lines = load_lines()
    docs_dir = BOOK_DIR / "docs"
    images_dir = docs_dir / IMG_SUBDIR
    images_dir.mkdir(parents=True, exist_ok=True)

    if not SRC_IMAGES.is_dir():
        raise SystemExit(f"未找到图片目录：{SRC_IMAGES}")

    entries: list[tuple[str, str]] = []
    used_images: set[str] = set()

    def collect(paras: list[str]) -> None:
        for line in paras:
            m = IMAGE_LINK.fullmatch(line)
            if m:
                # 段落里已是 images/<file>，源目录只有裸文件名
                used_images.add(PurePosixPath(m.group(2)).name)

    # —— 导读：第 2 页（神一般的预测 + 周期天王引言）
    p2 = page_line(lines, 2)
    p3 = page_line(lines, 3)
    preface = dedupe_images(clean_block(lines[p2 + 1 : p3]))
    collect(preface)
    if write_md(docs_dir / "preface.md", "导读", preface):
        entries.append(("preface", "导读"))

    # —— 作者简介：第 4 页首段（其余为版权页 CIP 信息，归入 README）
    p4 = page_line(lines, 4)
    p5 = page_line(lines, 5)
    seg = []
    for ln in lines[p4 + 1 : p5]:
        if "图书在版编目" in ln:
            break  # 其后均为版权页 CIP 信息，不进正文
        seg.append(ln)
    author = dedupe_images(clean_block(seg))
    collect(author)
    if write_md(docs_dir / "author.md", "作者简介", author):
        entries.append(("author", "作者简介"))

    # —— 18 篇正文
    bounds = [start for _, _, start in CHAPTERS] + [CH18_END]
    for idx, (slug, title, _) in enumerate(CHAPTERS):
        start = bounds[idx]
        stop = bounds[idx + 1]
        paras = dedupe_images(clean_block(lines[start:stop]))
        collect(paras)
        n = write_md(docs_dir / f"{slug}.md", title, paras)
        if not n:
            print("SKIP 空章:", slug)
            continue
        entries.append((slug, title))
        print(f"{slug}.md  chars={n}  lines={len(paras)}")

    # —— 只拷贝被引用的图片
    copied = 0
    for name in sorted(used_images):
        src = SRC_IMAGES / name
        if src.is_file():
            shutil.copy2(src, images_dir / name)
            copied += 1
        else:
            print("缺图:", name)

    # —— sidebar
    part_marks = {1: "第一部分 涛动周期论", 10: "第二部分 大类资产配置", 15: "第三部分 先生言谈"}
    sb = [
        f"# [{TITLE}]()",
        "",
        AUTHOR_LINE,
        "",
        "## 目录",
        "1. [简介](#README)",
    ]
    for slug, title in entries:
        num = title.split(" ", 1)[0]
        if num.isdigit() and int(num) in part_marks:
            sb.append(f"1. 【{part_marks[int(num)]}】")
        sb.append(f"1. [{title}](#docs/{slug})")
    sb.append(library_footer_markdown())
    (BOOK_DIR / "sidebar.md").write_text("\n".join(sb), encoding="utf-8")

    scaffold(
        BOOK_DIR,
        title=TITLE,
        slug="taodong-cycle-theory",
        readme=README,
        noscript=NOSCRIPT,
    )

    cfg = (BOOK_DIR / "config.js").read_text(encoding="utf-8")
    cfg = cfg.replace('"20251207-epub"', '"20261211-pdf"')
    (BOOK_DIR / "config.js").write_text(cfg, encoding="utf-8")

    html = (BOOK_DIR / "index.html").read_text(encoding="utf-8")
    html = html.replace("css/app.css\"", "css/app.css?v=0.9\"").replace(
        "ditto.js?v=0.8", "ditto.js?v=0.9"
    )
    (BOOK_DIR / "index.html").write_text(html, encoding="utf-8")

    print(f"\n章节数: {len(entries)}  引用图片: {len(used_images)}  已拷贝: {copied}")
    print("书籍目录:", BOOK_DIR)


if __name__ == "__main__":
    main()
