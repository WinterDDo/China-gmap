"""One plain page per city, per province and a directory, in Chinese and English (docs/plans/2026-12-02-city-pages.md).

tools/build_site.py calls build(out). Everything comes from the files the app itself reads (cities.json,
provinces.json, cityview.json, people.json, the terrain and land-cover pictures), plus pride.json, which keeps the
list line behind every named place. The numbers are the app's own: national ranks, "what it does best" and the five
numbers of the city note are worked out here the way the app's script works them out (v5Derive, prideOf, METS16,
FMTS), so a page and the map say the same thing.

What a page never shows (CLAUDE.md 数据铁律, the owner's decisions of 2026-12-01 and 12-02):
  - a number without the sentence it was read from: every number is shown with its sentence, the document's title
    and its publisher, and only when the number is found in that sentence (pipeline/check.py's own test);
  - a stand-in for a missing number (no 0, no other year): what is missing is named as missing;
  - satellite estimates (forest, water, elevation, area): they have no sentence, so they only take part in choosing
    the city's best fact, as in the app, and a city whose best fact is one of them shows no ribbon;
  - current officials, data downloads, illustrative placeholders.
A city with fewer than two of the three parts (sourced numbers, named heritage, historical people) gets a page marked noindex and is
left out of the sitemap (THIN below).
"""
import html
import json
import math
import os
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline.check import _is_quoted, _quoted_numbers  # noqa: E402  the same "is this number in its sentence" test

SRC = os.path.join(ROOT, "explorations", "design-freeze", "data")
SITE = "https://www.chinamap.app"
# Anonymous visit counts. Two counters, both only on chinamap.app, so previews, the GitHub Pages copy and local checks
# count nothing; neither uses cookies or stores or reads anything in the visitor's browser (that would need a consent
# banner in Europe). Since 2026-12-08 (owner) one exception: outside European time zones the browser keeps the day it
# first came, so each page load can say how many days later it is (four buckets; see below and the about page).
# 1. Vercel Web Analytics (owner, 2026-12-02): one page view per page load, sent by hand (the app keeps its views after "#",
#    and automatic tracking would count every city opened as another view); the address goes without "?" and "#".
#    Its free plan drops the actions (jsCount), which is why there is a second counter.
# 2. Our own (owner, 2026-12-05; docs/plans/2026-12-05-own-analytics.md): one record per page load, built in memory and
#    sent to /api/v on the site itself: page type, language, where the visit came from (a kind and the referring site's
#    host name only), phone or computer, which actions were done and in what order, which cities, provinces and people were opened (owner, 2026-12-05:
#    counted, never tied to anyone; never scores), and how many seconds
#    the page was on screen. Its id is
#    random per page load and dies with the page. Sent once the page has been seen, after the first action, and when
#    the page is hidden or left; the server merges them into one row (explorations/design-freeze/api/).
# The about page says exactly this; change both together (tests/test_build_site.py holds the list).
VISIT_COUNT = """<script>
(function () {
  if (!/(^|\\.)chinamap\\.app$/.test(location.hostname)) return;
  var w = window, d = document, once = {}, seen = 0, h = "", p = location.pathname, m = /^\\/(?:zh|en)\\/(city|province|cities)\\b/.exec(p);
  var V = { v: 1, items: [], id: (Math.random().toString(36).slice(2) + Math.random().toString(36).slice(2)).slice(0, 16), ref: "direct", host: "",
    page: p === "/" || p === "/index.html" ? "home" : m ? m[1] : /^\\/about/.test(p) ? "about" : /^\\/world/.test(p) ? "world" : "other", dev: w.innerWidth < 768 ? "m" : "d", steps: [] };
  try { h = d.referrer ? new URL(d.referrer).hostname.replace(/^www\\./, "") : ""; } catch (x) { }
  if (h) V.ref = /(^|\\.)chinamap\\.app$/.test(h) ? "internal" : /(^|\\.)(google|bing|baidu|duckduckgo|yandex|sogou|so|sm|yahoo|ecosia|naver|startpage|qwant|search\\.brave)\\./.test(h + ".") ? "search"
    : /(^|\\.)(t\\.co|x\\.com|twitter\\.com|facebook\\.com|reddit\\.com|news\\.ycombinator\\.com|weibo\\.(com|cn)|zhihu\\.com|xiaohongshu\\.com|douban\\.com|v2ex\\.com|weixin\\.qq\\.com|linkedin\\.com|bilibili\\.com|threads\\.net|bsky\\.app|lobste\\.rs)$/.test(h) ? "social" : "other";
  try { var nav = performance.getEntriesByType("navigation")[0]; if (nav && nav.type !== "navigate") V.ref = "internal"; } catch (x) { }   // a reload or back/forward is not a new arrival
  if (V.ref !== "internal") V.host = h;
  // return visits (owner, 2026-12-08): this browser keeps the day it first came ("jsatlas-first", a date and nothing else)
  // and each page load says only which of four buckets it falls in. Nothing is kept or read in a European time zone
  // (EU regions elsewhere and old zone aliases included).
  try {
    var tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "", t = new Date(), td = t.getFullYear() + "-" + ("0" + (t.getMonth() + 1)).slice(-2) + "-" + ("0" + t.getDate()).slice(-2);
    if (tz && !/^(Europe|Atlantic|Arctic)\\/|^(Asia\\/(Nicosia|Famagusta)|Africa\\/Ceuta|Indian\\/(Reunion|Mayotte)|America\\/(Cayenne|Guadeloupe|Martinique|Marigot|St_Barthelemy)|CET|WET|EET|MET|GB|GB-Eire|Eire|Poland|Portugal|Iceland)$/.test(tz)) {
      var f0 = localStorage.getItem("jsatlas-first");
      if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(f0 || "") || isNaN(Date.parse(f0))) { f0 = td; localStorage.setItem("jsatlas-first", td); }
      var ago = Math.round((Date.parse(td) - Date.parse(f0)) / 864e5);
      V.ret = ago < 1 ? "d1" : ago < 7 ? "d7" : ago < 30 ? "d30" : "d30p";
    }
  } catch (x) { }
  var on = 0, t0 = 0;                    // milliseconds the page has been on screen
  function send() {
    if (!seen || !navigator.sendBeacon) return;
    V.lang = /^en/.test(d.documentElement.lang) ? "en" : "zh";
    V.secs = Math.round((on + (t0 ? Date.now() - t0 : 0)) / 1000);
    try { navigator.sendBeacon("/api/v", JSON.stringify(V)); } catch (x) { }
  }
  function look() {
    if (d.visibilityState === "visible") { if (!t0) t0 = Date.now(); if (!seen) { seen = 1; setTimeout(send, 3000); } }
    else if (t0) { on += Date.now() - t0; t0 = 0; }
  }
  look();
  d.addEventListener("visibilitychange", function () { look(); if (d.visibilityState === "hidden") send(); });
  w.addEventListener("pagehide", send);
  w.va = w.va || function () { (w.vaq = w.vaq || []).push(arguments); };
  w.va("beforeSend", function (e) { e.url = String(e.url).split(/[?#]/)[0]; return e; });
  // what was opened: "c:330100" a city, "v:33" a province, "p:3767" a person (CBDB id), "n:JP" a vote for the next country; at most 30 per page load
  w.jsItem = function (k, id) { var t = k + ":" + id; if (/^(c:\\d{6}|v:\\d{2}|p:\\d{1,8}|n:[A-Z]{2})$/.test(t) && V.items.length < 30 && V.items.indexOf(t) < 0) V.items.push(t); };   // same shape as the server's, so one odd id never drops the whole record
  m = /^\\/(?:zh|en)\\/(city|province)\\/(\\d+)/.exec(p); if (m) w.jsItem(m[1] === "city" ? "c" : "v", m[2]);
  w.jsCount = function (n) { if (once[n]) return; once[n] = 1; w.va("event", { name: n }); V.steps.push(n); send(); };
  d.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[href]");
    if (a && V.page === "city" && a.host === location.host && (a.pathname === "/" || a.pathname === "/index.html")) w.jsCount("map");
  }, true);
  ["pushState", "replaceState"].forEach(function (k) {
    var f = history[k]; if (!f) return;
    history[k] = function (s, t, u) {
      var r = f.apply(this, arguments);
      try {
        var g = String(u || "").split("#")[1] || "", q = /^(?:s-|m\\/)(archive|duel|guess|cards|pk)\\b/.exec(g);
        if (/(^|\\/)\\d{6}(\\/|$)/.test(g)) w.jsCount("city");
        if (q) w.jsCount(q[1] === "duel" ? "pk" : q[1]);
      } catch (x) { }
      return r;
    };
  });
  w.va("pageview", { path: p });
  var s = d.createElement("script");
  s.defer = true; s.src = "/_vercel/insights/script.js"; s.setAttribute("data-disable-auto-track", "1");
  d.head.appendChild(s);
})();
</script>
"""
LANGS = ("zh", "en")
HREFLANG = {"zh": "zh-Hans", "en": "en"}
HTML_LANG = {"zh": "zh-Hans", "en": "en"}
OG_LOCALE = {"zh": "zh_CN", "en": "en_US"}
TOP_PEOPLE = 10          # the phone's full city sheet lists ten
CAP = 12                 # places and heritage items per kind; the lists are incomplete anyway and are never counted
NEAR_N = 8               # 附近的城: the nearest cities, any province
MUNI = ("11", "12", "31", "50", "81", "82")


