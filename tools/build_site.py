"""Build the public beta website into web/ (docs/plans/2026-11-30-public-beta.md).

The beta is the design-freeze prototype in its site mode: the same page and the same data, with the page marked so it
shows only the app (the phone app on narrow screens, one desktop screen at a time on wide ones) and never the design
review around it. One code base: the prototype stays the design document, this only packages it.

    python3 tools/build_site.py            -> web/  (not committed; GitHub Actions builds and publishes it)
    python3 tools/build_site.py <out dir>

What goes in: the page and the data files it fetches. What stays out: pride.json (provenance kept in the repository,
not fetched by the page) and plates.json (already folded into cityview.json).

For search engines and link previews (docs/plans/2026-12-02-seo-research.md, sections 3 and 4): the page gets a canonical
address, share-card tags, icons and the site's name as structured data; the design review's prose, which site mode only
hid, is taken out (strip_doc) and a short real introduction with plain links takes its place. tools/city_pages.py writes
one page per city and province and a directory, in Chinese and English; robots.txt and sitemap.xml list them. The share
picture and the icons are made once on a machine with a browser (tools/site/make_assets.js) and kept in tools/site/.

Fonts are served from the site itself, not from Google Fonts, which does not load in mainland China. They are the
same fonts (Ma Shan Zheng, Noto Sans SC, Noto Serif SC; SIL Open Font License) as packaged by Fontsource on npm: each
weight is a hundred small files, one per range of characters, and a browser fetches only the files whose characters
the page shows. The packages are read from FONTS_DIR (a folder holding fontsource-<name>-<version>/package/) when it
is set, else downloaded from the npm registry into tools/.font-cache/.

No flash of a stand-in typeface (owner, 2026-12-05). Fontsource's files are cut by how common a character is, not by
what this page says, so the first screen alone pulled about a hundred of them (4.7 MB, more than the map's data). So
the build also makes "core" files that hold exactly the characters the app's own words and the place names use, in four
small groups (the loading screen; the first screen; place names; every other word of the app), for each weight. They
come from Google Fonts' subsetting service (the same OFL fonts), fetched once on the build machine and served from
this site; a character outside them still finds its Fontsource file. If the service cannot be reached the site is
built without them and works as before, only heavier. The files sit in fonts/<version>/ and fonts/core-<hash>/ so
they can be cached for a year (vercel.json); the brush and serif faces wait briefly for their file rather than show a
stand-in first (font-display: block; body text keeps swap, so it is always readable); the loading screen's file is
preloaded; and the page holds the loader until the first screen's fonts are in (fontsGate in the page).
"""
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import time
import urllib.request
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_pages  # noqa: E402
import person_pages  # noqa: E402
SRC = os.path.join(ROOT, "explorations", "design-freeze")
DATA = ["cities.json", "cityview.json", "daily.json", "dem.json", "dem.png", "flows.json", "geo.json", "lc.png", "lc2.png", "nation.json",
        "people.json", "pool.json", "provinces.json", "realm.json", "search.json", "transport.json", "world.json", "world_land.json"]
# the terrain and land-cover pictures are numbers stored as pixels (height = red * 256 + green): the site serves them as
# lossless WebP, the very same pixels in about two thirds of the bytes (checked pixel for pixel on every build)
WEBP = ["dem.png", "lc.png", "lc2.png"]
try:        # a build machine without Pillow (Vercel's, if its install step fails) ships the PNGs: the same pixels, larger
    import PIL.Image  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False
