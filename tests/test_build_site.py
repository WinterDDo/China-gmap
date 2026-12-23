"""tools/build_site.py: the public beta is the prototype in site mode, with every data file the page asks for;
tools/city_pages.py: one plain page per city and province, in Chinese and English, for search engines and links."""
import json
import posixpath
import re
import sys
import xml.etree.ElementTree as ET

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import build_site  # noqa: E402
import city_pages  # noqa: E402

SITE = "https://www.chinamap.app"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_site.build(str(out), with_fonts=False)      # fonts come from the network or a local copy; see the next test
    return out


def text_of(path):
    return path.read_text(encoding="utf-8")


def plain_pages(site):
    """Every page tools/city_pages.py writes: (address path, file)."""
    return [("/" + str(p.parent.relative_to(site)) + "/", p) for lang in ("zh", "en") for p in (site / lang).rglob("index.html")]


def test_the_site_holds_the_page_in_site_mode_and_every_file_it_fetches(site):
    html = text_of(site / "index.html")
    assert html.startswith("<!doctype html>\n<html lang=\"zh-CN\" data-site>")
    assert "fonts.googleapis.com" not in html and 'href="fonts/fonts.css"' in html     # Google Fonts does not load in mainland China
    assert html.count("<title>") == 1 and "设计定稿" not in html.split("</title>")[0]
    asked = set(re.findall(r'"data/([a-z0-9_.]+)"', html))
    assert {f for f in asked if f.endswith(".png")} == set(), "the terrain pictures are served as WebP"
    asked = {f[:-5] + ".png" if f.endswith(".webp") else f for f in asked}
    missing = {f for f in asked if f != "transport.json"} - set(build_site.DATA)
    assert not missing, f"the page fetches files the site leaves out: {missing}"
    for f in build_site.DATA:
        if f != "transport.json":       # waits for the owner's download (STATUS.md); the page says so when it is missing
            served = f[:-4] + ".webp" if f in build_site.WEBP else f
            assert (site / "data" / served).stat().st_size > 0, served
    assert len(list((site / "data" / "counties").glob("*.json"))) >= 30
    # an about page with every source and licence, linked from the app
    about = text_of(site / "about.html")
    assert 'href="about.html"' in html and "fonts.googleapis" not in about
    for source in ["统计公报", "第七次全国人口普查", "全国重点文物保护单位", "5A", "非物质文化遗产", "地理标志", "世界遗产", "DataV.GeoAtlas",
                   "Terrain Tiles", "ESA WorldCover", "CC BY 4.0", "Natural Earth", "Wikidata", "Open Font License", "浏览器",
                   # CBDB's licence conditions (CC BY-NC-SA 4.0): the release, the licence link, what was changed, no endorsement
                   "CBDB", "2025-10-10", "creativecommons.org/licenses/by-nc-sa/4.0", "我们做了改动", "非商业", "没有隶属或认可关系"]:
        assert source in about, source
    # the project it adapts is credited, plainly and without implying endorsement (owner, 2026-12-02), and its MIT notice travels with the page
    assert "karpathy.ai/usaciv" in about and "与 Karpathy 本人没有隶属或认可关系" in about and "not affiliated with or endorsed by Andrej Karpathy" in about
    assert "Copyright (c) 2026 Andrej Karpathy" in html and "karpathy.ai/usaciv" in html
    # the beta shows real data only (owner, 2026-11-30): the history views are hidden in site mode
    for sec in ("s-gujin", "s-gov", "s-xiang", "s-share"):
        assert f'html[data-site] [data-sec="{sec}"]' in html
    # no way to download the data as a table (owner, 2026-12-01: "不能给下载数据这个按键，这个其实挺敏感的")
    assert not re.search(r"text/csv|\.csv\b|CSV|下载表格|下载数据\"|Download data", html)


def test_the_google_ownership_file_is_served_unchanged(site):
    """Google Search Console keeps re-reading this file; if it disappears the owner loses the verified site (2026-12-02)."""
    for f in build_site.VERIFY:
        assert (site / f).read_text(encoding="utf-8") == "google-site-verification: " + f


