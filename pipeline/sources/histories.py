"""Biographies from the official dynastic histories (正史本传), read as transcribed on 維基文庫 (zh.wikisource.org).

Why: CBDB keeps where a person lived and served, but for most stops its own note is only a citation (Su Shi's places
carry 「蘇轍《亡兄子瞻端明墓誌銘》」 and little else). The 本传 says why they went and what they did there. The owner
chose sourced lines only for the life stories (2026-12-03, option A, which named the 正史本传).

What: one chapter per person, downloaded as raw wikitext at a pinned revision (oldid), so the text cannot change under
us. Wikisource is a transcription (抄件); the work is credited to its compilers, e.g. 宋史 (元·脫脫等撰, 1345). The
text itself is public domain; Wikisource's markup is CC BY-SA 4.0, and we keep only the plain text.

Output: {"chapters": {key: {"book", "juan", "title", "compilers", "url", "revision", "text"}}}. `text` is the chapter
as plain text, one paragraph per line: templates, links, notes and headings removed. Story quotes are checked
against it (explorations/design-freeze/build_people.py).
"""

from __future__ import annotations

import re
import urllib.parse

from ..core.source import Source, SourceInfo

WIKI = "https://zh.wikisource.org/w/index.php"
# key: (book, chapter in 卷 numerals, chapter title, compilers, Wikisource page, pinned revision)
CHAPTERS = {
    "songshi-338": ("宋史", "卷三百三十八", "列傳第九十七 蘇軾", "元·脫脫等撰", "宋史/卷338", 1458054),
}


def page_url(page: str, rev: int, raw: bool = False) -> str:
    q = {"title": page, "oldid": rev} | ({"action": "raw"} if raw else {})
    return f"{WIKI}?{urllib.parse.urlencode(q)}"


def plain(wikitext: str) -> str:
    """Wikitext → plain text, one paragraph per line."""
    t = re.sub(r"<!--.*?-->", "", wikitext, flags=re.S)
    t = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    for _ in range(5):  # nested templates, innermost first
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)  # [[target|label]] → label
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"^=+.*?=+\s*$", "", t, flags=re.M)  # headings
    t = re.sub(r"'{2,}", "", t)
    lines = [re.sub(r"\s+", "", ln) for ln in t.splitlines()]
    return "\n".join(ln for ln in lines if ln and not ln.startswith(("[[", "__", "{|", "|", "!")))


class Histories(Source):
    info = SourceInfo(
        id="histories",
        title="正史本传（二十四史中的人物传记）",
        publisher="各史纂修者（如《宋史》，元·脫脫等撰，至正五年 1345）；文本转录自維基文庫（zh.wikisource.org，抄件）",
        homepage="https://zh.wikisource.org/wiki/二十四史",
        license="原文为公有领域古籍；維基文庫的排版为 CC BY-SA 4.0，本项目只取纯文本",
        description="一生故事里引用的正史本传。每篇按維基文庫固定版本（oldid）下载原始文本，去掉模板、链接和注释，"
        "保留正文，每段一行。故事里的每句引文都必须逐字出现在这里或 CBDB 的记录原文里。",
        used_for=["历史人物一生行迹的故事页（每句带原文）"],
    )

    def fetch(self, force: bool = False) -> None:
        for key, (*_, page, rev) in CHAPTERS.items():
            self.download(page_url(page, rev, raw=True), f"{key}.wiki", force=force)

    def process(self) -> dict:
        chapters = {}
        for key, (book, juan, title, compilers, page, rev) in CHAPTERS.items():
            text = plain((self.raw_dir / f"{key}.wiki").read_text(encoding="utf-8"))
            chapters[key] = {"book": book, "juan": juan, "title": title, "compilers": compilers,
                             "url": page_url(page, rev), "revision": rev, "text": text}
        return {"vintage": "維基文庫固定版本", "chapters": chapters, "_files": [f"{k}.wiki" for k in CHAPTERS]}