SHELL_LATER = ["people.json", "pool.json", "realm.json"]    # fetched only when a person, a card draw or the year ruler is opened: kept then, not ahead
FONTS = {"ma-shan-zheng": [400], "noto-sans-sc": [300, 400, 500, 700], "noto-serif-sc": [400, 600, 900]}   # what the page asks Google for
FONT_VERSION = "5.3.1"
# English sets the brush places in EB Garamond (owner 2026-12-10). Latin only, so it skips the core files and the
# trimming they do: fonts/latin.css holds its latin and latin-ext files, loaded by the map and by the English pages.
LATIN_FONTS = {"eb-garamond": ["500", "600", "500-italic"]}
BLOCK_FACES = ("Ma Shan Zheng", "Noto Serif SC")    # font-display: block (a moment blank, never a stand-in); the rest swap
LOADER_WORDS = "图鉴正在展开地图…两千年四千多位古人走过这张图"   # the loading screen, in the brush font: its file is preloaded
# 5.35: the first-second posters (tools/site/make_posters.js), one per language and screen width, served from poster/
POSTERS = [f"poster-{l}-{f}.webp" for l in ("zh", "en") for f in ("phone", "desk")]
POSTER_PEOPLE = (4000, 5000)   # the loading screen says "四千多位古人 / over four thousand lives": data/people.json must agree
GOOGLE_NAME = {"ma-shan-zheng": "Ma Shan Zheng", "noto-sans-sc": "Noto Sans SC", "noto-serif-sc": "Noto Serif SC"}
# the functions that write the app's first screen: their text holds every character it can show (same list as fontsEarly)
FIRST_SCREEN = ["mOnboardHTML", "obPhoneEN", "mTabsHTML", "mPeekHTML", "renderOb16", "obDeskHTML", "START_PEOPLE"]   # START_PEOPLE: the start cards' names (5.35)
ASCII = "".join(chr(c) for c in range(0x20, 0x7f))
WOFF2_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
GOOGLE = re.compile(r'<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>\s*|<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">')
TITLE = "江山图鉴 · 千里江山里的中国城市"
DESCRIPTION = "一张千里江山画风的中国城市地图：338 座城的人口、收入、产业和山水，每个数字都能点回官方原文。公测版。"
# for share cards, which mostly travel abroad first (owner, 2026-12-02); the title stays Chinese
EN_TITLE = "Jiangshan Atlas · China's 338 cities on a Song-dynasty landscape"
EN_DESCRIPTION = ("A map of China's 338 cities in the style of the Song painting A Thousand Li of Rivers and Mountains: population, "
                  "income, heritage and people of the past, with the official source sentence one tap away. Inspired by "
                  "Andrej Karpathy's usaciv.")
# the MIT notice of the code this site adapts travels with the page (MIT: "included in all copies or substantial portions")
MIT_NOTE = ("<!-- Jiangshan Atlas (https://www.chinamap.app) adapts usaciv by Andrej Karpathy (https://karpathy.ai/usaciv). "
            "MIT License: Copyright (c) 2026 Andrej Karpathy; portions copyright (c) 2026 China-gmap contributors. "
            "Full text: https://github.com/WinterDDo/China-gmap/blob/main/LICENSE -->\n")
SITE = city_pages.SITE
STATIC = ["favicon.svg", "favicon-48.png", "apple-touch-icon.png", "og.png",      # tools/site/, made by make_assets.js
          "icon-192.png", "icon-512.png", "icon-maskable-512.png"]
# Google Search Console ownership file, from the owner's account (2026-12-02). Google re-checks it: never remove it.
VERIFY = ["googled055182380f8d78e.html"]
PRIVATE = ["stats.html"]   # the owner's visit dashboard: not linked, not in the sitemap, not counted (docs/plans/2026-12-05-own-analytics.md)
HEAD_EXTRA = MIT_NOTE + city_pages.VISIT_COUNT + f"""<link rel="canonical" href="{SITE}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="江山图鉴">
<meta property="og:title" content="江山图鉴 · Jiangshan Atlas">
<meta property="og:description" content="{EN_DESCRIPTION}">
<meta property="og:url" content="{SITE}/">
<meta property="og:image" content="{SITE}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="江山图鉴 · Jiangshan Atlas — chinamap.app">
<meta property="og:locale" content="zh_CN">
<meta property="og:locale:alternate" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{EN_TITLE}">
<meta name="twitter:description" content="{EN_DESCRIPTION}">
<meta name="twitter:image" content="{SITE}/og.png">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon-48.png" sizes="48x48" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta name="apple-mobile-web-app-title" content="江山图鉴">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "江山图鉴",
                                                "alternateName": "Jiangshan Atlas", "url": SITE + "/", "inLanguage": ["zh-CN", "en"]},
                                               ensure_ascii=False)}</script>
<style>.site-intro {{ position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap; border: 0; }}
.site-intro:focus-within {{ position: fixed; z-index: 2000; left: 8px; right: 8px; bottom: 8px; width: auto; height: auto; max-height: 60vh; margin: 0; padding: 12px 16px; overflow: auto; clip: auto; clip-path: none; white-space: normal; background: #fbf6ea; color: #2b231d; border-radius: 14px; box-shadow: 0 10px 24px -10px rgba(60,40,20,.5); font: 14px/1.6 sans-serif; }}
.site-intro a {{ color: #b23a2b; margin-right: 6px; }}</style>
"""