def test_every_page_counts_visits_once_and_only_on_chinamap_app(site):
    """The owner chose anonymous visit counts (2026-12-02). Every page carries the counter exactly once, so a page view
    is never counted twice and no page is left out; it does nothing away from chinamap.app (previews, the GitHub Pages copy)."""
    v = city_pages.VISIT_COUNT
    pages = [p for p in site.rglob("*.html") if p.name not in build_site.VERIFY + build_site.PRIVATE]
    assert len(pages) > 700
    for p in pages:
        assert text_of(p).count(v) == 1, p
    assert "chinamap\\.app$/.test(location.hostname)) return;" in v
    assert 'data-disable-auto-track", "1"' in v and v.count('w.va("pageview"') == 1     # views after "#" are not page views
    assert "split(/[?#]/)[0]" in v                       # no ?city=… or #… travels with any count
    assert v.count('w.va("event"') == 1 and 'w.va("event", { name: n })' in v           # an action is a bare name
    # nothing read or stored for counting, except the first-visit date outside Europe (owner, 2026-12-08)
    assert not re.search(r"cookie|sessionStorage|indexedDB|data:", v)
    assert re.findall(r"localStorage\.\w+\(\"[\w-]+\"", v) == ['localStorage.getItem("jsatlas-first"', 'localStorage.setItem("jsatlas-first"']
    assert "/_vercel/insights/script.js" in v and "http" not in v                         # loaded from the site itself
    assert v.count('sendBeacon("/api/v"') == 1                                           # our own count goes to the site itself
    assert "Math.random()" in v and "crypto" not in v                                     # the record's id lives in the page only
    assert 'V.page === "city" && a.host' in v and 'nav.type !== "navigate"' in v           # map only from city pages; reloads are not arrivals
    assert "utm" not in v
    assert "location.href" not in v and "d.referrer ? new URL(d.referrer).hostname" in v   # never a full address


def test_the_owners_dashboard_is_private(site):
    """stats.html (2026-12-05) is the owner's: not counted, not in the sitemap, not indexed, and only the owner's GitHub sign-in opens it."""
    page = text_of(site / "stats.html")
    assert city_pages.VISIT_COUNT not in page and 'name="robots" content="noindex' in page
    assert "stats" not in (site / "sitemap.xml").read_text(encoding="utf-8")
    assert "/api/auth/login" in page and "/api/stats" in page and "localStorage" not in page and "sessionStorage" not in page


def test_the_site_can_be_added_to_a_home_screen_and_opens_without_a_network(site):
    """Batch one of "the web beats the app" (2026-12-05): a manifest with icons, and a service worker that keeps the page,
    its data and fonts, but never the visit counter or the owner's dashboard."""
    html = text_of(site / "index.html")
    assert '<link rel="manifest" href="manifest.webmanifest">' in html and 'navigator.serviceWorker.register("sw.js")' in html
    man = json.loads(text_of(site / "manifest.webmanifest"))
    assert man["display"] == "standalone" and man["start_url"] == "./" and man["short_name"] == "江山图鉴"
    for icon in man["icons"]:
        assert (site / icon["src"]).stat().st_size > 0, icon["src"]
    assert any(i.get("purpose") == "maskable" for i in man["icons"])
    sw = text_of(site / "sw.js")
    assert "__BUILD__" not in sw and "__SHELL__" not in sw
    shell = json.loads(re.search(r"const SHELL = (\[.*?\]);", sw).group(1))
    assert shell[0] == "index.html" and all((site / f).stat().st_size > 0 for f in shell)
    assert not [f for f in shell if "api/" in f or "stats" in f]
    assert 'u.pathname.includes("/api/")' in sw and 'endsWith("/stats.html")' in sw
    # a new build gets a new fingerprint, so phones drop the old page
    assert re.search(r'const BUILD = "[0-9a-f]{12}"', sw)


# what each counted action is called on the about page; a new action needs a line here and on the page
COUNTED = {"city": ("点开城市", "opens a city"), "archive": ("看档案", "the archive"), "pk": ("PK", "PK"),
           "guess": ("猜城", "the quiz"), "cards": ("抽卡", "the cards"), "stamp": ("打卡", "collects a stamp"),
           "home": ("认家乡", "picks a hometown"), "share": ("分享", "shares"), "person": ("看古人", "looks at a person"),
           "story": ("翻故事书", "turns a page of a life story"), "map": ("从城市页进地图", "goes from a city page to the map"),
           "seal": ("收印进图鉴", "collects a seal for the atlas")}


def test_the_about_page_says_what_is_counted_in_both_languages(site):
    about = text_of(site / "about.html")
    assert "不放统计" not in about and "nothing is collected" not in about
    zh = re.search(r"<p>本站数访问用两样东西.*?</p>", about).group(0)
    en = re.search(r"Visits are counted anonymously.*?No ads\.", about).group(0)
    assert "不用 cookie" in zh and "no cookies" in en
    # the one thing kept in the browser for counting (owner, 2026-12-08): said in both languages, with how to delete it
    assert "第一次来的日期" in zh and "欧洲" in zh and "清除本机数据" in zh and "date you first came" in en and "European" in en
    for z, e in COUNTED.values():
        assert z in zh and e in en, (z, e)
    for z, e in (("哪个国家或地区", "country or region"), ("手机还是电脑", "phone or computer"), ("浏览器", "browser")):
        assert z in zh and e in en                       # what Vercel reads from every visit
    app = (ROOT / "explorations/design-freeze/index.html").read_text(encoding="utf-8")
    assert not re.search(r"jsCount\((?!\")", app)     # every call names its action outright
    sent = set(re.findall(r'jsCount\("(\w+)"\)', app)) | {"city", "map"}       # "map" is counted by the counter itself
    sent |= set(re.search(r"\((archive\|[\w|]+)\)", city_pages.VISIT_COUNT).group(1).split("|")) - {"duel"}
    assert sent == set(COUNTED), sent