# ------------------------------------------------------------------ the app's number formats (FMTS, fmtPopShort, fmtYuan)

def js_round(x):
    """Math.round: the nearest integer, halves up."""
    return int(math.floor(Decimal(x) + Decimal("0.5")))


def to_fixed(x, n):
    """Number.prototype.toFixed: the exact binary value, halves away from zero."""
    if x < 0:
        return "-" + to_fixed(-x, n)
    q = Decimal(1).scaleb(-n)
    return str(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


def grouped(n):
    return f"{n:,}"


def sgn(v):
    return "+" if v > 0 else "−" if v < 0 else ""


def fmt_pop_short(v, en):
    return to_fixed(v / 1e6, 0 if v >= 1e7 else 1) + "M" if en else f"{js_round(v / 1e4)}万"


def fmt_yuan_big(v, en):
    if en:
        return "¥" + to_fixed(v / 1e12, 2) + "T" if v >= 1e12 else "¥" + to_fixed(v / 1e9, 0) + "B" if v >= 1e9 else "¥" + grouped(js_round(v))
    return (to_fixed(v / 1e12, 2) + "万亿" if v >= 1e12 else grouped(js_round(v / 1e8)) + "亿" if v >= 1e8
            else to_fixed(v / 1e4, 2) + "万" if v >= 1e4 else f"{js_round(v)}元")


def fmt_yuan(v, en):
    return "¥" + grouped(js_round(v)) if en else grouped(js_round(v)) + " 元"


def fmt_wan(v, en):
    a = abs(v)
    if en:
        return sgn(v) + (to_fixed(a / 1e6, 2) + "M" if a >= 1e6 else f"{js_round(a / 1e3)}K")
    return sgn(v) + to_fixed(a / 1e4, 0 if a >= 1e6 else 1) + " 万人"


SPLIT = re.compile(r"^([^\d+\-−]*[+\-−]?[\d,.]+)\s*(.*)$")


def split_num(t):
    m = SPLIT.match(t)
    return (m.group(1), m.group(2)) if m else (t, "")


# ------------------------------------------------------------------ the app's derived numbers (v5Derive, PRIDE, prideOf)

# key, group, direction, satellite estimate, label, phrase   (index.html PRIDE; the satellite phrases are never printed)
PRIDE = [
    ("forest", "green", 1, True, ("满眼是绿", "Green everywhere"), None),
    ("water", "water", 1, True, ("水乡本色", "Water country"), None),
    ("elev", "elev", 1, True, ("离天最近", "Closest to the sky"), None),
    ("area", "size", 1, True, ("地盘超大", "Huge territory"), None),
    ("landpp", "size", 1, True, ("超宽敞", "Most room"), None),
    ("dpop", "pop", 1, False, ("人气狂涨", "People pouring in"),
     lambda c, en: f"<b>{fmt_wan(c['dpop'], en)}</b> people in three years" if en else f"三年多了 <b>{fmt_wan(c['dpop'], en)}</b>"),
    ("gg", "econ", 1, False, ("增速狂飙", "Growth sprint"),
     lambda c, en: f"Economy grew <b>{to_fixed(c['gg'], 1)}%</b> in 2023" if en else f"2023 年经济增长 <b>{to_fixed(c['gg'], 1)}%</b>"),
    ("month", "money", 1, False, ("钱包鼓鼓", "Fat wallets"),
     lambda c, en: f"<b>{fmt_yuan(c['month'], en)}</b> to spend per person per month" if en else f"每人每月可支配 <b>{fmt_yuan(c['month'], en)}</b>"),
    ("incR", "money", 1, False, ("农民最富", "Richest farmers"),
     lambda c, en: f"Rural residents earn <b>{fmt_yuan(c['incR'], en)}</b> a year" if en else f"农村居民一年 <b>{fmt_yuan(c['incR'], en)}</b>"),
    ("eq", "eq", -1, False, ("城乡最均衡", "Most even"),
     lambda c, en: f"Town earns only <b>{js_round((c['eq'] - 1) * 100)}%</b> more than country" if en else f"城里人只比乡下人多挣 <b>{js_round((c['eq'] - 1) * 100)}%</b>"),
    ("day", "money", 1, False, ("打工人最能干", "Hardest-working"),
     lambda c, en: f"<b>{fmt_yuan(c['day'], en)}</b> produced per person per day" if en else f"每人每天创造 <b>{fmt_yuan(c['day'], en)}</b>"),
    ("popAny", "big", 1, False, ("人超多", "Crowds"),
     lambda c, en: f"Home to <b>{fmt_pop_short(c['popAny'], en)}</b> people" if en else f"住着 <b>{fmt_pop_short(c['popAny'], en)}</b> 人"),
    ("gdp", "big", 1, False, ("实力派", "Powerhouse"),
     lambda c, en: f"<b>{fmt_yuan_big(c['gdp'], en)}</b> a year" if en else f"一年创造 <b>{fmt_yuan_big(c['gdp'], en)}</b>"),
]
PRIDE_BY = {p[0]: p for p in PRIDE}
# the city note's five numbers (index.html METS16): key, label, format
METS = [
    ("popAny", ("常住人口", "Residents"), lambda c, en: fmt_pop_short(c["popAny"], en)),
    ("month", ("每人每月可支配收入", "Disposable income per month"), lambda c, en: fmt_yuan(c["month"], en)),
    ("day", ("每人每天创造", "Output per person per day"), lambda c, en: fmt_yuan(c["day"], en)),
    ("gdp", ("一年经济总量", "Economy, one year"), lambda c, en: fmt_yuan_big(c["gdp"], en)),
    ("dpop", ("三年人口增减", "Population change 2020–23"), lambda c, en: fmt_wan(c["dpop"], en)),
]
# how each number is made, in the words of the app's ⓘ notes (index.html EXPL)
HOW = {
    "popAny": ("在本地住满半年以上的人，不论户口在哪。", "People living here six months or more, whatever their hukou."),
    "month": ("全体居民人均可支配收入 ÷ 12。", "Annual disposable income per resident ÷ 12."),
    "day": ("人均地区生产总值 ÷ 365。不是收入，是这座城平均每人每天产出的价值。", "GDP per head ÷ 365. Not income: the value produced per person per day."),
    "day_calc": ("地区生产总值 ÷ 常住人口 ÷ 365（公报没有直接写人均数，用下面两句里的数算出）。",
                 "GDP ÷ residents ÷ 365 (the communiqué gives no per-head figure; worked out from the two sentences below)."),
    "gdp": ("一年里这座城生产的全部最终产品和服务的价值（现价）。", "Value of all final goods and services produced in a year (current prices)."),
    "dpop": ("2023 年末常住人口 − 第七次全国人口普查常住人口（2020-11-01）。", "End-2023 residents minus 2020-census residents."),
}
KIND = {"municipality": ("直辖市", "Municipality"), "city": ("地级市", "Prefecture-level city"), "prefecture": ("地区", "Prefecture"),
        "autonomous_prefecture": ("自治州", "Autonomous prefecture"), "league": ("盟", "League"), "sar": ("特别行政区", "Special administrative region")}
KIND16 = {"籍": ("籍贯或出生地", "Native place or birthplace"), "居": ("住过", "Lived here"), "官": ("在此做官", "Served here"), "葬": ("葬于此", "Buried here")}
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def raster_numbers(geo, cities, data_dir):
    """area, forest, water, elev per city id, the app's v5Derive with each prefecture filled at pixel centres.

    The app fills prefectures on a canvas and reads them back by colour; anti-aliased edges there blend two colours
    into a third prefecture's (see the report in docs/plans/2026-12-02-city-pages.md). This fills by pixel centre,
    which is what the app means to do. None when the pictures cannot be read (no Pillow on the build machine)."""
    try:
        from PIL import Image
    except ImportError:
        return None
    dj = json.load(open(os.path.join(data_dir, "dem.json")))
    W, H, KM = dj["w"], dj["h"], dj["km_per_px"]
    byid = {c["id"] for c in cities}
    pref_city = []
    for p in geo["prefectures"]:
        pr = p["id"][:2]
        pref_city.append(p["id"] if p["id"] in byid else pr + "0000" if pr in MUNI and pr + "0000" in byid else None)
    grid = [-1] * (W * H)
    for pi, p in enumerate(geo["prefectures"]):
        rows = {}
        for poly in p["rings"]:
            for ring in poly:
                n = len(ring)
                for j in range(n):
                    x0, y0 = ring[j][0] / KM, ring[j][1] / KM
                    x1, y1 = ring[(j + 1) % n][0] / KM, ring[(j + 1) % n][1] / KM
                    if y0 == y1:
                        continue
                    if y0 > y1:
                        x0, y0, x1, y1 = x1, y1, x0, y0
                    for r in range(max(0, math.ceil(y0 - 0.5)), min(H - 1, math.ceil(y1 - 0.5) - 1) + 1):
                        rows.setdefault(r, []).append(x0 + (r + 0.5 - y0) * (x1 - x0) / (y1 - y0))
        for r, xs in rows.items():      # even-odd: holes stay empty, as the canvas leaves them
            xs.sort()
            base = r * W
            for a, b in zip(xs[0::2], xs[1::2]):
                c0, c1 = max(0, math.ceil(a - 0.5)), min(W - 1, math.ceil(b - 0.5) - 1)
                if c1 >= c0:
                    grid[base + c0: base + c1 + 1] = [pi] * (c1 - c0 + 1)
    owner = [pref_city[p] if p >= 0 else None for p in grid]
    dem = Image.open(os.path.join(data_dir, "dem.png")).convert("RGB").tobytes()
    lc = Image.open(os.path.join(data_dir, "lc.png")).convert("L").tobytes()
    acc = {}
    for i, cid in enumerate(owner):
        if cid is None:
            continue
        a = acc.get(cid)
        if a is None:
            a = acc[cid] = [0, 0, 0, 0.0]
        k = lc[i]
        a[0] += 1
        a[1] += k == 10 or k == 95
        a[2] += k == 80 or k == 90
        a[3] += max(dem[i * 3] * 256 + dem[i * 3 + 1] - dj["offset"], 0)
    fine = {}
    im2 = Image.open(os.path.join(data_dir, "lc2.png")).convert("L")
    W2, H2 = im2.size
    lc2 = im2.tobytes()
    for y in range(H2):
        row = (y >> 1) * W
        if row >= W * H:
            continue
        line = lc2[y * W2:(y + 1) * W2]
        for x in range(W2):
            cid = owner[row + (x >> 1)]
            if cid is None:
                continue
            k = line[x]
            a = fine.get(cid)
            if a is None:
                a = fine[cid] = [0, 0, 0]
            a[0] += 1
            a[1] += k == 10 or k == 95
            a[2] += k == 80 or k == 90
    out = {}
    for c in cities:
        a = acc.get(c["id"])
        if not a or a[0] <= 3:
            out[c["id"]] = dict(area=None, forest=None, water=None, elev=None)
            continue
        b = fine.get(c["id"])
        two = b is not None and b[0] > 8
        out[c["id"]] = dict(area=a[0] * KM * KM, forest=b[1] / b[0] if two else a[1] / a[0],
                            water=b[2] / b[0] if two else a[2] / a[0], elev=a[3] / a[0])
    return out


def derive(cities, sat):
    """The app's per-city numbers and national ranks ({r, n}) for every PRIDE measure."""
    for c in cities:
        c["popAny"] = c.get("pop") or c.get("pop20")
        c["month"] = c["inc"] / 12 if c.get("inc") is not None else None
        c["day"] = c["pc"] / 365 if c.get("pc") is not None else None
        c["dpop"] = c["pop"] - c["pop20"] if c.get("pop") is not None and c.get("pop20") is not None else None
        c["eq"] = c["incU"] / c["incR"] if c.get("incU") is not None and c.get("incR") is not None and c["incR"] > 0 else None
        s = (sat or {}).get(c["id"]) or {}
        for k in ("area", "forest", "water", "elev"):
            c[k] = s.get(k)
        c["landpp"] = c["area"] * 1e6 / c["popAny"] if c["area"] and c["popAny"] else None
        c["prk"] = {}
        c["sat_ok"] = sat is not None
    for k, _g, d, *_ in PRIDE:
        s = [c for c in cities if c.get(k) is not None and math.isfinite(c[k])]
        s = sorted(s, key=lambda c: -d * c[k])      # stable, like the app's sort
        for i, c in enumerate(s):
            c["prk"][k] = (i + 1, len(s))


def pride_of(c):
    hs = sorted(((PRIDE_BY[k], r, n, r / n) for k, (r, n) in c["prk"].items()), key=lambda h: (h[3], h[1]))
    out, groups = [], set()
    for h in hs:
        if h[0][1] in groups or (out and h[3] > .35) or (h[0][0] == "water" and h[1] > 10):
            continue
        groups.add(h[0][1])
        out.append(h)
    return out


# ------------------------------------------------------------------ sentences

def _found(c, value, unit, keys):
    q = ((c.get("src") or {}).get("q") or {})
    for k in keys:
        s = q.get(k)
        if s and value is not None and _is_quoted(value, unit, _quoted_numbers({k: s})):
            return k, s
    return None


def evidence(c, key):
    """(how-note key, [(quote key, sentence)]) for a number shown on the page, or None when it has no sentence."""
    pop = _found(c, c.get("pop"), "人", ["population"])
    if key == "popAny":
        return ("popAny", [pop]) if c.get("pop") is not None and pop else None
    if key == "month":
        s = _found(c, c.get("inc"), "元", ["income"])
        return ("month", [s]) if s else None
    if key == "day":
        if c.get("pc") is None:
            return None
        s = _found(c, c["pc"], "元", ["pc", "gdp"])
        if s:
            return "day", [s]
        g = _found(c, c.get("gdp"), "元", ["gdp"])
        if g and pop and math.isclose(c["pc"], c["gdp"] / c["pop"], rel_tol=1e-9):
            return "day_calc", [g, pop]
        return None
    if key == "gdp":
        s = _found(c, c.get("gdp"), "元", ["gdp"])
        return ("gdp", [s]) if s else None
    if key == "dpop":
        return ("dpop", [pop]) if c.get("dpop") is not None and pop else None
    if key == "gg":
        s = _found(c, c.get("gg"), "%", ["gdp"])
        return (None, [s]) if s else None
    if key == "incR":
        s = _found(c, c.get("incR"), "元", ["income_urban", "income"])
        return (None, [s]) if s else None
    if key == "eq":
        u = _found(c, c.get("incU"), "元", ["income_urban", "income"])
        r = _found(c, c.get("incR"), "元", ["income_urban", "income"])
        return (None, [u] if u == r else [u, r]) if u and r else None
    return None


# ------------------------------------------------------------------ named places and heritage, each with its list line

# English source lines say what a thing is and when it was listed; the publisher is in the list's heading, the full
# Chinese line (batch, number, era) stays on the Chinese page. Years: the State Council's notices for each batch.
SITE_YEAR = {1: 1961, 2: 1982, 3: 1988, 4: 1996, 5: 2001, 6: 2006, 7: 2013, 8: 2019}
ICH_YEAR = {1: 2006, 2: 2008, 3: 2011, 4: 2014, 5: 2021}
ICH_KIND_EN = {"Ⅰ": "Folk literature", "Ⅱ": "Traditional music", "Ⅲ": "Traditional dance", "Ⅳ": "Traditional opera",
               "Ⅴ": "Storytelling and ballad singing", "Ⅵ": "Traditional sports, games and acrobatics", "Ⅶ": "Traditional art",
               "Ⅷ": "Traditional craft", "Ⅸ": "Traditional medicine", "Ⅹ": "Folk custom"}


def _batch(s):
    m = re.search(r"第([一二三四五六七八九十]+)批", s)
    return CN_NUM.get(m.group(1)) if m and len(m.group(1)) == 1 else None


def places(cid, pr):
    """{kind: [(zh name, en name, zh source, en source)]} for 遗 5A 保 非遗 标; only what carries an official list line."""
    out = {k: [] for k in ("遗", "5A", "保", "非遗", "标")}
    seen = {k: set() for k in out}
    a5 = pr.get("a5", {}).get(cid, {})
    for r in pr["pride"].get(cid, []) + pr["more"].get(cid, []):
        name, marks, en = r[0], r[1], r[4] or ""
        tag = r[5] if len(r) > 5 else None
        line = r[6] if len(r) > 6 else None
        if "遗" in marks and isinstance(tag, str) and re.fullmatch(r"UNESCO \d{4}", tag):
            y = tag.split()[1]
            out["遗"].append((name, en, f"联合国教科文组织《世界遗产名录》· {y} 年列入", f"UNESCO World Heritage List, inscribed {y}"))
        if "5A" in marks and a5.get(name):
            parts = a5[name][0].split("｜")      # 文化和旅游部 5A级旅游景区名录｜2007年评定｜故宫博物院
            y = re.match(r"(\d{4})", parts[1]).group(1) if len(parts) > 1 and re.match(r"\d{4}", parts[1]) else None
            listed = parts[2] if len(parts) > 2 else name
            zh = "文化和旅游部 5A 级旅游景区名录" + (f" · {y} 年评定" if y else "") + (f" · 名录上写作「{listed}」" if listed != name else "")
            en_src = "Ministry of Culture and Tourism, list of 5A scenic areas" + (f", rated {y}" if y else "")
            out["5A"].append((name, en, zh, en_src))
        if "保" in marks and line:
            parts = line.split("｜")             # 国务院公布第一批全国重点文物保护单位｜第72号｜六和塔｜南宋｜浙江省杭州市
            b = _batch(parts[0])
            no = re.sub(r"[^\d]", "", parts[1]) if len(parts) > 1 else ""
            era = parts[3] if len(parts) > 3 else ""
            zh = parts[0] + (f" · 第 {no} 号" if no else "") + (f" · {era}" if era else "")
            en_src = " · ".join(x for x in [f"Listed {SITE_YEAR[b]}" if b in SITE_YEAR else "", f"no. {no}" if no else ""] if x) or "State Council list"
            out["保"].append((name, en, zh, en_src))
    for f in pr["food_all"].get(cid, []):
        if f[3] == "标":
            m = re.search(r"原产地\s*([^；]+)", f[2])
            zh = "中欧地理标志协定保护名录（商务部）" + (f" · 原产地 {m.group(1)}" if m else "")
            out["标"].append((f[0], f[1] or "", zh, "China–EU agreement on geographical indications (Ministry of Commerce)"))
    for f in [x for x in pr["food_all"].get(cid, []) if x[3] == "遗"] + [[x[0], x[1], x[4]] for x in pr["lore"].get(cid, [])]:
        m = re.match(r"国家级非遗 B(\d)(x?) (\S+)：(.+?) @ (.+)$", f[2])
        if not m:
            continue
        b, ext, code = int(m.group(1)), m.group(2), m.group(3)
        if not 1 <= b <= 5:          # the State Council has published five lists (2006–2021); anything else is a typo
            continue
        zh = f"国务院公布第{'一二三四五'[b - 1]}批国家级非物质文化遗产代表性项目{'扩展' if ext else ''}名录 · {code}"
        cat = ICH_KIND_EN.get(code.split("-")[0])
        en_src = (f"{cat} · " if cat else "") + f"listed {ICH_YEAR[b]} · {code}"
        out["非遗"].append((f[0], f[1] or "", zh, en_src))
    for k in out:     # one entry per name, in the order the data gives (best known first)
        keep = []
        for it in out[k]:
            if it[0] not in seen[k]:
                seen[k].add(it[0])
                keep.append(it)
        out[k] = keep
    return out


PLACE_KINDS = [("遗", ("世界遗产", "World Heritage")), ("5A", ("国家 5A 级旅游景区", "5A scenic areas")),
               ("保", ("全国重点文物保护单位", "National heritage sites (State Council)")), ("非遗", ("国家级非物质文化遗产", "National intangible heritage (State Council)")),
               ("标", ("地理标志产品", "Geographical indications"))]


# ------------------------------------------------------------------ pages

E = html.escape


def T(lang, zh, en):
    return en if lang == "en" else zh


def cname(c, lang, dis=False):
    return (c.get("enDis") if dis and c.get("enDis") else c.get("en") or c["n"]) if lang == "en" else c["n"]


def head(lang, title, desc, path, alt_paths, noindex, depth, extra=""):
    """<head> for a page at SITE + path; alt_paths maps lang -> path of each language version."""
    up = "../" * depth
    links = "".join(f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{SITE}{p}">\n' for l, p in alt_paths.items())
    if alt_paths:
        links += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alt_paths["zh"]}">\n'
    other = {"zh": "en", "en": "zh"}[lang]
    return (f'<!doctype html>\n<html lang="{HTML_LANG[lang]}">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{E(title)}</title>\n<meta name=\"description\" content=\"{E(desc)}\">\n"
            + ('<meta name="robots" content="noindex, follow">\n' if noindex else "")
            + f'<link rel="canonical" href="{SITE}{path}">\n{links}'
            f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="江山图鉴">\n'
            f'<meta property="og:title" content="{E(title)}">\n<meta property="og:description" content="{E(desc)}">\n'
            f'<meta property="og:url" content="{SITE}{path}">\n<meta property="og:image" content="{SITE}/og.png">\n'
            '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta property="og:locale" content="{OG_LOCALE[lang]}">\n<meta property="og:locale:alternate" content="{OG_LOCALE[other]}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">\n<link rel="icon" href="{up}favicon-48.png" sizes="48x48" type="image/png">\n'
            f'<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">\n'
            f'<link rel="stylesheet" href="{up}fonts/brush.css">\n'
            + (f'<link rel="stylesheet" href="{up}fonts/latin.css">\n' if lang == "en" else "")
            + f'<link rel="stylesheet" href="{up}pages.css">\n{extra}{VISIT_COUNT}</head>\n')


def topbar(lang, depth, other_href):
    up = "../" * depth
    return (f'<header class="top"><a class="brand" href="{up}{"?lang=en" if lang == "en" else ""}"><span class="seal" aria-hidden="true"><span>图鉴</span></span>'
            f'<span class="word"><b>江山图鉴</b><i>JIANGSHAN ATLAS</i></span></a>'
            f'<nav><a class="pill ghost" href="{up}{lang}/cities/">{T(lang, "全部城市", "All cities")}</a>'
            f'<a class="pill ghost" href="{other_href}" hreflang="{HREFLANG["en" if lang == "zh" else "zh"]}" lang="{HTML_LANG["en" if lang == "zh" else "zh"]}">'
            f'{"English" if lang == "zh" else "中文"}</a></nav></header>\n')


def footer(lang, depth):
    up = "../" * depth
    return ('<footer class="foot">'
            + T(lang, f'<p>江山图鉴是一张千里江山画风的中国城市地图，不以营利为目的。数字取自官方公开发布的原文；缺数的地方就空着，不填 0，也不拿别的年份补。'
                      f'<a href="{up}about.html">数据来源与许可</a> · <a href="{up}">打开地图</a> · 灵感来自 Andrej Karpathy 的 <a href="https://karpathy.ai/usaciv">usaciv</a></p>',
                f'<p>Jiangshan Atlas is a non-commercial map of China\'s cities in the style of a Song painting. Numbers come from official '
                f'publications; missing values stay empty, never 0 and never another year\'s. <a href="{up}about.html">Sources and licences</a> · '
                f'<a href="{up}?lang=en">Open the map</a> · Inspired by Andrej Karpathy\'s <a href="https://karpathy.ai/usaciv">usaciv</a></p>')
            + "</footer>\n")


def quote_html(c, lang, keys):
    src = c.get("src") or {}
    title, bureau, url, date = src.get("title"), src.get("bureau"), src.get("url"), src.get("date")
    host = re.sub(r"^https?://", "", url or "").split("/")[0]
    mirror = "tjcn.org" in host
    out = []
    for _k, s in keys:
        out.append(f'<blockquote lang="zh-Hans">“{E(s)}”</blockquote>')
    bits = []
    if title:
        bits.append(f'<span lang="zh-Hans">《{E(title)}》</span>')
    if bureau:
        bits.append(T(lang, f"发布：{E(bureau)}", f'Publisher: <span lang="zh-Hans">{E(bureau)}</span>'))
    if date:
        bits.append(E(date))
    if url:
        label = T(lang, "中国统计信息网转载", "reprint at tjcn.org") if mirror else T(lang, "原文", "original")
        bits.append(f'<a href="{E(url)}" rel="nofollow noopener">{label}</a>')
    return "".join(out) + f'<p class="src">{" · ".join(bits)}</p>'


def ribbon_html(c, lang):
    hs = pride_of(c)
    if not hs or not c.get("sat_ok"):    # without the satellite measures the ranking would pick a different best fact
        return ""
    m, r, n, q = hs[0]
    if m[3]:                # a satellite estimate: no sentence to show it with
        return ""
    ev = evidence(c, m[0])
    if not ev:
        return ""
    rank = (T(lang, f"全国第 {r}", f"#{r} in China") if r <= 30
            else T(lang, f"全国前 {max(1, js_round(q * 100))}%", f"top {max(1, js_round(q * 100))}%"))
    in_five = m[0] in [k for k, *_ in METS]
    src = (f'<p class="src"><a href="#m-{m[0]}">{T(lang, "原句见下", "Source sentence below")}</a></p>' if in_five
           else f'<div class="q">{quote_html(c, lang, ev[1])}</div>')
    return (f'<section class="ribbon"><small>{T(lang, "这座城最厉害的一件事", "What it does best")}</small>'
            f'<b>{E(T(lang, *m[4]))} · {rank}</b><em>{m[5](c, lang == "en")}</em></section>{src}\n')


def numbers_html(c, lang):
    rows, missing = [], []
    for k, lab, f in METS:
        ev = evidence(c, k) if c.get(k) is not None and k in c["prk"] else None
        if not ev:
            missing.append(T(lang, *lab))
            continue
        r, n = c["prk"][k]
        p = max(3, js_round((1 - (r - 1) / n) * 100))
        v, unit = split_num(f(c, lang == "en"))
        how = T(lang, *HOW[ev[0]])
        census = (T(lang, "2020 年的数来自第七次全国人口普查（国家统计局）。", "The 2020 figure is from the seventh national census (National Bureau of Statistics).")
                  if k == "dpop" else "")
        rows.append(f'<li class="met" id="m-{k}"><span class="md" style="--p:{p}%"><span><b>{E(v)}</b>{f"<small>{E(unit)}</small>" if unit else ""}</span></span>'
                    f'<div class="body"><h3>{E(T(lang, *lab))}</h3><span class="rank{" top" if r <= 10 else ""}">'
                    f'{T(lang, f"全国第 {r}", f"#{r} in China")}<small> / {n}</small></span>'
                    f'<p class="how">{E(how)} {E(census)}</p>{quote_html(c, lang, ev[1])}</div></li>')
    if not rows:        # owner, 2026-12-23: an empty card is not the first thing a visitor reads; missing_note() says it at the end
        return ""
    note = ""
    if missing:
        note = f'<p class="none">{T(lang, "暂缺（还没有对得上公报原句的数字）：", "Not shown (no matching sentence yet): ")}{E(T(lang, "、", ", ").join(missing))}</p>'
    return (f'<section class="card"><h2>{T(lang, "五个数", "Five numbers")}<small>{T(lang, "2023 年统计公报 · 全国排名", "2023 communiqués · national rank")}</small></h2>'
            f'<ol class="mets">{"".join(rows)}</ol>{note}</section>\n')


def missing_note(lang):
    """The page's last line when none of the five numbers has its sentence yet (missing is named, never filled)."""
    return (f'<p class="none tail">{T(lang, "这座城 2023 年的统计数字，还没有找到能对上公报原句的，所以没有列出。", "None of this city\'s 2023 figures has been matched to a sentence in its communiqué yet, so none are shown.")}</p>\n')


def places_html(pl, lang):
    blocks = []
    for k, lab in PLACE_KINDS:
        items = pl[k]          # the same items in both languages; one with no English name in the data keeps its Chinese name
        if not items:
            continue
        more = len(items) > CAP
        lis = "".join(f'<li><b{"" if lang == "zh" or it[1] else " lang=zh-Hans"}>{E(it[1] if lang == "en" and it[1] else it[0])}'
                      f'{f" <small lang=zh-Hans>{E(it[0])}</small>" if lang == "en" and it[1] and k == "非遗" else ""}</b>'
                      f'<span class="src">{E(it[2] if lang == "zh" else it[3])}</span></li>' for it in items[:CAP])
        blocks.append(f'<div class="kind"><h3><i class="tg tg-{"fy" if k == "非遗" else "gi" if k == "标" else "wh" if k == "遗" else "a5" if k == "5A" else "gb"}"></i>'
                      f'{T(lang, *lab)}{"<small>English names are our translation</small>" if lang == "en" and k == "非遗" else ""}</h3><ul class="places">{lis}</ul>'
                      + (f'<p class="none">{T(lang, f"只列前 {CAP} 项。", f"First {CAP} only.")}</p>' if more else "") + "</div>")
    if not blocks:
        return ""
    return (f'<section class="card"><h2>{T(lang, "名胜、古迹和非遗", "Heritage")}<small>{T(lang, "名单原文 · 名录不全，只列名字", "From the official lists · names only, lists incomplete")}</small></h2>'
            f'{"".join(blocks)}</section>\n')


def named_places(pl, lang, n=3):
    """The first few names, best known first, each once (杭州西湖 is both World Heritage and 5A)."""
    return list(dict.fromkeys(it[0] if lang == "zh" else it[1] for k, _ in PLACE_KINDS for it in pl[k] if lang == "zh" or it[1]))[:n]


def life_years(p, lang):
    """The app's lifeYears, with years before the common era written as 前551 / 551 BC instead of -551."""
    def y(v):
        return "?" if v is None else str(v) if v > 0 else T(lang, f"前{-v}", f"{-v} BC")
    return f"{y(p[2])}–{y(p[3])}" if p[2] or p[3] else ""


def cbdb_credit(lang, up):
    return T(lang,
             f'人物据中国历代人物传记资料库（China Biographical Database, CBDB）2025-10-10 版整理，'
             f'<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans">CC BY-NC-SA 4.0</a>'
             f'（<a href="https://cbdb.hsites.harvard.edu/">CBDB 官网</a>）。我们做了改动：只收在维基百科有词条的人（按维基数据排先后），'
             f'把籍贯、居住、任官、葬地按经纬度归到今天的地级市，繁体转为简体；整理后的人物数据同样以 CC BY-NC-SA 4.0 提供，只可非商业使用。'
             f'本站与 CBDB、哈佛大学等机构没有隶属或认可关系；数据按原样提供，不作保证。<a href="{up}about.html">详见「关于」</a>',
             f'People from the China Biographical Database (CBDB), release 2025-10-10, '
             f'<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a> (<a href="https://cbdb.hsites.harvard.edu/">CBDB</a>). '
             f'Adapted: people with a Wikipedia article, ranked with Wikidata; places filed under today\'s cities; simplified characters. '
             f'Offered under the same licence, non-commercial; no endorsement by CBDB or its partners is implied; provided as is. '
             f'<a href="{up}about.html">About</a>')


def people_html(c, lang, ppl, up, linked=frozenset()):
    """linked: the CBDB ids that have a page of their own (tools/person_pages.py choose()); their cards open it."""
    cp = ppl["cities"].get(c["id"])
    if not cp:
        return ""
    lis = []
    for pid, ks in cp["top"][:TOP_PEOPLE]:
        p = ppl["people"].get(str(pid))
        if not p:
            continue
        kinds = T(lang, "、", ", ").join(T(lang, *KIND16[k]) for k in ks if k in KIND16)
        nm = p[1] if lang == "en" and p[1] else p[0]
        meta = " · ".join(x for x in [f'<span lang="zh-Hans">{E(p[4])}</span>' if lang == "en" and p[4] else E(p[4] or ""), E(life_years(p, lang))] if x)
        name = f'<a href="{up}{lang}/person/{pid}/">{E(nm)}</a>' if str(pid) in linked else E(nm)
        lis.append(f'<li{' class="go"' if str(pid) in linked else ""}><i aria-hidden="true">{E(p[0][:1])}</i><b>{name}</b>{f"<small lang=zh-Hans>{E(p[0])}</small>" if lang == "en" else ""}'
                   f'<span>{meta}</span><em>{E(kinds)}</em></li>')
    if not lis:
        return ""
    total = cp["n"]
    return (f'<section class="card"><h2>{T(lang, "和这座城有关的历史人物", "People of the past tied to this city")}'
            f'<small>{T(lang, f"共 {total} 位，按维基百科语种数排先后", f"{total} in all, ordered by Wikipedia languages")}</small></h2>'
            f'<ol class="people">{"".join(lis)}</ol><p class="credit">{cbdb_credit(lang, up)}</p></section>\n')


def counties_html(c, lang, cv):
    rs = cv["counties"].get(c["id"]) or []
    if not rs:
        return ""
    names = [r[5] or r[1] if lang == "en" else r[1] for r in rs]
    return (f'<section class="card"><h2>{T(lang, "下辖区县", "Counties")}<small>{T(lang, f"{len(rs)} 个", f"{len(rs)}")}</small></h2>'
            f'<p class="plain">{E(T(lang, "、", ", ").join(names))}</p></section>\n')


# ------------------------------------------------------------------ the next city, and "I have been here" (owner, 2026-12-23)
# Real visitors land on one city page from a search and stop there; the one who stayed longest went on to the next
# cities over the provincial border by way of the directory. So: the nearest cities, any province, high on the page as
# a stack of cards to flick through (plain links without the script); and a stamp for "I have been here", kept in this
# browser in the list that 古人与我 and the map's 我的江山 already read (jsatlas-been). Nothing about it is sent, not even a
# count: the owner decided on 2026-12-05 that the cities a visitor has been to stay in their browser (docs/DECISIONS.md).

COMPASS = [("东", "east"), ("东北", "northeast"), ("北", "north"), ("西北", "northwest"),
           ("西", "west"), ("西南", "southwest"), ("南", "south"), ("东南", "southeast")]


def full_name(c, lang, D):
    """The name a page or card calls a city: 青海's 海南州 and 吉林's 吉林市 by their full names in Chinese, so they are not
    read as the provinces; in English the disambiguated name (Suzhou (Jiangsu))."""
    return c["full"] if lang == "zh" and c["n"] in D["prov_names"] and c["kind"] not in ("municipality", "sar") else cname(c, lang, True)


HOOK = {"遗": ("名胜：", "Heritage: "), "5A": ("名胜：", "Heritage: "), "保": ("名胜：", "Heritage: "),
        "非遗": ("非遗：", "Heritage: "), "标": ("特产：", "Local product: ")}


def near_of(c, cities, n=NEAR_N):
    """The n cities nearest to c on the map's frame (Albers equal-area, km), nearest first; ties by id."""
    return sorted((x for x in cities if x["id"] != c["id"]), key=lambda x: (math.hypot(x["x"] - c["x"], x["y"] - c["y"]), x["id"]))[:n]


def way(a, b):
    """((方向, direction), km) from a to b: one of eight directions (the frame's y grows southwards) and the straight
    distance between the two cities' points, to 5 km under 100 km and to 10 km above."""
    dx, dy = b["x"] - a["x"], a["y"] - b["y"]
    d = math.hypot(dx, dy)
    k = js_round(math.degrees(math.atan2(dy, dx)) / 45) % 8
    return COMPASS[k], (max(5, js_round(d / 5) * 5) if d < 100 else js_round(d / 10) * 10)


def near_html(c, lang, D, up):
    cards = []
    for x in near_of(c, D["cities"]):
        (dz, de), km = way(c, x)
        pv = D["prov"].get(x["prov"])
        pn = (pv["en"] if lang == "en" else pv["zh"]) if pv and x["kind"] not in ("municipality", "sar") else ""
        where = T(lang, f"往{dz}约 {km} 公里", f"about {km} km {de}")
        # the same best-known place in both languages; without an English name it stays in Chinese, as in the lists below
        place = next(((k, it) for k, _ in PLACE_KINDS for it in D["places"][x["id"]][k]), None)
        cp = D["people"]["cities"].get(x["id"])
        who = []
        for pid, _ in (cp["top"] if cp else [])[:2]:
            p = D["people"]["people"].get(str(pid))
            if p:
                who.append(E(p[1]) if lang == "en" and p[1] else E(p[0]) if lang == "zh" else f'<span lang=zh-Hans>{E(p[0])}</span>')
        hooks = ""
        if place:
            k, it = place
            hooks += (f'<em>{T(lang, *HOOK[k])}<span{"" if lang == "zh" or it[1] else " lang=zh-Hans"}>{E(it[1] if lang == "en" and it[1] else it[0])}</span></em>')
        if who:
            hooks += f'<em>{T(lang, "古人：", "People: ")}{T(lang, "、", ", ").join(who)}</em>'
        cards.append(f'<a class="nc" href="{up}{lang}/city/{x["id"]}/" draggable="false"><span class="seal" aria-hidden="true"><span>{E(x["n"][:2])}</span></span>'
                     f'<span class="nt"><b>{E(full_name(x, lang, D))}</b><small>{E(" · ".join(v for v in (pn, where) if v))}</small>{hooks}</span>'
                     f'<i class="go" aria-hidden="true">›</i></a>')
    if not cards:
        return ""
    return (f'<section class="card near"><h2>{T(lang, "附近的城", "Nearby cities")}<small>{T(lang, "按直线距离，不分省", "As the crow flies, across provinces")}</small></h2>'
            f'<div class="deck" data-deck>{"".join(cards)}</div>'
            f'<div class="deck-ctl" data-deck-ctl hidden><button type="button" class="pill ghost" data-deck-next>{T(lang, "换一张", "Next card")} ↻</button>'
            f'<span class="n" data-deck-n></span><span class="sr" aria-live="polite" data-deck-sr></span></div></section>\n')


def stamp_html(c, lang, up):
    """Hidden until the page's script runs: without it there is nothing to keep the stamp in."""
    unit = '<span data-stamp-unit></span>' if lang == "en" else ""
    return (f'<div class="stamp" data-stamp="{c["id"]}" hidden><button type="button" class="pill ghost stampbtn" aria-pressed="false" data-stamp-btn'
            f' aria-label="{T(lang, "我去过这里", "I have been here")}">'
            f'<span class="ink" aria-hidden="true"><span>到此</span></span><span data-stamp-lab>{T(lang, "去过这里？盖个印", "Been here? Stamp it")}</span></button>'
            f'<span class="sr" data-stamp-sr aria-live="polite"></span><p class="tally" data-stamp-tally hidden>'
            f'<span class="cnt" aria-hidden="true">{T(lang, "你去过 ", "You have been to ")}<span class="roll" data-roll></span>{T(lang, " 座城", " ")}{unit}</span>'
            f'<a href="{up}{lang}/people/#been">{T(lang, "哪位古人和你走过同样的城", "Who of the past walked the same cities")} →</a>'
            f'<small>{T(lang, "只记在这台设备的浏览器里，不上传", "Kept only in this browser on this device; nothing is sent")}</small></p></div>')


PAGE_JS = r"""  // the stamp: this city goes into "the cities I have been to" (jsatlas-been), the list 古人与我 and the map's 我的江山 read
  var K = "jsatlas-been", st = d.querySelector("[data-stamp]"), mem = null;
  function get() {                // six-digit ids only, each once, whatever else the list holds
    var a = mem;
    if (!a) { try { a = JSON.parse(localStorage.getItem(K) || "[]"); } catch (e) { a = []; } }
    return Array.isArray(a) ? a.filter(function (x, i) { return typeof x === "string" && /^\d{6}$/.test(x) && a.indexOf(x) === i; }) : [];
  }
  function put(a) { try { localStorage.setItem(K, JSON.stringify(a)); mem = null; } catch (e) { mem = a; } }   // storage blocked: this visit only
  if (st) {
    var id = st.getAttribute("data-stamp"), btn = st.querySelector("[data-stamp-btn]"), lab = st.querySelector("[data-stamp-lab]"), ink = st.querySelector(".ink"),
      tally = st.querySelector("[data-stamp-tally]"), roll = st.querySelector("[data-roll]"), sr = st.querySelector("[data-stamp-sr]"), unit = st.querySelector("[data-stamp-unit]");
    var odo = function (n, anim) {          // an odometer: one column of 0-9 per digit, each slides to its digit
      var s = String(n), i, c;
      if (roll.children.length !== s.length) { roll.innerHTML = ""; anim = false;
        for (i = 0; i < s.length; i++) { c = d.createElement("span"); c.className = "dg"; c.innerHTML = "<span>0<br>1<br>2<br>3<br>4<br>5<br>6<br>7<br>8<br>9</span>"; roll.appendChild(c); } }
      for (i = 0; i < s.length; i++) { c = roll.children[i].firstChild; if (!anim || RM) { c.style.transition = "none"; }
        c.style.transform = "translateY(" + (-s.charAt(i)) + "em)"; if (!anim || RM) { void c.offsetWidth; c.style.transition = ""; } }
    };
    var draw = function (anim) {
      var b = get(), on = b.indexOf(id) >= 0;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      lab.textContent = on ? (EN ? "Stamped" : "盖过了") : (EN ? "Been here? Stamp it" : "去过这里？盖个印");
      tally.hidden = !b.length; if (!b.length) { sr.textContent = anim ? (EN ? "Stamp taken off" : "已取消") : ""; return; }
      odo(b.length, anim);
      if (unit) unit.textContent = b.length === 1 ? "city" : "cities";
      sr.textContent = !anim ? "" : EN ? "You have been to " + b.length + (b.length === 1 ? " city" : " cities") : "你去过 " + b.length + " 座城";
    };
    var burst = function () {
      if (RM) return;
      ink.classList.remove("thud"); void ink.offsetWidth; ink.classList.add("thud");
      for (var k = 0; k < 10; k++) { var p = d.createElement("i"), a = k / 10 * 6.283 + Math.random() * .5, r = 22 + Math.random() * 16;
        p.className = "spark"; p.style.setProperty("--dx", (Math.cos(a) * r).toFixed(1) + "px"); p.style.setProperty("--dy", (Math.sin(a) * r).toFixed(1) + "px");
        ink.appendChild(p); setTimeout(function (q) { return function () { if (q.parentNode) q.parentNode.removeChild(q); }; }(p), 700); }
    };
    btn.addEventListener("click", function () {      // nothing is sent: not even a count (owner, 2026-12-05)
      var b = get(), on = b.indexOf(id) >= 0;
      if (on) b = b.filter(function (x) { return x !== id; }); else { b.push(id); burst(); }
      put(b); draw(true);
    });
    st.hidden = false; draw(false);
    window.addEventListener("pageshow", function (e) { if (e.persisted) draw(false); });   // back from 古人与我, where cities can be taken off
  }
  // the nearby cities: a stack; flick the top card away or press 换一张 and it goes to the back; tap it to go there
  var deck = d.querySelector("[data-deck]"), ctl = d.querySelector("[data-deck-ctl]");
  if (deck && ctl && deck.children.length > 1) {
    var cards = [].slice.call(deck.children), n = cards.length, top = 0, cnt = ctl.querySelector("[data-deck-n]"), dsr = ctl.querySelector("[data-deck-sr]"), busy = 0;
    var lay = function () {
      cards.forEach(function (c, i) { var k = (i - top + n) % n; c.style.setProperty("--k", k); c.style.zIndex = n - k;
        c.classList.toggle("far", k > 2); c.tabIndex = k ? -1 : 0; if (k) c.setAttribute("aria-hidden", "true"); else c.removeAttribute("aria-hidden"); });
      cnt.textContent = (top + 1) + " / " + n;
    };
    var next = function (dir) {
      if (busy) return; var c = cards[top];
      var go = function () { c.classList.remove("out-l", "out-r"); c.style.transform = ""; top = (top + 1) % n; lay(); busy = 0;
        dsr.textContent = cnt.textContent + " " + cards[top].querySelector("b").textContent; };
      if (RM) { go(); return; }
      busy = 1; c.style.transform = ""; c.classList.add(dir < 0 ? "out-l" : "out-r"); setTimeout(go, 240);
    };
    deck.classList.add("stack", "still"); ctl.hidden = false; lay();       // "still": the stack forms without a fan-out on load
    void deck.offsetWidth; deck.classList.remove("still");
    ctl.querySelector("[data-deck-next]").addEventListener("click", function () { next(-1); });
    var x0 = 0, dx = 0, t0 = 0, drag = 0, moved = 0;
    deck.addEventListener("pointerdown", function (e) { if (busy || !cards[top].contains(e.target) || e.button > 0) return;
      drag = 1; moved = 0; dx = 0; x0 = e.clientX; t0 = Date.now(); cards[top].classList.add("drag"); });
    deck.addEventListener("pointermove", function (e) { if (!drag) return; if (e.pointerType === "mouse" && !e.buttons) { end(); return; } dx = e.clientX - x0;
      if (Math.abs(dx) > 8 && !moved) { moved = 1; try { deck.setPointerCapture(e.pointerId); } catch (x) { } }
      if (moved) cards[top].style.transform = "translateX(" + dx + "px) rotate(" + (dx / 18).toFixed(2) + "deg)"; });
    var end = function () { if (!drag) return; drag = 0; var c = cards[top], v = Math.abs(dx) / Math.max(1, Date.now() - t0);
      c.classList.remove("drag"); if (moved && (Math.abs(dx) > 70 || (v > .5 && Math.abs(dx) > 24))) next(dx < 0 ? -1 : 1); else c.style.transform = ""; };
    window.addEventListener("pointerup", end); window.addEventListener("pointercancel", end);   // let go outside the cards too
    deck.addEventListener("click", function (e) { if (moved) { e.preventDefault(); moved = 0; } }, true);   // a flick is not a tap
  }
"""


def page_script(lang):
    """The city page's one script: the stamp and the stack of nearby cities. Plain ES5, like the other pages."""
    return ("<script>\n(function () {\n"
            f'  var d = document, EN = {"true" if lang == "en" else "false"}, RM = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);\n'
            + PAGE_JS + "})();\n</script>\n")


def city_url(lang, cid):
    return f"/{lang}/city/{cid}/"


def city_links(cs, lang, up):
    return "".join('<li><a href="' + f"{up}{lang}/city/{x['id']}/" + '">' + E(cname(x, lang, True)) + "</a></li>" for x in cs)


def prov_url(lang, pid):
    return f"/{lang}/province/{pid}/"


def title_parts(c, lang, pl, has_people):
    shown = {k for k, *_ in METS if c.get(k) is not None and k in c["prk"] and evidence(c, k)}
    stats = [x for k, x in (("popAny", ("常住人口", "population")), ("month", ("收入", "income"))) if k in shown]
    if len(stats) < 2 and ("gdp" in shown or "day" in shown):
        stats.append(("经济", "economy"))
    rest = []
    if any(pl[k] for k, _ in PLACE_KINDS):
        rest.append(("名胜", "heritage"))
    if has_people:
        rest.append(("历史人物", "famous people"))
    words = [T(lang, *x) for x in stats + rest]
    if not words:
        return ""
    if lang == "zh":
        s = "、".join(words[:-1]) + ("与" if len(words) > 1 else "") + words[-1]
        return ("2023 年" if stats else "") + s
    return (", ".join(words[:-1]) + " and " + words[-1]) if len(words) > 1 else words[0]


def is_thin(c, pl, has_people):
    """THIN: fewer than two of the page's three parts (sourced numbers, named heritage, historical people).

    Heritage and people count as much as numbers: they are what nobody else puts on one page (the research's long tail,
    「绍兴 历史名人」), and many big cities' 2023 numbers still wait for their sentences (成都, 西安, 青岛)."""
    sourced = any(c.get(k) is not None and k in c["prk"] and evidence(c, k) for k, *_ in METS)
    return sourced + any(pl[k] for k, _ in PLACE_KINDS) + bool(has_people) < 2


def describe(c, lang, prov, pl, ppl):
    bits = []
    for k, lab, f in METS[:4]:
        if c.get(k) is not None and k in c["prk"] and evidence(c, k):
            r, n = c["prk"][k]
            bits.append(T(lang, f"{lab[0]} {f(c, False)}（全国第 {r}）", f"{lab[1].lower()} {f(c, True)} (#{r} in China)"))
    names = named_places(pl, lang)
    cp = ppl["cities"].get(c["id"])
    who = []
    if cp:
        for pid, _ in cp["top"][:3]:
            p = ppl["people"].get(str(pid))
            if p:
                who.append(p[1] if lang == "en" and p[1] else p[0])
    where = cname(c, lang, True)
    if lang == "zh":
        s = f"{c['n']}（{prov + '，' if prov else ''}{KIND[c['kind']][0]}）"
        if bits:
            s += "：2023 年" + "，".join(bits) + "。"
        else:
            s += "。"
        if names:
            s += "名胜有" + "、".join(names) + "。"
        if who:
            s += "历史人物有" + "、".join(who) + "。"
        return s + ("每个数字附统计公报原句。" if bits else "")
    s = f"{where} ({KIND[c['kind']][1]}{', ' + prov if prov else ''})"
    s += (": in 2023, " + "; ".join(bits) + ".") if bits else "."
    if names:
        s += " Heritage: " + ", ".join(names) + "."
    if who:
        s += " People of the past: " + ", ".join(who) + "."
    return s + (" Every number with its source sentence." if bits else "")


def city_page(c, lang, D):
    pv = D["prov"].get(c["prov"])
    show_prov = pv and c["kind"] not in ("municipality", "sar")
    prov_name = (pv["en"] if lang == "en" else pv["zh"]) if show_prov else ""
    pl, ppl, cv = D["places"][c["id"]], D["people"], D["cv"]
    has_people = bool(ppl["cities"].get(c["id"]))
    thin = is_thin(c, pl, has_people)
    parts = title_parts(c, lang, pl, has_people)
    nm = full_name(c, lang, D)
    title = T(lang, f"{nm}：{parts or '城市档案'} · 江山图鉴", f"{nm}: {parts or 'city profile'} · Jiangshan Atlas")
    path = city_url(lang, c["id"])
    alts = {l: city_url(l, c["id"]) for l in LANGS}
    up = "../../../"
    nk = len(cv["counties"].get(c["id"]) or [])
    meta = [prov_name, T(lang, *KIND[c["kind"]]), T(lang, f"{nk} 个区县", f"{nk} counties") if nk else ""]
    other_name = c.get("en") if lang == "zh" else c["n"]
    open_href = f'{up}?city={c["id"]}' + ("&amp;lang=en" if lang == "en" else "")
    sibs = sorted((x for x in D["cities"] if x["prov"] == c["prov"] and x["id"] != c["id"]), key=lambda x: -(x.get("popAny") or 0))
    crumbs = (f'<nav class="crumbs" aria-label="{T(lang, "位置", "Breadcrumb")}"><a href="{up}{lang}/cities/">{T(lang, "全部城市", "All cities")}</a>'
              + (f' <i>›</i> <a href="{up}{lang}/province/{c["prov"]}/">{E(prov_name)}</a>' if show_prov else "")
              + f' <i>›</i> <span>{E(cname(c, lang))}</span></nav>')
    body = (f'<main>\n{crumbs}\n<section class="hero card"><span class="seal big" aria-hidden="true"><span>{E(c["n"][:2])}</span></span>'
            f'<div><h1>{E(cname(c, lang))}</h1><p class="other" lang="{HTML_LANG["en" if lang == "zh" else "zh"]}">{E(other_name or "")}</p>'
            f'<p class="meta">{E(" · ".join(x for x in meta if x))}</p></div>'
            f'<a class="pill primary open" href="{open_href}">{T(lang, "在地图上打开", "Open on the map")} →</a>{stamp_html(c, lang, up)}</section>\n'
            + ribbon_html(c, lang) + near_html(c, lang, D, up)        # the next city just under the first screen, never a long scroll away
            + numbers_html(c, lang) + places_html(pl, lang) + people_html(c, lang, ppl, up, D.get("person_ids", frozenset())) + counties_html(c, lang, cv))
    if sibs or show_prov:
        body += (f'<section class="card"><h2>{T(lang, f"{prov_name}的其他城市", f"Other cities in {prov_name}") if show_prov else T(lang, "其他城市", "Other cities")}</h2>'
                 f'<ul class="chips links">{city_links(sibs, lang, up)}</ul>'
                 + (f'<p><a class="pill" href="{up}{lang}/province/{c["prov"]}/">{T(lang, f"{prov_name}全部城市", f"All of {prov_name}")} →</a></p>' if show_prov else "")
                 + "</section>\n")
    if not any(c.get(k) is not None and k in c["prk"] and evidence(c, k) for k, *_ in METS):
        body += missing_note(lang)
    body += "</main>\n"
    page = (head(lang, title, describe(c, lang, prov_name, pl, ppl), path, alts, thin, 3)
            + "<body>\n" + topbar(lang, 3, f'{up}{"zh" if lang == "en" else "en"}/city/{c["id"]}/') + body + page_script(lang) + footer(lang, 3) + "</body>\n</html>\n")
    return page, thin


def province_page(pid, lang, D):
    pv = D["prov"][pid]
    cs = sorted((c for c in D["cities"] if c["prov"] == pid), key=lambda x: -(x.get("popAny") or 0))
    single = len(cs) == 1
    name = pv["en"] if lang == "en" else pv["zh"]
    up = "../../../"
    title = T(lang, f"{name}的 {len(cs)} 座城：人口、收入、名胜与历史人物 · 江山图鉴", f"{name}: {len(cs)} cities, their people, heritage and numbers · Jiangshan Atlas")
    names = "、".join(c["n"] for c in cs[:8]) if lang == "zh" else ", ".join(cname(c, "en", True) for c in cs[:8])
    desc = T(lang, f"{name}的 {len(cs)} 座城：{names}{'等' if len(cs) > 8 else ''}。每座城一页，数字附官方原文。",
             f"{name}: {len(cs)} cities — {names}{' and more' if len(cs) > 8 else ''}. One page per city, every number with its source.")
    cards = []
    for c in cs:
        pl = D["places"][c["id"]]
        named = named_places(pl, lang)
        em = "<em>" + E(T(lang, "、", ", ").join(named)) + "</em>" if named else ""
        cards.append(f'<li><a href="{up}{lang}/city/{c["id"]}/"><b>{E(cname(c, lang, True))}</b>'
                     f'<small lang="{HTML_LANG["en" if lang == "zh" else "zh"]}">{E((c.get("en") if lang == "zh" else c["n"]) or "")}</small>'
                     f'<span>{E(T(lang, *KIND[c["kind"]]))}</span>{em}</a></li>')
    others = "".join(f'<li><a href="{up}{lang}/province/{p}/">{E(D["prov"][p]["en"] if lang == "en" else D["prov"][p]["zh"])}</a></li>'
                     for p in D["prov_ids"] if p != pid)
    body = (f'<main>\n<nav class="crumbs"><a href="{up}{lang}/cities/">{T(lang, "全部城市", "All cities")}</a> <i>›</i> <span>{E(name)}</span></nav>\n'
            f'<section class="hero card"><span class="seal big" aria-hidden="true"><span>{E(pv["zh"][:2])}</span></span><div><h1>{E(name)}</h1>'
            f'<p class="other" lang="{HTML_LANG["en" if lang == "zh" else "zh"]}">{E(pv["zh"] if lang == "en" else pv["en"])}</p>'
            f'<p class="meta">{T(lang, f"{len(cs)} 座城", f"{len(cs)} cities")}</p></div></section>\n'
            f'<section class="card"><h2>{T(lang, "城市", "Cities")}<small>{T(lang, "按常住人口排", "by population")}</small></h2><ul class="cities">{"".join(cards)}</ul></section>\n'
            f'<section class="card"><h2>{T(lang, "其他省份", "Other provinces")}</h2><ul class="chips links">{others}</ul></section>\n</main>\n')
    alts = {l: prov_url(l, pid) for l in LANGS}
    page = (head(lang, title, desc, prov_url(lang, pid), alts, single, 3) + "<body>\n"
            + topbar(lang, 3, f'{up}{"zh" if lang == "en" else "en"}/province/{pid}/') + body + footer(lang, 3) + "</body>\n</html>\n")
    return page, single


def directory_page(lang, D):
    up = "../../"
    groups = []
    for pid in D["prov_ids"] + [p for p in ("81", "82") if p in D["prov"]]:
        cs = sorted((c for c in D["cities"] if c["prov"] == pid), key=lambda x: -(x.get("popAny") or 0))
        if not cs:
            continue
        nm = D["prov"][pid]["en"] if lang == "en" else D["prov"][pid]["zh"]
        h = f'<a href="{up}{lang}/province/{pid}/">{E(nm)}</a>' if pid in D["prov_ids"] else E(nm)
        groups.append(f'<section class="card prov"><h2>{h}<small>{T(lang, f"{len(cs)} 座城", f"{len(cs)} cities")}</small></h2><ul class="chips links">'
                      + "".join(f'<li><a href="{up}{lang}/city/{c["id"]}/">{E(cname(c, lang, True))}</a></li>' for c in cs) + "</ul></section>")
    n = len(D["cities"])
    title = T(lang, f"中国 {n} 座城市一览：人口、收入、名胜与历史人物 · 江山图鉴", f"All {n} cities of China: population, income, heritage and famous people · Jiangshan Atlas")
    desc = T(lang, f"按省份排列的 {n} 座中国地级城市，每座城一页：2023 年常住人口、收入、经济，名胜古迹和历史人物，数字附官方原文。",
             f"China's {n} prefecture-level cities by province, one page each: 2023 population, income and economy, heritage and people of the past, every number with its source.")
    body = (f'<main>\n<section class="hero card"><div><h1>{T(lang, f"全部 {n} 座城", f"All {n} cities")}</h1>'
            f'<p class="meta">{T(lang, "按省份排列；点城市名看这座城的数字、名胜和历史人物", "By province; open a city for its numbers, heritage and people of the past")}</p></div>'
            f'<a class="pill primary open" href="{up}{"?lang=en" if lang == "en" else ""}">{T(lang, "打开地图", "Open the map")} →</a></section>\n'
            + "\n".join(groups) + "\n</main>\n")
    alts = {l: f"/{l}/cities/" for l in LANGS}
    return (head(lang, title, desc, f"/{lang}/cities/", alts, False, 2) + "<body>\n"
            + topbar(lang, 2, f'{up}{"zh" if lang == "en" else "en"}/cities/') + body + footer(lang, 2) + "</body>\n</html>\n")


# ------------------------------------------------------------------ the whole set

def load(data_dir=SRC):
    j = lambda f: json.load(open(os.path.join(data_dir, f), encoding="utf-8"))  # noqa: E731
    cities = j("cities.json")
    sat = raster_numbers(j("geo.json"), cities, data_dir)
    derive(cities, sat)
    provs = {p["id"]: p for p in j("provinces.json")}
    pr = j("pride.json")
    prov_ids = sorted({c["prov"] for c in cities} - {"81", "82"})
    return dict(cities=cities, prov=provs, prov_ids=prov_ids, prov_names={p["zh"] for p in provs.values()}, cv=j("cityview.json"),
                people=j("people.json"), places={c["id"]: places(c["id"], pr) for c in cities}, satellite=sat is not None)


def build(out, data_dir=SRC):
    """Write every page under out; returns [(path, {lang: path} or None, indexable)] for the sitemap."""
    import shutil
    D = load(data_dir)
    import person_pages           # here, not at the top: it imports this module
    D["person_ids"] = frozenset(person_pages.choose(D))      # the people with a page of their own, linked from each city
    for lang in LANGS:            # pages of a city no longer in the data must not linger with old numbers
        shutil.rmtree(os.path.join(out, lang), ignore_errors=True)
    shutil.copy2(os.path.join(ROOT, "tools", "site", "pages.css"), os.path.join(out, "pages.css"))
    pages = []

    def write(path, text):
        f = os.path.join(out, path.strip("/"), "index.html")
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)

    for c in D["cities"]:
        alts = {l: city_url(l, c["id"]) for l in LANGS}
        for lang in LANGS:
            text, thin = city_page(c, lang, D)
            write(city_url(lang, c["id"]), text)
            pages.append((city_url(lang, c["id"]), alts, not thin))
    for pid in D["prov_ids"]:
        alts = {l: prov_url(l, pid) for l in LANGS}
        for lang in LANGS:
            text, single = province_page(pid, lang, D)
            write(prov_url(lang, pid), text)
            pages.append((prov_url(lang, pid), alts, not single))
    for lang in LANGS:
        write(f"/{lang}/cities/", directory_page(lang, D))
        pages.append((f"/{lang}/cities/", {l: f"/{l}/cities/" for l in LANGS}, True))
    return pages, D