class _Tree(HTMLParser):
    """Elements of one well-formed HTML fragment with their source offsets: [tag, attrs, children, start, open_end, close_start, end]."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text, self.lines = text, [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
        self.root = [None, {}, [], 0, 0, len(text), len(text)]
        self.stack = [self.root]
        self.feed(text)
        self.close()
        assert len(self.stack) == 1, f"unclosed <{self.stack[-1][0]}> in the design document"

    def _at(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        start = self._at()
        node = [tag, dict(attrs), [], start, start + len(self.get_starttag_text()), None, None]
        self.stack[-1][2].append(node)
        if tag in self.VOID:
            node[5] = node[6] = node[4]
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        start = self._at()
        end = start + len(self.get_starttag_text())
        self.stack[-1][2].append([tag, dict(attrs), [], start, end, end, end])

    def handle_endtag(self, tag):
        at = self._at()
        assert any(n[0] == tag for n in self.stack[1:]), f"</{tag}> with nothing to close in the design document"
        while self.stack[-1][0] != tag:          # a <p> left open (the lede) ends where its parent ends, as in a browser
            node = self.stack.pop()
            node[5] = node[6] = at
        node = self.stack.pop()
        node[5], node[6] = at, self.text.index(">", at) + 1


def strip_doc(src):
    """The design document without its prose: the review text that site mode only hid with CSS goes.

    Kept: every app screen whole (.screen, .app, [data-app], [data-map]), and outside them only the elements the script looks up (data
    attributes other than translations, ids), as empty shells, so the app runs exactly as before. Dropped: all text
    outside the screens (the header with its version and status, section titles, notes, captions, the questions for the
    owner, the footer) and the panels that only render design review (scores, language simulator, table of contents).
    The empty `.lede` stays because the script writes a load error into it."""
    start = src.index('<div class="doc">')
    tree = _Tree(src[start:])
    doc = tree.root[2][0]
    text = tree.text

    def hook(a):
        return "id" in a or any(k.startswith("data-") and k not in ("data-t", "data-t-ph") for k in a)

    def emit(n):
        tag, a, kids = n[0], n[1], n[2]
        if tag == "header" and "doc-head" in a.get("class", ""):
            return '<p class="lede" data-lede hidden></p>'
        if tag == "footer" or any(k in a for k in ("data-mscore", "data-dscore", "data-langsec", "data-toc")):
            return ""
        if "data-app" in a or "data-map" in a or {"screen", "app"} & set(a.get("class", "").split()):
            return text[n[3]:n[6]]
        inner = "".join(emit(k) for k in kids)
        if not inner and not hook(a):
            return ""
        return text[n[3]:n[4]] + inner + text[n[5]:n[6]]

    out = emit(doc)
    return prune_strings(src[:start] + out + src[start + doc[6]:])


ENTRY = re.compile(r'(?<![\w$])([A-Za-z_$][\w$]*): \[("(?:[^"\\]|\\.)*"), ("(?:[^"\\]|\\.)*")\],?[ \t]*')


def prune_strings(body):
    """The script's copy of the review text: translations that only the removed elements used (data-t), and the review's
    table of contents. A translation stays whenever its key appears anywhere else in the page."""
    spans = []
    for m in re.finditer(r"const T = \{|Object\.assign\(T, \{", body):
        i, depth = m.end() - 1, 0
        while True:
            ch = body[i]
            if ch == '"':
                i += 1
                while body[i] != '"':
                    i += 2 if body[i] == "\\" else 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        spans.append((m.end(), i))
    assert spans, "the prototype's translations (const T) were not found"
    cuts = [e.span() for a, z in spans for e in ENTRY.finditer(body, a, z)
            if len(re.findall(rf"(?<![\w$]){re.escape(e.group(1))}(?![\w$])", body)) == 1]
    out, last = [], 0
    for a, z in cuts:
        out.append(body[last:a])
        last = z
    body = "".join(out) + body[last:]
    body, n = re.subn(r"const TOC = \[\[.*?\]\];", "const TOC = [];", body, count=1, flags=re.S)
    assert n == 1, "the review's table of contents (const TOC) was not found"
    return body


def page(src_html, webp_too=None, intro=""):
    """The prototype's page, marked for site mode, with a proper document head."""
    webp_too = HAVE_PIL if webp_too is None else webp_too
    body = re.sub(r"<title>[^<]*</title>", "", src_html, count=1)
    body = re.sub(r'<meta charset="utf-8">\s*', "", body, count=1)
    body = re.sub(r'<meta name="viewport"[^>]*>\s*', "", body, count=1)
    assert "data-site" in body, "the prototype has no site mode"
    for f in WEBP:
        assert body.count(f'"data/{f}"') == 1, f
        if webp_too:
            body = body.replace(f'"data/{f}"', f'"data/{f[:-4]}.webp"')
    body, n = GOOGLE.subn("", body)
    assert n == 3, f"expected Google Fonts' two preconnects and one stylesheet, found {n}"
    body = strip_doc(body)
    body = body.replace('<div class="doc">', intro + '<div class="doc">', 1)
    head = ("<!doctype html>\n<html lang=\"zh-CN\" data-site>\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            f"<title>{TITLE}</title>\n<meta name=\"description\" content=\"{DESCRIPTION}\">\n" + HEAD_EXTRA + poster_head(src_html) +
            "<link rel=\"stylesheet\" href=\"fonts/fonts.css\">\n<link rel=\"stylesheet\" href=\"fonts/latin.css\">\n")
    return head + body