def test_fonts_are_served_from_the_site_when_a_local_copy_is_at_hand(tmp_path):
    import os
    if not any(os.path.isdir(os.path.join(b, f"fontsource-noto-sans-sc-{build_site.FONT_VERSION}"))
               for b in [os.environ.get("FONTS_DIR") or "", str(ROOT / "tools" / ".font-cache")]):
        pytest.skip("no local copy of the font packages (set FONTS_DIR); the build downloads them")
    n = build_site.fonts(str(tmp_path))
    css = (tmp_path / "fonts" / "fonts.css").read_text(encoding="utf-8")
    named = set(re.findall(r"url\(([^)]+)\)", css))
    assert n == len(named) > 700 and all((tmp_path / "fonts" / f).exists() for f in named)
    assert ".woff)" not in css and "./files/" not in css
    assert {"Ma Shan Zheng", "Noto Sans SC", "Noto Serif SC"} <= set(re.findall(r"font-family: '([^']+)'", css))
    # the plain pages load only the brush font's files for the characters they set in it
    k = build_site.brush_css(str(tmp_path), set("杭州江山图鉴"))
    brush = (tmp_path / "fonts" / "brush.css").read_text(encoding="utf-8")
    assert 0 < k < 10 and "Noto" not in brush and all((tmp_path / "fonts" / f).exists() for f in re.findall(r"url\(([^)]+)\)", brush))



def test_core_fonts_hold_the_first_screen_and_take_those_characters_from_fontsource(tmp_path, monkeypatch):
    """No flash of a stand-in typeface (owner, 2026-12-05): small files with exactly the site's characters are tried first,
    and Fontsource's big files give those characters up, or a browser would still fetch them."""
    fonts = tmp_path / "fonts"
    fonts.mkdir()
    fonts.joinpath("fonts.css").write_text("/* ma-shan-zheng-[1]-400-normal */\n@font-face {\n  font-family: 'Ma Shan Zheng';\n"
                                           "  font-display: block;\n  font-weight: 400;\n  src: url(5.3.1/a.woff2) format('woff2');\n"
                                           "  unicode-range: U+4e00-9fff;\n}\n", encoding="utf-8")
    asked = []
    monkeypatch.setattr(build_site, "google_subset", lambda fam, w, text: asked.append((fam, w, text)) or b"wOF2 fake")
    page = build_site.page(open(build_site.SRC + "/index.html", encoding="utf-8").read(), webp_too=False)
    loader = build_site.core_fonts(str(tmp_path), page)
    groups = build_site.core_groups(page)
    assert groups[0] == "".join(sorted(set(build_site.LOADER_WORDS)))          # the loading screen's own small file
    assert "谁" in groups[1] and "站" in groups[1] and "江" not in groups[1]    # the first screen's question (5.35: 谁在你的城站过); place names next
    assert "江" in groups[2] and len(set("".join(groups))) == sum(map(len, groups))
    assert all(len(t) <= 400 for _, _, t in asked)                            # the service takes a few hundred at a time
    css = fonts.joinpath("fonts.css").read_text(encoding="utf-8")
    assert loader and (fonts / loader).exists() and loader.startswith("core-")
    first = css.split("core files")[0]
    rng = re.search(r"unicode-range: ([^;]+);", first).group(1)
    left = set()
    for r in rng.split(","):
        lo, _, hi = r.strip()[2:].partition("-")
        left.update(range(int(lo, 16), int(hi or lo, 16) + 1))
    assert len(left) > 15000 and not left & {ord(c) for g in groups for c in g}     # the rest of the range stays
    assert "font-display: block" in css.split("core files")[1] and "font-display: swap" in css.split("core files")[1]


def test_core_fonts_are_left_out_when_the_service_cannot_be_reached(tmp_path, monkeypatch):
    fonts = tmp_path / "fonts"
    fonts.mkdir()
    fonts.joinpath("fonts.css").write_text("/* x */\n@font-face { font-family: 'Noto Sans SC'; unicode-range: U+4e00-9fff; }\n", encoding="utf-8")
    def down(*a):
        raise OSError("no network")
    monkeypatch.setattr(build_site, "google_subset", down)
    page = build_site.page(open(build_site.SRC + "/index.html", encoding="utf-8").read(), webp_too=False)
    assert build_site.core_fonts(str(tmp_path), page) is None
    assert "U+4e00-9fff" in fonts.joinpath("fonts.css").read_text(encoding="utf-8")
    assert [p.name for p in fonts.iterdir()] == ["fonts.css"]