def brush_chars(D):
    """Every character the pages set in the brush font (names, seals, ribbon labels), so brush.css can stay small."""
    s = set("江山图鉴全部座城国第前%·0123456789 到此")
    s.update(chr(i) for i in range(0x21, 0x7f))
    for c in D["cities"]:
        s.update(c["n"] + (c.get("full") or "") + (c.get("en") or "") + (c.get("enDis") or ""))
    for p in D["prov"].values():
        s.update(p["zh"] + p["en"])
    for p in PRIDE:
        s.update(p[4][0] + p[4][1])
    return s


def intro_html(D):
    """The home page's crawlable introduction: what the map is, and plain links to the directory, provinces and about."""
    n = len(D["cities"])
    provs = lambda lang: "".join(f'<a href="{lang}/province/{p}/">{E(D["prov"][p]["en"] if lang == "en" else D["prov"][p]["zh"])}</a> '  # noqa: E731
                                 for p in D["prov_ids"])
    return (f'<section class="site-intro" aria-label="江山图鉴">\n<h1>江山图鉴</h1>\n'
            f'<p>一张千里江山画风的中国城市地图：{n} 座城的常住人口、收入、经济，名胜古迹和历史人物。数字取自官方公开发布的原文，点开能看到原句和出处；缺数的地方就空着。</p>\n'
            f'<p>灵感和地图框架来自 Andrej Karpathy 的 <a href="https://karpathy.ai/usaciv">usaciv</a>（美国城市版），这里是中国版。</p>\n'
            f'<p><a href="zh/cities/">全部 {n} 座城</a> · <a href="about.html">数据来源与许可</a></p>\n'
            f'<nav aria-label="按省份">{provs("zh")}</nav>\n'
            f'<div lang="en"><h2>Jiangshan Atlas</h2>\n<p>A map of China\'s {n} cities in the style of the Song painting A Thousand Li of Rivers and Mountains: '
            f'population, income and economy, heritage and people of the past. Numbers come from official publications, with the original sentence one tap away; missing values stay empty.</p>\n'
            f'<p>Inspired by Andrej Karpathy\'s <a href="https://karpathy.ai/usaciv">usaciv</a>, the map of US cities; this is the China version.</p>\n'
            f'<p><a href="en/cities/">All {n} cities</a> · <a href="about.html">Sources and licences</a></p>\n'
            f'<nav aria-label="By province">{provs("en")}</nav></div>\n</section>\n')