def poster_head(src_html):
    """A small script for the page's head (5.35): it picks the language the page will pick (the page's own rule, copied
    out of it here so there is one source) and the phone or desk form (the page's own breakpoint), marks the page with
    data-still, and asks for that poster first, before the page's 800 KB have been read."""
    def grab(pattern):
        m = re.search(pattern, src_html, re.S)
        assert m, f"the page's language rule changed shape: {pattern[:40]}"
        return m.group(0)
    rule = "".join([grab(r"const LANGKEY = [^\n]*\n"), grab(r"const ZH_TZ = [^\n]*\n"),
                    grab(r"function langSignals\(\) \{.*?\n  return \{[^\n]*\}; \}\n"),
                    grab(r"function pickLang\(sig, saved\) \{.*?return \[\"en\", \"overseas\"\]; \}\n")])
    wide = re.search(r'const SITE_WIDE = \(\) => matchMedia\("(\(min-width: \d+px\))"\)', src_html)
    assert wide, "the page's wide-screen breakpoint (SITE_WIDE) changed shape"
    return ("<script>(function () {\n" + rule +
            "let saved = null; try { saved = localStorage.getItem(LANGKEY); } catch (e) { }\n"
            f"const l = pickLang(langSignals(), saved)[0], f = matchMedia(\"{wide.group(1)}\").matches ? \"desk\" : \"phone\";\n"
            "document.documentElement.setAttribute(\"data-still\", l + \"-\" + f);\n"
            "const k = document.createElement(\"link\"); k.rel = \"preload\"; k.as = \"image\"; k.href = \"poster/poster-\" + l + \"-\" + f + \".webp\"; k.fetchPriority = \"high\"; document.head.appendChild(k);\n"
            "})();</script>\n")


def font_faces(css_path, family, chars):
    """The @font-face blocks (with their comment) of one family whose unicode-range holds any of these characters."""
    blocks = re.findall(r"/\*[^*]*\*/\s*@font-face \{[^}]*\}", open(css_path, encoding="utf-8").read())
    codes = {ord(ch) for ch in chars}
    keep = []
    for b in blocks:
        if f"'{family}'" not in b:
            continue
        ranges = re.search(r"unicode-range:\s*([^;]+);", b).group(1)
        for r in ranges.split(","):
            lo, _, hi = r.strip()[2:].partition("-")
            if any(int(lo, 16) <= c <= int(hi or lo, 16) for c in codes):
                keep.append(b)
                break
    return keep


def wide(text):
    """The characters of a text that are not plain ASCII (Chinese, full-width punctuation, arrows, dots)."""
    return {ch for ch in text if ord(ch) > 0x7e and not ch.isspace() and ord(ch) < 0xd800}