def test_font_files_are_cached_for_a_year_and_their_folders_change_with_their_contents():
    """Vercel's default makes a browser ask again for every font file on every visit; the files' folders are named by
    version (Fontsource) or by content (core), so a year-long cache never serves an old file."""
    vercel = json.loads((ROOT / "explorations" / "design-freeze" / "vercel.json").read_text(encoding="utf-8"))
    rule = [h for h in vercel["headers"] if h["source"] == "/fonts/:version/:file"]
    assert rule and rule[0]["headers"] == [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]
    src = (ROOT / "tools" / "build_site.py").read_text(encoding="utf-8")
    assert 'os.path.join(out, "fonts", FONT_VERSION, f)' in src and 'tag = "core-" + hashlib.sha256' in src

# ------------------------------------------------------------------ the home page: found, named, previewed, and no design review

def test_the_home_page_has_an_address_a_share_card_icons_and_a_name_for_search_engines(site):
    html = text_of(site / "index.html")
    head = html.split("</head>")[0] if "</head>" in html else html[:html.index("<style>")]
    for tag in [f'<link rel="canonical" href="{SITE}/">', '<meta property="og:type" content="website">', '<meta property="og:site_name" content="江山图鉴">',
                f'<meta property="og:url" content="{SITE}/">', f'<meta property="og:image" content="{SITE}/og.png">',
                '<meta property="og:locale" content="zh_CN">', '<meta property="og:locale:alternate" content="en_US">',
                '<meta name="twitter:card" content="summary_large_image">', '<link rel="icon" href="favicon.svg" type="image/svg+xml">',
                '<link rel="apple-touch-icon" href="apple-touch-icon.png">']:
        assert tag in head, tag
    assert re.search(r'<meta property="og:title" content="[^"]+">', head) and re.search(r'<meta name="twitter:title" content="[^"]+">', head)
    assert "<title>江山图鉴" in head       # the title stays Chinese
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html).group(1))
    assert ld["@type"] == "WebSite" and ld["name"] == "江山图鉴" and ld["alternateName"] == "Jiangshan Atlas" and ld["url"] == SITE + "/"
    from PIL import Image
    for f, size in [("og.png", (1200, 630)), ("apple-touch-icon.png", (180, 180)), ("favicon-48.png", (48, 48))]:
        assert Image.open(site / f).size == size, f
    assert (site / "og.png").stat().st_size < 320_000
    assert text_of(site / "favicon.svg").startswith("<svg") and "<text" not in text_of(site / "favicon.svg")   # glyphs as paths, no font needed


def test_the_home_page_carries_no_design_review_only_a_real_introduction(site):
    html = text_of(site / "index.html")
    for prose in ["设计定稿", "待确认", "本原型仅供设计确认", "请你确认", "第 5 版回应", "模拟在微信里打开", "真机比例"]:
        assert prose not in html, prose
    markup = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", html, flags=re.S)
    assert not re.search(r"示意|illustrative", markup, re.I)
    intro = re.search(r'<section class="site-intro".*?</section>', html, re.S).group(0)
    links = re.findall(r'href="([^"]+)"', intro)
    assert {"zh/cities/", "en/cities/", "about.html"} <= set(links)
    assert len([h for h in links if h.startswith("zh/province/")]) == 31 == len([h for h in links if h.startswith("en/province/")])
    for h in links:
        if h.startswith("https://"):    # the one way out: the credit to usaciv, the project this site adapts
            assert h == "https://karpathy.ai/usaciv", h
            continue
        assert (site / h / "index.html").exists() or (site / h).is_file(), h
    assert '<div lang="en">' in intro


def test_stripping_the_review_keeps_everything_the_script_looks_up():
    src = text_of(ROOT / "explorations" / "design-freeze" / "index.html")
    out = build_site.strip_doc(src)
    doc = src[src.index('<div class="doc">'):]
    dropped = {"data-mscore", "data-dscore", "data-langsec", "data-toc", "data-snd", "data-set-lang", "data-lede"}  # review panels; the header

    def hooks(s):
        return set(re.findall(r"\s(data-[a-z0-9-]+|id=\"[^\"]+\")", s)) - {"data-t", "data-t-ph"}
    assert hooks(doc) - dropped <= hooks(out), sorted(hooks(doc) - dropped - hooks(out))
    for app in re.findall(r'data-app="([a-z0-9]+)"', doc):
        assert f'data-app="{app}"' in out
    assert '<p class="lede" data-lede hidden></p>' in out        # the script writes a load error into it
    assert out.count("<canvas") == src.count("<canvas")


