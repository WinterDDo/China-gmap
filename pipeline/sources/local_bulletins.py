"""The owner's local collection of bulletins (tools/local_fetch/fetch_bulletins.py) → bulletin records.

The collector runs on the owner's own computer (government sites and search engines are not reachable from the
build machine) and produces jiangshan_bulletins_<date>.zip: out/<year>/<code>/ with the article page (page.html,
page_2.html …), its attachments (att_01.pdf …), images (img_001.png …), files already known from tjcn.org
(known_001.png …) and a manifest.json (url, final_url, fetched_at, http status, sha256, title, query, engine).

Put the zip (one or several) into data/raw/local_bulletins/. fetch() downloads nothing: it records each zip's sha256
in this source's manifest and unpacks it to data/raw/local_bulletins/unpacked/<zip name>/, keeping only entries of the
expected shape (out/<year>/<code>/<file name chosen by the collector>) and refusing absolute paths, "..", links and
oversized members. The files are data: they are read as bytes, never executed or opened by other programs.

process(): one record per collected (code, year) in the shared format of parse/records.py, from the official page
itself: the text of the article's content block (the same heuristic the collector used to choose its images), or,
when the page has no text, the text of a .docx attachment (stdlib) or a .pdf attachment (only if the optional pypdf
package is installed). Records are saved as source "local_bulletins" and merged with tjcn.org's into
data/interim/bulletins/<year>.json and coverage.csv, preferring the better record for each code and year.
"""

from __future__ import annotations

import hashlib
import html
import importlib.util
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from ..core import fetch
from ..core.paths import RAW, ROOT
from ..core.source import Source, SourceInfo
from ..core.store import atomic_write_text
from ..parse import bulletin, records
from ..parse.places import PlaceMatcher, bulletin_units

TOOL = ROOT / "tools" / "local_fetch" / "fetch_bulletins.py"
MEMBER = re.compile(r"out/(20\d\d)/(\d{6})/([a-z]+(?:_\d+)?\.[a-z0-9]+)")  # what the collector writes
MAX_MEMBER = 80 * 1024 * 1024
MAX_XML = 50 * 1024 * 1024