def core_groups(page_html):
    """The four groups of characters the core font files hold, each a sorted string; later groups leave out earlier ones."""
    first = ""
    for name in FIRST_SCREEN:
        m = re.search(r"(?:function " + name + r"\(|const " + name + r" = ).*?(?=\n(?:async )?function |\nconst |\n/\*)", page_html, flags=re.S)
        assert m, f"the first screen's function {name} was not found in the page"
        first += m.group(0)
    cities = json.load(open(os.path.join(SRC, "data", "cities.json"), encoding="utf-8"))
    provs = json.load(open(os.path.join(SRC, "data", "provinces.json"), encoding="utf-8"))
    names = "".join(c["n"] + (c.get("full") or "") for c in cities) + json.dumps(provs, ensure_ascii=False)
    seen, groups = set(), []
    for chars in [wide(LOADER_WORDS), wide(first) | set(ASCII) - {" "}, wide(names), wide(page_html)]:
        g = sorted(chars - seen)
        seen |= set(g)
        groups.append("".join(g))
    return groups


def unicode_range(chars):
    codes, out = sorted({ord(c) for c in chars}), []
    i = 0
    while i < len(codes):
        j = i
        while j + 1 < len(codes) and codes[j + 1] == codes[j] + 1:
            j += 1
        out.append(f"U+{codes[i]:x}" + (f"-{codes[j]:x}" if j > i else ""))
        i = j + 1
    return ",".join(out)


def google_subset(family, weight, text):
    """One woff2 file of this face holding exactly these characters, from Google Fonts' subsetting service (cached)."""
    key = hashlib.sha256(f"{family}|{weight}|{text}".encode()).hexdigest()[:16]
    cache = os.path.join(ROOT, "tools", ".font-cache", "core", key + ".woff2")
    if os.path.exists(cache):
        return open(cache, "rb").read()
    import urllib.parse
    fam = family.replace(" ", "+") + ("" if family == "Ma Shan Zheng" else f":wght@{weight}")
    url = f"https://fonts.googleapis.com/css2?family={fam}&text={urllib.parse.quote(text, safe='')}"
    req = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": WOFF2_UA}), timeout=60).read()
    css = req(url).decode()
    files = re.findall(r"url\((https://[^)]+)\) format\('woff2'\)", css)
    assert len(files) == 1, f"expected one woff2 file for {family} {weight}, got {css[:200]}"
    data = req(files[0])
    assert data[:4] == b"wOF2", f"{family} {weight}: not a woff2 file"
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    open(cache, "wb").write(data)
    return data


def core_fonts(out, page_html, chunk=400):
    """fonts/core-<hash>/: the core files, and their @font-face rules added after Fontsource's, so they are tried first.
    Returns the loading screen's brush file (to preload), or None when the service could not be reached."""
    groups = core_groups(page_html)
    tag = "core-" + hashlib.sha256("|".join(groups).encode()).hexdigest()[:10]
    css, loader = [], None
    try:
        for name, weights in FONTS.items():
            family = GOOGLE_NAME[name]
            for w in weights:
                for gi, g in enumerate(groups):
                    for k in range(0, len(g), chunk):
                        part = g[k:k + chunk]
                        data = google_subset(family, w, part)
                        f = f"{name}-{w}-{gi}{k // chunk}.woff2"
                        os.makedirs(os.path.join(out, "fonts", tag), exist_ok=True)
                        open(os.path.join(out, "fonts", tag, f), "wb").write(data)
                        display = "block" if family in BLOCK_FACES else "swap"
                        css.append(f"@font-face {{\n  font-family: '{family}';\n  font-style: normal;\n  font-display: {display};\n"
                                   f"  font-weight: {w};\n  src: url({tag}/{f}) format('woff2');\n  unicode-range: {unicode_range(part)};\n}}\n")
                        if gi == 0 and name == "ma-shan-zheng":
                            loader = f"{tag}/{f}"
    except Exception as e:                  # no network, or the service changed: the site still works on Fontsource's files
        print("core font files skipped:", e)
        shutil.rmtree(os.path.join(out, "fonts", tag), ignore_errors=True)
        return None
    # Fontsource's rules give up the core characters: a browser asked to load a font for some text fetches every file
    # whose range touches it, so overlapping ranges would still pull the big files
    path = os.path.join(out, "fonts", "fonts.css")
    core = {ord(c) for g in groups for c in g}
    def trim(m):
        codes = set()
        for r in m.group(1).split(","):
            lo, _, hi = r.strip()[2:].partition("-")
            codes.update(range(int(lo, 16), int(hi or lo, 16) + 1))
        left = "".join(chr(c) for c in sorted(codes - core))
        return f"unicode-range: {unicode_range(left)};" if left else "unicode-range: U+10FFFF;"
    text = re.sub(r"unicode-range:\s*([^;]+);", trim, open(path, encoding="utf-8").read())
    open(path, "w", encoding="utf-8").write(text)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n/* core files: exactly the characters this site writes (made by tools/build_site.py from Google Fonts' "
                 "subsetting service; same fonts, SIL Open Font License 1.1). Declared last, so tried first. */\n" + "\n".join(css))
    print(f"core font files: {len(css)} in fonts/{tag}, {sum(len(g) for g in groups)} characters in groups of {[len(g) for g in groups]}")
    return loader