def test_robots_and_the_sitemap_list_every_indexable_page_in_both_languages(site):
    robots = text_of(site / "robots.txt")
    assert "User-agent: *" in robots and "Allow: /" in robots and f"Sitemap: {SITE}/sitemap.xml" in robots
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
    root = ET.parse(site / "sitemap.xml").getroot()
    listed = {u.find("s:loc", ns).text: {a.get("hreflang"): a.get("href") for a in u.findall("x:link", ns)} for u in root.findall("s:url", ns)}
    assert f"{SITE}/" in listed and f"{SITE}/about.html" in listed
    indexable = noindex = 0
    for path, f in plain_pages(site):
        page = text_of(f)
        if 'name="robots" content="noindex' in page:
            noindex += 1
            assert SITE + path not in listed, path
            continue
        indexable += 1
        alts = listed[SITE + path]
        twin = path.replace("/en/", "/zh/", 1) if path.startswith("/en/") else path.replace("/zh/", "/en/", 1)
        zh = path if path.startswith("/zh/") else twin
        assert alts == {"zh-Hans": SITE + zh, "en": SITE + zh.replace("/zh/", "/en/", 1), "x-default": SITE + zh}, path
        assert SITE + twin in listed, twin
    assert len(listed) == indexable + 2
    cities = [p for p, _ in plain_pages(site) if "/city/" in p]
    assert len(cities) == 2 * 338 and 0 < noindex < 120


# ------------------------------------------------------------------ the city pages

def test_a_city_page_shows_its_five_numbers_each_with_the_sentence_it_comes_from(site):
    page = text_of(site / "zh" / "city" / "330100" / "index.html")
    hz = next(c for c in json.loads(text_of(ROOT / "explorations" / "design-freeze" / "data" / "cities.json")) if c["id"] == "330100")
    assert page.startswith('<!doctype html>\n<html lang="zh-Hans">')
    assert "<title>杭州：2023 年常住人口、收入、名胜与历史人物 · 江山图鉴</title>" in page
    assert f'<link rel="canonical" href="{SITE}/zh/city/330100/">' in page
    assert f'<link rel="alternate" hreflang="en" href="{SITE}/en/city/330100/">' in page
    assert f'<link rel="alternate" hreflang="x-default" href="{SITE}/zh/city/330100/">' in page
    assert re.search(r'<meta name="description" content="杭州（浙江，地级市）：2023 年常住人口 [^"]+">', page)
    assert "noindex" not in page
    mets = re.findall(r'<li class="met" id="m-(\w+)">(.*?)</li>', page)
    assert [k for k, _ in mets] == ["popAny", "month", "day", "gdp", "dpop"]
    for k, body in mets:
        quote = re.search(r'<blockquote lang="zh-Hans">“(.*?)”</blockquote>', body).group(1)
        assert quote in hz["src"]["q"].values(), k
        assert "《杭州市2023年国民经济和社会发展统计公报》" in body and "杭州市统计局" in body and "tjcn.org" in body, k
        assert re.search(r'全国第 \d+<small> / \d+</small>', body), k
    assert 'href="../../../?city=330100"' in page and "在地图上打开" in page          # /?city=330100 on the live site
    assert "CBDB" in page and "2025-10-10" in page and "creativecommons.org/licenses/by-nc-sa/4.0" in page and "非商业" in page
    en = text_of(site / "en" / "city" / "330100" / "index.html")
    assert en.startswith('<!doctype html>\n<html lang="en">') and "Hangzhou: population, income, heritage and famous people · Jiangshan Atlas" in en
    assert 'href="../../../?city=330100&amp;lang=en"' in en and "Open on the map" in en
    assert f'<link rel="alternate" hreflang="zh-Hans" href="{SITE}/zh/city/330100/">' in en
    assert "CBDB" in en and "2025-10-10" in en and "creativecommons.org/licenses/by-nc-sa/4.0" in en and "non-commercial" in en


def test_missing_numbers_are_named_as_missing_never_shown_as_0(site):
    zero = re.compile(r'<span class="md"[^>]*><span><b>¥?0(?:\.0+)?</b>')     # a signed "−0.0 万人" (乌海: −421) is a real change, as the app shows it
    for _, f in plain_pages(site):
        assert not zero.search(text_of(f)), f
    # 成都's 2023 numbers have no sentence yet: no empty card up top (owner, 2026-12-23); the page's last line says so
    cd = text_of(site / "zh" / "city" / "510100" / "index.html")
    assert 'class="met"' not in cd and "五个数" not in cd
    assert re.search(r'<p class="none tail">这座城 2023 年的统计数字，还没有找到能对上公报原句的[^<]*</p>\n</main>', cd)
    assert re.search(r'<p class="none tail">None of this city\'s 2023 figures[^<]*</p>\n</main>', text_of(site / "en" / "city" / "510100" / "index.html"))
    assert 'class="none tail"' not in text_of(site / "zh" / "city" / "330100" / "index.html")      # 杭州 has its numbers
    # a city with some numbers and not others names what is missing
    D = city_pages.load()
    part = next(c for c in D["cities"] if city_pages.evidence(c, "popAny") and not city_pages.evidence(c, "month"))
    page = text_of(site / "zh" / "city" / part["id"] / "index.html")
    assert 'id="m-month"' not in page and re.search(r"暂缺[^<]*每人每月可支配收入", page)


