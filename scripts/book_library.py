# -*- coding: utf-8 -*-
"""Shared bookshelf links for all Ditto sidebars."""

LIBRARY_ENTRIES = [
    ("炒股的智慧", "/"),
    ("笑傲股市", "/books/how-to-make-money-in-stocks/"),
    ("股票魔法师", "/books/stock-market-wizard/"),
    ("股票大作手回忆录", "/books/reminiscences-of-a-stock-operator/"),
    ("海龟交易法则", "/books/turtle-trading-rules/"),
    ("格雷厄姆精解证券分析", "/books/graham-security-analysis/"),
    ("金融炼金术", "/books/alchemy-of-finance/"),
    ("专业投机原理", "/books/trader-vic/"),
    ("期货市场技术分析", "/books/technical-analysis-futures-markets/"),
    ("日本蜡烛图技术新解", "/books/beyond-candlesticks/"),
    ("日本蜡烛图技术（第2版）", "/books/japanese-candlestick-techniques/"),
    ("涛动周期论", "/books/taodong-cycle-theory/"),
    ("道氏理论", "/books/dow-theory/"),
]

GITHUB_REPO = "https://github.com/dy020093/the-wisdom-of-trade-stocks"


def library_footer_markdown() -> str:
    lines = ["", "## 书库"]
    for title, path in LIBRARY_ENTRIES:
        lines.append(f"- [{title}]({path})")
    lines.extend(
        [
            "",
            "## 其他",
            f"- [源码]({GITHUB_REPO})",
            f"- [反馈意见]({GITHUB_REPO}/issues)",
            "",
        ]
    )
    return "\n".join(lines)