def preload_loader_fonts(out, loader):
    """Preload, in the page's head, the brush font's file for the loading screen's words: they show first."""
    files = [loader] if loader else []
    links = "".join(f'<link rel="preload" href="fonts/{f}" as="font" type="font/woff2" crossorigin>\n' for f in files)
    p = os.path.join(out, "index.html")
    html = open(p, encoding="utf-8").read()
    anchor = '<link rel="stylesheet" href="fonts/fonts.css">\n'
    assert html.count(anchor) == 1
    open(p, "w", encoding="utf-8").write(html.replace(anchor, links + anchor, 1))
    return len(files)


def brush_css(out, chars):
    """fonts/brush.css: only the brush font's files that hold a character the plain pages write in it (a few dozen)."""
    src = os.path.join(out, "fonts", "fonts.css")
    keep = font_faces(src, "Ma Shan Zheng", chars)
    open(os.path.join(out, "fonts", "brush.css"), "w", encoding="utf-8").write(
        "/* Ma Shan Zheng (SIL Open Font License 1.1), only the files the city pages need; made by tools/build_site.py */\n" + "\n".join(keep))
    return len(keep)


def manifest():
    """manifest.webmanifest: what a phone needs to put the site on its home screen as an app (2026-12-05): name, icons,
    opens full screen at the map, in the paper colour of the loading screen."""
    return json.dumps({
        "name": "江山图鉴 · Jiangshan Atlas", "short_name": "江山图鉴", "lang": "zh-CN",
        "description": DESCRIPTION, "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#efe4ca", "theme_color": "#e8dcc0",
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    }, ensure_ascii=False, indent=1) + "\n"


def service_worker(out):
    """sw.js: tools/site/sw.js with this build's fingerprint and the files the page fetches as it starts (its shell).
    The fingerprint changes whenever the page or one of those files does, and a phone then fetches the new build."""
    shell = ["index.html"] + [f"data/{f[:-4]}.webp" if f in WEBP and HAVE_PIL else f"data/{f}" for f in DATA
                              if f not in SHELL_LATER]
    shell = [f for f in shell if os.path.exists(os.path.join(out, f))]
    h = hashlib.sha256()
    for f in shell:
        h.update(f.encode() + open(os.path.join(out, f), "rb").read())
    src = open(os.path.join(ROOT, "tools", "site", "sw.js"), encoding="utf-8").read()
    assert src.count('"__BUILD__"') == 1 and src.count("__SHELL__") == 1
    js = src.replace('"__BUILD__"', json.dumps(h.hexdigest()[:12])).replace("__SHELL__", json.dumps(shell))
    open(os.path.join(out, "sw.js"), "w", encoding="utf-8").write(js)
    return len(shell)


def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