def test_a_page_with_fewer_than_two_of_its_three_parts_is_kept_out_of_search(site):
    for lang in ("zh", "en"):
        for f in (site / lang / "city").glob("*/index.html"):
            page = text_of(f)
            has = {k: f'class="{k}"' in page for k in ("met", "places", "people")}
            assert ('content="noindex, follow"' in page) == (sum(has.values()) < 2), (lang, f.parent.name)
            # both languages show the same parts, and the title promises only what the page shows
            zh = text_of(site / "zh" / "city" / f.parent.name / "index.html")
            assert has == {k: f'class="{k}"' in zh for k in has}, f.parent.name
            title = re.search(r"<title>(.*?)</title>", page).group(1)
            assert (("名胜" if lang == "zh" else "heritage") in title) == has["places"], (lang, title)
            assert (("历史人物" if lang == "zh" else "famous people") in title) == has["people"], (lang, title)
            desc = re.search(r'<meta name="description" content="([^"]*)"', page).group(1)
            assert (("原句" if lang == "zh" else "source sentence") in desc) == has["met"], (lang, f.parent.name)


def test_people_with_a_page_of_their_own_open_it_and_the_rest_stay_plain(site):
    import person_pages
    D = city_pages.load()
    linked = set(person_pages.choose(D))
    sg = text_of(site / "zh" / "city" / "440200" / "index.html")          # 韶关: 张九龄 has a page, 刘钧 has none
    assert '<li class="go"><i aria-hidden="true">张</i><b><a href="../../../zh/person/3130/">张九龄</a></b>' in sg
    assert "<b>刘钧</b>" in sg
    for cid in ("440200", "330100", "370800", "510100"):
        top = [str(pid) for pid, _ in D["people"]["cities"][cid]["top"][:city_pages.TOP_PEOPLE] if str(pid) in D["people"]["people"]]
        for lang in ("zh", "en"):
            ol = re.search(r'<ol class="people">(.*?)</ol>', text_of(site / lang / "city" / cid / "index.html")).group(1)
            assert re.findall(r'/person/(\d+)/', ol) == [pid for pid in top if pid in linked], (cid, lang)
            assert ol.count('<li class="go">') == sum(pid in linked for pid in top)


def test_counties_are_names_not_buttons(site):
    sg = text_of(site / "zh" / "city" / "440200" / "index.html")
    sec = re.search(r"<h2>下辖区县.*?</section>", sg, re.S).group(0)
    assert '<ul class="chips">' not in sec and "<p class=\"plain\">武江区、浈江区、" in sec


def test_each_city_page_offers_the_nearest_cities_across_provinces(site):
    D = city_pages.load()
    by = {c["id"]: c for c in D["cities"]}
    for lang in ("zh", "en"):
        for f in (site / lang / "city").glob("*/index.html"):
            page = text_of(f)
            ids = re.findall(r'<a class="nc" href="\.\./\.\./\.\./' + lang + r'/city/(\d{6})/"', page)
            c = by[f.parent.name]
            assert len(ids) == city_pages.NEAR_N and c["id"] not in ids and len(set(ids)) == len(ids), f
            d = [((by[i]["x"] - c["x"]) ** 2 + (by[i]["y"] - c["y"]) ** 2) ** .5 for i in ids]
            assert d == sorted(d), f
            nearer = sum(1 for x in D["cities"] if x["id"] != c["id"] and ((x["x"] - c["x"]) ** 2 + (x["y"] - c["y"]) ** 2) ** .5 < d[-1])
            assert nearer <= city_pages.NEAR_N - 1, f               # nothing nearer was skipped
            # the cards come straight after the hero, before anything else about the city
            assert page.index('class="card near"') < min(page.index(k) for k in ('<ol class="people">', '<ul class="places">', 'class="met"', "</main>") if k in page)
    # 韶关: Hunan's 郴州 and Jiangxi's 赣州 are among its nearest; the card says where and how far
    sg = text_of(site / "zh" / "city" / "440200" / "index.html")
    near = re.search(r'<div class="deck" data-deck>(.*?)</div>', sg).group(1)
    assert "zh/city/431000/" in near and "zh/city/360700/" in near
    assert "<b>郴州</b><small>湖南 · 往西北约 120 公里</small>" in near and "名胜：<span>东江湖旅游区</span>" in near
    en = re.search(r'<div class="deck" data-deck>(.*?)</div>', text_of(site / "en" / "city" / "440200" / "index.html")).group(1)
    assert "<b>Chenzhou</b><small>Hunan · about 120 km northwest</small>" in en and '<span lang=zh-Hans>东江湖旅游区</span>' in en
    # 青海's 海南州 and 吉林's 吉林市 go by their full names, as on their own pages, not as the provinces
    xn = re.search(r'<div class="deck" data-deck>(.*?)</div>', text_of(site / "zh" / "city" / "630100" / "index.html")).group(1)
    assert "zh/city/632500/" in xn and "<b>海南藏族自治州</b>" in xn and "<b>海南</b>" not in xn
    # a card names what its one place is: an intangible tradition is not a 名胜
    hk = re.search(r'<div class="deck" data-deck>(.*?)</div>', text_of(site / "zh" / "city" / "440300" / "index.html")).group(1)
    assert "zh/city/810000/" in hk and "非遗：<span>粤剧</span>" in hk and "名胜：<span>粤剧" not in hk      # 香港, from 深圳
    # without the script the cards are a row of plain links; the controls appear only with it
    assert '<div class="deck-ctl" data-deck-ctl hidden>' in sg