def _tool():
    """The collector module, for its content-block heuristic (it is standard-library only and has no side effects)."""
    spec = importlib.util.spec_from_file_location("jiangshan_fetch_bulletins", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def safe_members(z: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    """Members shaped like the collector's output; anything else (absolute paths, "..", odd names, links, huge
    files) is skipped."""
    out = []
    for info in z.infolist():
        name = info.filename
        if info.is_dir() or name == "out/summary.csv":
            continue
        if not MEMBER.fullmatch(name) or info.file_size > MAX_MEMBER:
            print(f"    ! skipped zip member {name!r}")
            continue
        if (info.external_attr >> 16) & 0o170000 == 0o120000:  # a symlink
            print(f"    ! skipped symlink {name!r}")
            continue
        out.append(info)
    return out


def docx_text(path: Path) -> str:
    """Paragraph text of a .docx (word/document.xml), read with regular expressions – no XML entity expansion."""
    try:
        with zipfile.ZipFile(path) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > MAX_XML:
                return ""
            xml = z.read(info).decode("utf-8", errors="replace")
    except (KeyError, zipfile.BadZipFile, OSError):
        return ""
    paras = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        cells = re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", p, re.S)
        line = html.unescape("".join(cells)).strip()
        if line:
            paras.append(line)
    return "\n".join(paras)


# a heading opens with 一、 （一） 1、 1． or "1." not followed by a digit (2520.96 亿元 is a figure, not a heading)
_HEADING = re.compile(r"^\s*(?:[一二三四五六七八九十]+、|（[一二三四五六七八九十]+）|\(\s*[一二三四五六七八九十]+\s*\)|\d+(?:[、．]|\.(?!\d))|注[:：])")
_CJK_OR_DIGIT = re.compile(r"[\u4e00-\u9fff0-9（(“%‰.]")


def _width(s: str) -> float:
    """How wide a line is printed: a Latin letter, digit or space takes about half a Chinese character."""
    return sum(0.5 if ord(ch) < 0x2E80 else 1 for ch in s)


def reflow(page: str) -> str:
    """Join the lines of a PDF page that the layout wrapped in mid-sentence. A PDF breaks prose wherever the line is
    full ("第二产" / "业增加值 1888.89 亿元"), and the bulletin parser ends a sentence at every line break, so a key
    word cut in two is missed and a later sentence with the same words (a sector's own 第二产业增加值) is read instead.
    A line is joined to the next when it is about as wide as the page's full lines, does not end a sentence, holds no
    run of figures set apart like a table row, and the next line does not open a heading. Some PDFs give every text
    fragment a line of its own (全年实现生产总值（ / GDP / ） / 2439.33亿元); on such a page any break that does not end
    a sentence is joined."""
    lines = [x.strip() for x in page.split("\n")]
    widths = sorted(_width(x) for x in lines if x)
    if not widths:
        return page
    fragments = widths[len(widths) // 2] <= 4
    full = widths[int(len(widths) * 0.75)] if len(widths) >= 5 else widths[-1]
    table = re.compile(r"(?:\d[\d.,%]*\s+){3,}")
    out, last = [], ""
    for s in lines:
        if not s:
            if not fragments:
                out.append(s)
                last = ""
            continue
        joinable = (out and last and last[-1] not in "。！？!?；;：:" and not _HEADING.match(s)
                    and (fragments or (_width(last) >= 0.8 * full and not table.search(last) and _CJK_OR_DIGIT.match(s))))
        if joinable:
            out[-1] += s
        else:
            out.append(s)
        last = s
    return "\n".join(out)


def pdf_text(path: Path) -> str:
    """Text of a .pdf if the optional pypdf package is installed, else "": each page's lines rejoined where the
    layout wrapped them in mid-sentence (reflow)."""
    try:
        from pypdf import PdfReader  # optional
    except ImportError:
        return ""
    try:
        reader = PdfReader(str(path))
        return "\n".join(reflow(page.extract_text() or "") for page in reader.pages[:80])
    except Exception as exc:  # noqa: BLE001 - a broken PDF is just unreadable data
        print(f"    ! {path.name}: {exc}")
        return ""


_BUREAU = re.compile(r"(?:来源|发布机构|发布单位|信息来源)[:：]\s*([一-鿿（）()]{2,30}?(?:统计局|调查队|人民政府|政府办公室|"
                     r"政府办公厅|发展和改革委员会))")
_DATE = re.compile(r"(?:发布时间|发布日期|时间|日期)[:：]\s*(20\d\d[-/年.]\d{1,2}[-/月.]\d{1,2})")


_META = re.compile(r"<meta\s+[^>]*?name=[\"']?([\w:.-]+)[\"']?[^>]*?content=[\"']([^\"']*)[\"']", re.I)


def _ymd(s: str) -> str | None:
    m = re.search(r"(20\d\d)[-/年.](\d{1,2})[-/月.](\d{1,2})", s or "")
    return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def page_meta(text: str, page_html: str = "") -> dict:
    """Bureau and posting date of a government page: as printed ("来源：XX市统计局", "发布时间：2025-03-20"), else from
    the <meta> tags of the usual government CMS (ContentSource, SiteName; PubDate). Scripts are never run, so a
    "来源" written by document.write is only found through the meta tags."""
    meta = {k.lower(): v.strip() for k, v in _META.findall(page_html[:20000])}
    b = _BUREAU.search(text)
    d = _DATE.search(text)
    bureau = b[1] if b else (meta.get("contentsource") or meta.get("source") or meta.get("sitename") or None)
    published = _ymd(d[1]) if d else _ymd(meta.get("pubdate") or meta.get("publishdate") or meta.get("firstpublishedtime")
                                         or meta.get("article:published_time") or "")
    return {"bureau": bureau, "published": published}


class LocalBulletins(Source):
    info = SourceInfo(
        id="local_bulletins",
        title="国民经济和社会发展统计公报（2024–2025 年及缺漏年份；各地统计局官方网站，本地采集）",
        publisher="国家统计局；各省、自治区、直辖市统计局；各市（州、盟）统计局（以各页面所注发布机关为准）",
        homepage="https://www.stats.gov.cn/",
        license="政府公开统计资料（统计公报为各级统计局依法公开发布的政府信息）",
        description="项目负责人在中国大陆网络环境下，用本项目的本地采集脚本（tools/local_fetch）经必应/百度检索，"
        "从各地统计局或政府官方网站（gov.cn）下载的统计公报原文页面及其附件，每个文件记录原网址、下载时间与 sha256。"
        "按与中国统计信息网转载件相同的规则逐句提取指标并保留原句；图片不做识别，缺失的数值保持为空。",
        used_for=["城市档案：2024、2025 年经济与人口指标（附原句出处）", "补齐中国统计信息网未转载或只有图片的年份"],
    )

    @property
    def unpacked(self) -> Path:
        return self.raw_dir / "unpacked"

    # -------------------------------------------------- fetch: register and unpack the owner's zips

    def fetch(self, force: bool = False) -> None:
        self.raw_dir.mkdir(parents=True, exist_ok=True)  # the drop folder for the owner's zips
        zips = sorted(self.raw_dir.glob("jiangshan_bulletins_*.zip"))
        if not zips:
            print(f"    no jiangshan_bulletins_*.zip in {self.raw_dir} (run tools/local_fetch on a computer in mainland "
                  "China and copy the zip here); nothing to do")
            return
        manifest = fetch.read_manifest(self.id)
        for zp in zips:
            sha = hashlib.sha256(zp.read_bytes()).hexdigest()
            dest = self.unpacked / zp.stem
            marker = dest / ".sha256"
            if marker.exists() and marker.read_text().strip() == sha and not force:
                continue
            n = 0
            with zipfile.ZipFile(zp) as z:
                for info in safe_members(z):
                    target = dest / info.filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(info) as src:
                        data = src.read(MAX_MEMBER + 1)
                    if len(data) > MAX_MEMBER:
                        continue
                    target.write_bytes(data)
                    n += 1
            atomic_write_text(marker, sha)
            manifest[zp.name] = {"url": f"local:{zp.name}", "sha256": sha, "bytes": zp.stat().st_size,
                                 "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 "note": "collected by tools/local_fetch/fetch_bulletins.py on the owner's computer; "
                                         "per-file URLs and sha256 in out/<year>/<code>/manifest.json"}
            print(f"    {zp.name}: {n} files unpacked")
        atomic_write_text(fetch.manifest_path(self.id), json.dumps(manifest, indent=2, sort_keys=True))

    # -------------------------------------------------- process

    def folders(self) -> dict[tuple[str, int], Path]:
        """(code, year) → the newest collected folder that finished ("done") or, failing that, any folder."""
        best: dict[tuple[str, int], tuple[tuple, Path]] = {}
        roots = [p for p in sorted(self.unpacked.glob("*/out"))] if self.unpacked.exists() else []
        if (self.raw_dir / "out").is_dir():
            roots.append(self.raw_dir / "out")
        for root in roots:
            for mf in root.glob("20[0-9][0-9]/[0-9][0-9][0-9][0-9][0-9][0-9]/manifest.json"):
                try:
                    m = json.loads(mf.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                key = (mf.parent.name, int(mf.parent.parent.name))
                score = (m.get("status") == "done", m.get("finished_at") or "")
                if key not in best or score > best[key][0]:
                    best[key] = (score, mf.parent)
        return {k: v[1] for k, v in best.items()}

    def read_folder(self, folder: Path, code: str, year: int, matcher: PlaceMatcher, tool) -> dict:
        m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        base = {"code": code, "name": matcher.label(code), "year": year, "source": self.id}
        rel = lambda p: (folder / p).relative_to(RAW).as_posix()  # noqa: E731
        files = [f for f in m.get("files", []) if f.get("path") and (folder / f["path"]).exists()]
        media = {"images": [f["final_url"] or f["url"] for f in files if f["role"] in ("image", "known")
                            and not f["path"].endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".wps", ".ofd"))],
                 "attachments": [f["final_url"] or f["url"] for f in files if f["role"] == "attachment"
                                 or (f["role"] == "known" and f["path"].endswith((".pdf", ".doc", ".docx", ".xls",
                                                                                  ".xlsx", ".wps", ".ofd")))]}
        media["images"] += [u for u in m.get("images_not_downloaded") or [] if u not in media["images"]]  # --images needed
        pages = [f for f in files if f["role"] in ("page", "subpage")]
        if m.get("status") != "done" and not files:
            return records.missing_record(base, note=f"本地采集：{m.get('status')}")
        texts, title, meta, doc_file = [], m.get("page_title") or (m.get("chosen") or {}).get("title"), {}, None
        for f in pages:
            raw = (folder / f["path"]).read_bytes()
            page = tool.decode_page(raw, f.get("content_type") or "")
            art = tool.article_text(page)
            texts.append(art["text"])
            if f["role"] == "page":
                meta = page_meta(tool.node_text(tool.parse_tree(page).root), page)
        text = "\n".join(texts)
        used = [rel(f["path"]) for f in pages]
        if records.classify(text, [], []) != "text":
            for f in files:
                if f["role"] not in ("attachment", "known"):
                    continue
                p = folder / f["path"]
                doc = docx_text(p) if p.suffix == ".docx" else pdf_text(p) if p.suffix == ".pdf" else ""
                # a PDF whose fonts carry no usable encoding reads as noise (广东 2023): it counts as the bulletin's text only
                # when the words of a bulletin are in it and at least one figure can be read from it
                if (records.classify(doc, [], []) == "text" and re.search(r"生产总值|统计公报|常住人口", doc)
                        and bulletin.fields_found(bulletin.parse_fields(doc, year))):
                    text, used, doc_file = doc, used + [rel(f["path"])], f
                    break
        if not meta.get("bureau") and title:  # "…统计公报 - 国家统计局", "…_石家庄市统计局"
            tail = re.split(r"\s*[-_|—]\s*", title)[-1]
            if re.fullmatch(r"[\u4e00-\u9fff]{2,20}(?:统计局|调查队|人民政府)", tail):
                meta["bureau"] = tail
        if doc_file and not meta.get("bureau"):   # and its bureau is the one it prints under the title, or at its end:
            flat = re.sub(r"\s+", "", text)         # this place's own 统计局, and the national survey team when it signs too
            own = re.escape(base["name"][:2])
            for part in (flat[:400], flat[-600:]):
                found = list(dict.fromkeys(m.group(0) for m in re.finditer(
                    rf"{own}[\u4e00-\u9fff]{{0,8}}?统计局|国家统计局{own}[\u4e00-\u9fff]{{0,4}}?调查队",
                    re.sub(r"统计公报|情况公报|国民经济和社会发展", "|", part))))
                if found:
                    meta["bureau"] = "、".join(found[:2])
                    break
        if doc_file and not meta.get("bureau"):   # a document that signs nowhere: the government site that published it,
            host = urlparse(doc_file.get("final_url") or doc_file["url"]).hostname or ""     # said as such
            if host.endswith(".gov.cn"):
                who = "统计局" if host.split(".")[0] in ("tj", "tjj") else "人民政府"
                meta["bureau"] = f"{base['name']}{who}（文件未署名，据发布网站 {host}）"
        if doc_file and not title:     # a document fetched on its own (a known attachment): its title is its own first heading
            head = re.search(r"(?:20\d\d年)?[^。：:，,—]{0,30}?统计公报", re.sub(r"\s+", "", text[:800]))
            title = head[0] if head else None
        page_url = next((f.get("final_url") or f["url"] for f in pages if f["role"] == "page"), None)
        if not page_url and doc_file:  # the numbers come from this document: its address is the source
            page_url = doc_file.get("final_url") or doc_file["url"]
        rec = records.build_record(
            base, url=page_url or (m.get("chosen") or {}).get("url"), title=title, bureau=meta.get("bureau"),
            published=meta.get("published"), text=text, media=media,
            files=used + [rel("manifest.json")], names=matcher.names)
        rec["local"] = {"engine": m.get("engine"), "query": m.get("query"), "status": m.get("status"),
                        "fetched_at": next((f.get("fetched_at") for f in pages), None),
                        "page_title_match": m.get("page_title_match"),
                        "folder": folder.relative_to(RAW).as_posix()}
        return rec

    def process(self) -> dict:
        matcher = PlaceMatcher()
        units = set(bulletin_units(matcher.names))
        tool = _tool()
        by_year: dict[int, list[dict]] = {}
        for (code, year), folder in sorted(self.folders().items()):
            if code not in units:
                continue
            by_year.setdefault(year, []).append(self.read_folder(folder, code, year, matcher, tool))
        records.save_source_years(self.id, by_year)
        summary = records.write_outputs(matcher)
        return {
            "vintage": "统计公报（本地采集）" + (f" {min(by_year)}–{max(by_year)}" if by_year else "：尚无"),
            "years": sorted(by_year),
            "coverage": {str(y): records.status_counts(r) for y, r in sorted(by_year.items())},
            "outputs": summary,
            "_files": sorted(p.name for p in self.raw_dir.glob("jiangshan_bulletins_*.zip")),
        }