def sitemap(pages):
    """Every indexable address, each language version listing the others (sitemaps.org, Google's hreflang extension)."""
    rows = [f"<url><loc>{SITE}/</loc></url>", f"<url><loc>{SITE}/about.html</loc></url>"]
    for path, alts, indexable in pages:
        if not indexable:
            continue
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{city_pages.HREFLANG[l]}" href="{SITE}{p}"/>' for l, p in alts.items())
        links += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{alts["zh"]}"/>'
        rows.append(f"<url><loc>{SITE}{path}</loc>{links}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def webp(src, dst):
    """A lossless WebP of a PNG, refused unless every pixel comes back the same."""
    from PIL import Image
    im = Image.open(src)
    im.save(dst, "WEBP", lossless=True, quality=100, method=6)
    back = Image.open(dst).convert(im.mode)
    assert back.size == im.size and back.tobytes() == im.tobytes(), f"{src}: the WebP is not the same picture"


def font_package(name):
    """The unpacked Fontsource package for one font: FONTS_DIR, or the npm registry by way of tools/.font-cache."""
    folder = f"fontsource-{name}-{FONT_VERSION}"
    for base in [os.environ.get("FONTS_DIR"), os.path.join(ROOT, "tools", ".font-cache")]:
        if base and os.path.isdir(os.path.join(base, folder, "package")):
            return os.path.join(base, folder, "package")
    cache = os.path.join(ROOT, "tools", ".font-cache", folder)
    url = f"https://registry.npmjs.org/@fontsource/{name}/-/{name}-{FONT_VERSION}.tgz"
    print("downloading", url)
    raw = urllib.request.urlopen(url, timeout=120).read()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        t.extractall(cache, filter="data")      # font files and CSS only; the data filter refuses links and paths outside
    return os.path.join(cache, "package")


def fonts(out):
    """fonts/fonts.css and the woff2 files it names, for the weights the page uses."""
    os.makedirs(os.path.join(out, "fonts", FONT_VERSION), exist_ok=True)
    css, n = [], 0
    for name, weights in FONTS.items():
        pkg = font_package(name)
        for w in weights:
            text = open(os.path.join(pkg, f"{w}.css"), encoding="utf-8").read()
            text = re.sub(r",\s*url\(\./files/[^)]+\.woff\) format\('woff'\)", "", text)     # every browser we serve reads woff2
            for f in re.findall(r"url\(\./files/([^)]+\.woff2)\)", text):
                shutil.copy2(os.path.join(pkg, "files", f), os.path.join(out, "fonts", FONT_VERSION, f))
                n += 1
            if any(f"'{b}'" in text for b in BLOCK_FACES):
                text = text.replace("font-display: swap;", "font-display: block;")
            css.append(text.replace("url(./files/", f"url({FONT_VERSION}/"))
    open(os.path.join(out, "fonts", "fonts.css"), "w", encoding="utf-8").write(
        "/* Ma Shan Zheng, Noto Sans SC, Noto Serif SC: SIL Open Font License 1.1; files from Fontsource (npm) */\n" + "\n".join(css))
    return n


def latin_fonts(out):
    """fonts/latin.css: EB Garamond's latin and latin-ext files (Fontsource), font-display block like the brush it stands in for."""
    os.makedirs(os.path.join(out, "fonts", FONT_VERSION), exist_ok=True)
    css = []
    for name, styles in LATIN_FONTS.items():
        pkg = font_package(name)
        for st in styles:
            text = open(os.path.join(pkg, f"{st}.css"), encoding="utf-8").read()
            for rule in re.findall(r"/\*[^*]*\*/\s*@font-face\s*\{[^}]*\}", text):
                if not re.search(r"/\*[^*]*-(latin|latin-ext)-[^*]*\*/", rule):
                    continue
                rule = re.sub(r",\s*url\(\./files/[^)]+\.woff\) format\('woff'\)", "", rule).replace("font-display: swap;", "font-display: block;")
                for fn in re.findall(r"url\(\./files/([^)]+\.woff2)\)", rule):
                    shutil.copy2(os.path.join(pkg, "files", fn), os.path.join(out, "fonts", FONT_VERSION, fn))
                css.append(rule.replace("url(./files/", f"url({FONT_VERSION}/"))
    open(os.path.join(out, "fonts", "latin.css"), "w", encoding="utf-8").write(
        "/* EB Garamond: SIL Open Font License 1.1; files from Fontsource (npm). English stands it in for the brush. */\n" + "\n".join(css))
    return len(css)


def build(out, with_fonts=True):
    t0 = time.time()
    os.makedirs(os.path.join(out, "data", "counties"), exist_ok=True)     # files are overwritten in place, nothing deleted
    pages, D = city_pages.build(out)                                       # one page per city and province, and a directory
    ppages, PM = person_pages.build(out, D)                                # 古人与我: a page per well-known person, and the hub
    pages += ppages
    n_city = sum(1 for p, _, ok in pages if "/city/" in p)
    print(f"pages: {len(pages)}, of them city pages {n_city}, indexable {sum(ok for p, _, ok in pages if '/city/' in p)}"
          f"{'' if D['satellite'] else ' (no Pillow: the satellite measures are left out, so no ribbons)'}")
    html = open(os.path.join(SRC, "index.html"), encoding="utf-8").read()
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page(html, intro=city_pages.intro_html(D)))
    for f in STATIC + VERIFY + PRIVATE:
        shutil.copy2(os.path.join(ROOT, "tools", "site", f), os.path.join(out, f))
    n_people = len(json.load(open(os.path.join(SRC, "data", "people.json"), encoding="utf-8"))["people"])
    assert POSTER_PEOPLE[0] <= n_people < POSTER_PEOPLE[1], f"people.json has {n_people} people: update the loading screen's words"
    os.makedirs(os.path.join(out, "poster"), exist_ok=True)
    for f in POSTERS:
        shutil.copy2(os.path.join(ROOT, "tools", "site", f), os.path.join(out, "poster", f))
    open(os.path.join(out, "robots.txt"), "w", encoding="utf-8").write(robots())
    open(os.path.join(out, "manifest.webmanifest"), "w", encoding="utf-8").write(manifest())
    open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8").write(sitemap(pages))
    for f in DATA:
        p = os.path.join(SRC, "data", f)
        if f in WEBP and HAVE_PIL:
            webp(p, os.path.join(out, "data", f[:-4] + ".webp"))
        elif os.path.exists(p):           # transport.json waits for the owner's download; the page says so when it is missing
            shutil.copy2(p, os.path.join(out, "data", f))
    for f in sorted(os.listdir(os.path.join(SRC, "data", "counties"))):
        shutil.copy2(os.path.join(SRC, "data", "counties", f), os.path.join(out, "data", "counties", f))
    vd = os.path.join(SRC, "vendor")                  # 5.39: usaciv tile art (MIT), loaded by the map as ES modules
    if os.path.isdir(vd):
        shutil.copytree(vd, os.path.join(out, "vendor"), dirs_exist_ok=True)
    uf = os.path.join(SRC, "data", "underfoot")       # 就在你脚下: one file per city; without them the city page shows no door
    if os.path.isdir(uf):
        os.makedirs(os.path.join(out, "data", "underfoot"), exist_ok=True)
        for f in sorted(os.listdir(uf)):
            shutil.copy2(os.path.join(uf, f), os.path.join(out, "data", "underfoot", f))
    about = open(os.path.join(ROOT, "tools", "site", "about.html"), encoding="utf-8").read()       # sources, licences, privacy
    open(os.path.join(out, "about.html"), "w", encoding="utf-8").write(about.replace("</head>", city_pages.VISIT_COUNT + "</head>", 1))
    # the world preview (path 丙): its own page, counted like the others; not in the sitemap or linked from the map yet
    world = open(os.path.join(ROOT, "tools", "site", "world.html"), encoding="utf-8").read()
    open(os.path.join(out, "world.html"), "w", encoding="utf-8").write(world.replace("</head>", city_pages.VISIT_COUNT + "</head>", 1))
    if with_fonts:
        print("font files:", fonts(out))
        print("latin font rules:", latin_fonts(out))
        print("brush font files for the plain pages:", brush_css(out, city_pages.brush_chars(D) | person_pages.brush_chars(PM)))
        loader = core_fonts(out, open(os.path.join(out, "index.html"), encoding="utf-8").read())
        print("brush font files preloaded for the loading screen:", preload_loader_fonts(out, loader))
    else:                 # the plain pages still find their stylesheet; they fall back to the system's brush-like fonts
        os.makedirs(os.path.join(out, "fonts"), exist_ok=True)
        open(os.path.join(out, "fonts", "brush.css"), "w", encoding="utf-8").write("/* built without fonts */\n")
        open(os.path.join(out, "fonts", "latin.css"), "w", encoding="utf-8").write("/* built without fonts */\n")
    print("service worker shell files:", service_worker(out))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs)
    print(f"web site in {out}: {size / 1e6:.1f} MB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "web"))