def test_way_points_the_eight_directions_on_the_maps_frame():
    o = {"x": 0, "y": 0}
    assert city_pages.way(o, {"x": 0, "y": -50}) == (("北", "north"), 50)         # y grows southwards
    assert city_pages.way(o, {"x": 30, "y": 30}) == (("东南", "southeast"), 40)
    assert city_pages.way(o, {"x": -2, "y": 0.5}) == (("西", "west"), 5)            # never "0 km"
    assert city_pages.way(o, {"x": -2, "y": 1}) == (("西南", "southwest"), 5)
    assert city_pages.way(o, {"x": -300, "y": 4}) == (("西", "west"), 300)
    assert city_pages.way(o, {"x": 104, "y": 0})[1] == 100


def test_the_been_here_stamp_is_kept_in_this_browser_with_the_people_pages_list(site):
    sg = text_of(site / "zh" / "city" / "440200" / "index.html")
    # hidden until the script runs (nothing to keep it in without it); nothing about it is sent, not even a count:
    # the cities a visitor has been to stay in their browser (owner, 2026-12-05)
    assert '<div class="stamp" data-stamp="440200" hidden>' in sg and 'aria-pressed="false"' in sg
    script = re.search(r"<script>\n\(function \(\) \{\n  var d = document, EN = false.*?</script>", sg, re.S).group(0)
    assert 'var K = "jsatlas-been"' in script and "jsatlas-been" in text_of(ROOT / "tools" / "person_pages.py")
    assert not re.search(r"jsCount|jsItem|fetch\(|sendBeacon|XMLHttpRequest|va\(", script)
    assert "prefers-reduced-motion" in script and "try {" in script
    assert 'href="../../../zh/people/#been"' in sg and "只记在这台设备的浏览器里，不上传" in sg
    en = text_of(site / "en" / "city" / "440200" / "index.html")
    assert "Kept only in this browser on this device; nothing is sent" in en and 'href="../../../en/people/#been"' in en
    # the about page says so, and 「清除本机数据」 in the map clears it with the rest
    about = text_of(site / "about.html")
    assert "在城市页上盖的「到此」印" in about and "the cities you stamp on a city page" in about
    app = text_of(ROOT / "explorations" / "design-freeze" / "index.html")
    assert re.search(r'k === "clear-yes".*localStorage\.removeItem\(BEEN_KEY\)', app)
    assert set("到此") <= city_pages.brush_chars(city_pages.load())          # the ink on the stamp is in the brush font


def test_people_of_the_past_before_the_common_era_read_as_years_bc(site):
    jn = text_of(site / "zh" / "city" / "370800" / "index.html")       # 济宁: 孔丘, born 551 BC
    assert "前551–前479" in jn and "-551" not in jn
    assert "551 BC–479 BC" in text_of(site / "en" / "city" / "370800" / "index.html")


def test_no_page_has_placeholders_downloads_or_current_officials(site):
    for path, f in plain_pages(site) + [("/robots.txt", site / "robots.txt"), ("/sitemap.xml", site / "sitemap.xml"), ("/pages.css", site / "pages.css")]:
        text = text_of(f)
        assert not re.search(r"示意|illustrative|text/csv|\.csv\b|\bdownload|下载|\.xlsx\b|application/zip", text, re.I), path
        assert not re.search(r'"@type":\s*"Dataset"', text), path
        assert not re.search(r"现任|在任|incumbent|current (mayor|party secretary)", text, re.I), path
    # about.html keeps one sentence with 示意: the boundary disclaimer ("不作为划界依据"), not a placeholder
    about = text_of(site / "about.html")
    assert re.sub(r"本站地图仅作示意，不作为划界依据|for illustration, not a reference for boundaries", "", about).count("示意") == 0
    assert not re.search(r"text/csv|\.csv\b|\bdownload|下载", about, re.I)


def test_every_link_on_the_plain_pages_leads_somewhere(site):
    for path, f in plain_pages(site):
        page = text_of(f)
        ids = set(re.findall(r'id="([^"]+)"', page))
        for href in re.findall(r'(?:href)="([^"]+)"', page):
            if href.startswith(("http://", "https://")):
                continue
            if href.startswith("#"):
                assert href[1:] in ids, (path, href)
                continue
            target = posixpath.normpath(posixpath.join(path, href.split("?")[0].split("#")[0]))
            local = site / target.lstrip("/")
            assert local.is_file() or (local / "index.html").is_file(), (path, href)


def test_the_counts_cover_every_city_province_and_both_directories(site):
    assert len(list((site / "zh" / "province").glob("*/index.html"))) == 31 == len(list((site / "en" / "province").glob("*/index.html")))
    for lang in ("zh", "en"):
        d = text_of(site / lang / "cities" / "index.html")
        assert len(set(re.findall(r'href="\.\./\.\./' + lang + r'/city/(\d{6})/"', d))) == 338
    # 苏州 and 宿州 are both Suzhou in English: the titles tell them apart
    assert "<title>Suzhou (Jiangsu):" in text_of(site / "en" / "city" / "320500" / "index.html")
    assert "<title>Suzhou (Anhui):" in text_of(site / "en" / "city" / "341300" / "index.html")


# ------------------------------------------------------------------ the numbers are the app's

def test_formats_round_like_the_app_script():
    assert city_pages.to_fixed(2.5, 0) == "3" and city_pages.to_fixed(1.005, 2) == "1.00" and city_pages.to_fixed(-0.25, 1) == "-0.3"
    assert city_pages.js_round(2.5) == 3 and city_pages.js_round(-2.5) == -2
    assert city_pages.fmt_wan(585990, False) == "+58.6 万人" and city_pages.fmt_wan(-1234567, True) == "−1.23M"
    assert city_pages.fmt_pop_short(12522000, False) == "1252万" and city_pages.fmt_pop_short(12522000, True) == "13M"
    assert city_pages.fmt_yuan_big(2005900000000, False) == "2.01万亿" and city_pages.fmt_yuan_big(61050000000, True) == "¥61B"
    assert city_pages.fmt_yuan(6149.75, False) == "6,150 元" and city_pages.split_num("+58.6 万人") == ("+58.6", "万人")


def test_ranks_and_the_best_fact_follow_the_app_rules():
    D = city_pages.load()
    by = {c["id"]: c for c in D["cities"]}
    hz = by["330100"]
    assert hz["prk"]["popAny"][1] == 338 and hz["prk"]["month"][1] == sum(c.get("inc") is not None for c in D["cities"])
    best = city_pages.pride_of(hz)[0]
    assert best[0][0] == "dpop" and best[1] == 3          # what the app's city note says for Hangzhou (checked 2026-12-02)
    # a ribbon is shown only for a sourced measure, never for a satellite estimate
    for c in D["cities"]:
        top = city_pages.pride_of(c)
        if top and top[0][0][3]:
            assert city_pages.ribbon_html(c, "zh") == ""
    # a build machine that cannot read the pictures shows no ribbon rather than a different best fact
    city_pages.derive(D["cities"], None)
    assert all(city_pages.ribbon_html(c, lang) == "" for c in D["cities"] for lang in ("zh", "en"))


def test_the_pages_use_the_app_colours():
    app = text_of(ROOT / "explorations" / "design-freeze" / "index.html")
    css = text_of(ROOT / "tools" / "site" / "pages.css")
    ours = dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\b", css.split("}")[0]))
    theirs = dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{3,8})\b", app))
    shared = {k for k in ours if k in theirs}
    assert {"--paper", "--ink", "--accent", "--tint"} <= shared
    assert {k: ours[k] for k in shared} == {k: theirs[k] for k in shared}
    assert ours["--paper"] == "#fbf6ea" and ours["--ink"] == "#2b231d" and ours["--accent"] == "#b23a2b" and ours["--tint"] == "#f6e1d8"
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", css.split("}", 1)[1]), "colours come from the tokens"


def test_the_old_vercel_address_sends_people_and_crawlers_to_chinamap_app():
    v = json.loads(text_of(ROOT / "explorations" / "design-freeze" / "vercel.json"))
    host = [{"type": "host", "value": "china-gmap-design-freeze.vercel.app"}]
    assert v["redirects"] == [{"source": "/:path*", "has": host, "destination": "https://www.chinamap.app/:path*", "permanent": True}]
    assert {"source": "/:path*", "has": host, "headers": [{"key": "X-Robots-Tag", "value": "noindex"}]} in v["headers"]
