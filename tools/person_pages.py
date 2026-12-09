"""「古人与我」: one plain page per well-known person of the past, and a page that ties them to the visitor
(docs/plans/2026-12-05-endgame-brainstorm.md, parts 4 and 5; path 甲).

tools/build_site.py calls build(out, D) after city_pages.build. Everything comes from people.json (CBDB 2025-10-10, as the
app reads it), cities.json and geo.json. Nothing new is told here: a stop is a CBDB record, a sentence is a story line the
app already shows (each checked against its original words when people.json is built), and a "situation" is either one
of those sourced lines, chosen by its original words (MOMENTS), or a plain reading of the records (the first stop away
from the native place; the stop farthest from it).

Rules kept here (CLAUDE.md 数据铁律; the owner's decisions of 2026-12-05 in docs/DECISIONS.md):
  - the visitor is never asked their age; ages shown are the person's, worked out from CBDB's birth year, and only
    where both years are known ("约", as the sources count years differently);
  - a year CBDB gives before the person's birth (岳飞 at 鄂州 in year 5) is not shown: the stop stays, its year is empty;
  - "the cities I have been to" stays in the visitor's browser (localStorage "jsatlas-been"); nothing is sent;
  - a line with no original words (the app's 野史, "may be untrue") never becomes a situation.
"""
import html
import json
import math
import os
import re

import city_pages as CP

E = html.escape
T = CP.T
N_PEOPLE = 100
BEEN_KEY = "jsatlas-been"
HUB = "people"            # /zh/people/, /en/people/

# the universal situations (owner, 2026-12-05: 离家、落第、被贬、送别、思乡; "谁年轻的时候没有经历过挫折")
# key: (中文, English, today's words 中文, today's words English)
SITUATIONS = {
    "leave": ("离开家乡", "Leaving home", "第一次出远门，去外面闯", "the first time out into the world"),
    "far": ("走得最远的时候", "Farthest from home", "被派到、或者自己走到离家最远的地方", "posted to, or wandering into, the place farthest from home"),
    "boss": ("和上面意见不合", "At odds with those above", "不同意上面的做法，宁可自己请调", "disagreeing with the people in charge, and asking to be moved"),
    "exile": ("被贬到远方", "Sent far away", "被调到很远、自己不想去的地方", "being sent somewhere far that you never chose"),
    "friends": ("低谷里的朋友", "Friends in hard times", "最难的时候，身边还有人", "the people who stay when things go wrong"),
    "farewell": ("送别", "Farewells", "和朋友在路口分开", "parting with friends at a crossroads"),
    "luck": ("时来运转", "A turn of luck", "以为走到头了，事情忽然有了转机", "when it seemed over, and then it was not"),
}
# sourced story lines that tell a situation: (situation, CBDB person id, city id, words that must be in the line's
# original text; a line naming an official "在任" is left out, as the site's guard against current officials reads it).
# A line is found by its original words, so a change in the story either keeps the moment or stops the build.
MOMENTS = [
    ("leave", "32540", "511100", "仗劍去國"),
    ("boss", "3767", "410200", "軾遂請外"),
    ("exile", "32540", "520300", "白坐長流夜郞"),
    ("exile", "3767", "460400", "以瓊州別駕安置昌化"),
    ("friends", "3767", "421100", "蘇軾謫黃時"),
    ("farewell", "32540", "321100", "與萬相別"),
    ("farewell", "32540", "340200", "南陵別兒童入京"),
    ("farewell", "3767", "441300", "竟日不忍別"),
    ("luck", "32540", "520300", "遇赦得釋"),
]
LEAVE_MAX_AGE = 35       # "leaving home" only when the first record away is a young one
FAR_KM = 600              # a farthest stop nearer home than this is not much of a journey; not shown
ERA_JUMPS = [(-221, "秦汉", "Qin & Han"), (220, "三国两晋", "Three Kingdoms"), (618, "唐", "Tang"), (960, "宋", "Song"),
             (1279, "元明", "Yuan & Ming"), (1644, "清", "Qing"), (1912, "民国", "Republic")]
START_YEAR = 755


# ------------------------------------------------------------------ reading the data

def tidy_en(s):
    s = re.sub(r"\(\d+\)", "", s or "").strip()
    return re.sub(r"\s*\(\s*", " (", re.sub(r"\s+", " ", s)).replace(" )", ")").strip()


def short_zh(s):
    """武曌（武则天） stays as it is on the page; for the brush seal the first character of the name."""
    return s.split("（")[0]


def fmt_year(y, lang):
    if y is None:
        return ""
    return str(y) if y > 0 else T(lang, f"前{-y}", f"{-y} BC")


def age_at(birth, year):
    """The person's age in a year, counting the missing year 0; None when either is unknown."""
    if birth is None or year is None:
        return None
    a = year - birth - (1 if birth < 0 < year else 0)
    return a if 0 <= a <= 110 else None


def stops_of(p, by):
    """The app's lifeStops: consecutive records in the same city make one stop; cities not on today's map are left out.
    A record's year that falls before the birth is dropped (shown as unknown), never moved or guessed."""
    out = []
    for e in p[7]:
        if e[0] not in by:
            continue
        u = bool(len(e) > 6 and e[6] and e[6].get("u"))
        y0, y1 = e[2], e[3]
        if p[2] is not None and e[1] != "葬":
            if y0 is not None and y0 < p[2]:
                y0 = None
            if y1 is not None and y1 < p[2]:
                y1 = None
        rec = {"city": e[0], "kind": e[1], "y0": y0, "y1": y1, "then": e[4], "office": e[5],
               "lines": (e[6] or {}).get("l", []) if len(e) > 6 and e[6] else []}
        if out and out[-1]["city"] == e[0] and out[-1]["u"] == u:
            out[-1]["recs"].append(rec)
        else:
            out.append({"city": e[0], "u": u, "recs": [rec]})
    for s in out:
        ys = [y for r in s["recs"] for y in (r["y0"], r["y1"]) if y is not None]
        s["y0"], s["y1"] = (min(ys), max(ys)) if ys else (None, None)
    return out


def choose(D):
    """The best-known people (most Wikipedia language editions) whose life has a route on today's map: three or more
    cities, or two or more dated stops. Emperors known only by birthplace and tomb have no route to follow."""
    by = {c["id"]: c for c in D["cities"]}
    pp = D["people"]["people"]
    ranked = sorted(pp.items(), key=lambda kv: (-(kv[1][5] or 0), int(kv[0])))
    out = []
    for pid, p in ranked:
        st = stops_of(p, by)
        cities = {s["city"] for s in st}
        dated = sum(1 for s in st if s["y0"] is not None and not s["u"])
        if len(cities) >= 3 or dated >= 2:
            out.append(pid)
        if len(out) == N_PEOPLE:
            break
    return out


def home_of(st):
    for s in st:
        if any(r["kind"] == "籍" for r in s["recs"]):
            return s["city"]
    return None


def km(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])      # the frame is Albers equal-area in km


def derived_moments(pid, p, st, by):
    """leave: the first dated stop in another city than the native place; far: the dated stop farthest from it."""
    out = []
    home = home_of(st)
    if not home:
        return out
    dated = [s for s in st if s["y0"] is not None and not s["u"] and s["city"] != home and not all(r["kind"] == "葬" for r in s["recs"])]
    if not dated:
        return out
    first = min(dated, key=lambda s: s["y0"])
    a = age_at(p[2], first["y0"])
    if a is not None and a <= LEAVE_MAX_AGE:      # a first record at 52 says the records are thin, not that he left home then
        out.append({"sit": "leave", "pid": pid, "city": first["city"], "year": first["y0"], "from": home, "derived": True})
    far = max(dated, key=lambda s: km(by[s["city"]], by[home]))
    d = km(by[far["city"]], by[home])
    if d >= FAR_KM:
        out.append({"sit": "far", "pid": pid, "city": far["city"], "year": far["y0"], "from": home, "km": int(round(d, -1)), "derived": True})
    return out


def sourced_moments(D, by):
    pp = D["people"]["people"]
    out = []
    for sit, pid, cid, words in MOMENTS:
        p = pp[pid]
        hit = None
        for s in stops_of(p, by):
            if s["city"] != cid:
                continue
            for r in s["recs"]:
                for ln in r["lines"]:
                    if ln[3] and any(words in q for q in ln[3]):
                        hit = (s, r, ln)
                        break
                if hit:
                    break
            if hit:
                break
        if not hit:
            raise ValueError(f"situation {sit}: no sourced line of {p[0]} at {cid} holds 「{words}」")
        s, r, ln = hit
        out.append({"sit": sit, "pid": pid, "city": cid, "year": r["y0"] if r["y0"] is not None else s["y0"],
                    "zh": ln[1], "en": ln[2], "q": "……".join(ln[3]), "ref": ln[4], "derived": False})
    return out


def model(D):
    by = {c["id"]: c for c in D["cities"]}
    pp = D["people"]["people"]
    ids = choose(D)
    people = {}
    for pid in ids:
        p = pp[pid]
        st = stops_of(p, by)
        people[pid] = {"id": pid, "zh": p[0], "en": tidy_en(p[1]) or p[0], "b": p[2], "d": p[3], "dyn": p[4], "rank": p[5],
                       "qid": p[6], "stops": st, "home": home_of(st), "book": any(r["lines"] for s in st for r in s["recs"])}
    moments = sourced_moments(D, by)
    for pid in ids:
        moments += derived_moments(pid, pp[pid], people[pid]["stops"], by)
    for m in moments:
        b = pp[m["pid"]][2]
        m["age"] = age_at(b, m["year"])
    return {"ids": ids, "people": people, "moments": moments, "by": by}


# ------------------------------------------------------------------ the little map

def _simplify(pts, tol):
    if len(pts) < 4:
        return pts
    keep = [pts[0]]
    for p in pts[1:-1]:
        if math.hypot(p[0] - keep[-1][0], p[1] - keep[-1][1]) >= tol:
            keep.append(p)
    keep.append(pts[-1])
    return keep


def outline_paths(geo, tol=9.0):
    """China's outline (and, for the full view, the South China Sea islands and the nine-dash line, as on the app's map)."""
    def path(polys, close=True, min_pts=4):
        d = []
        for poly in polys:
            for ring in poly[:1]:
                pts = _simplify(ring, tol)
                if len(pts) < min_pts:
                    continue
                d.append("M" + "L".join(f"{x:.0f},{y:.0f}" for x, y in pts) + ("Z" if close else ""))
        return "".join(d)
    return {"nation": path(geo["nation"]), "islands": path(geo["inset_islands"], min_pts=3), "jd": path(geo["jd"], min_pts=2)}


def full_map_svg(O, cls="cnmap", inner=""):
    f = (160, 470, 4900, 4300)        # the land; the islands and the line sit in their own corner box like the app's inset
    return (f'<svg class="{cls}" viewBox="{f[0]} {f[1]} {f[2]} {f[3]}" role="img" aria-hidden="true" preserveAspectRatio="xMidYMid meet">'
            f'<path class="land" d="{O["nation"]}"/><path class="land" d="{O["islands"]}"/><path class="jd" d="{O["jd"]}"/>{inner}</svg>')


def route_svg(person, by, O, lang):
    """The person's dated stops joined in order, the undated ones as dots, framed on the route."""
    st = person["stops"]
    pts = [by[s["city"]] for s in st]
    if not pts:
        return ""
    xs, ys = [c["x"] for c in pts], [c["y"] for c in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.25, 700) * 1.3
    w, h = span, span / 1.25
    x0, y0 = cx - w / 2, cy - h / 2
    u = w / 340          # one screen pixel at the usual width
    main = [s for s in st if not s["u"]]
    line = []
    for i, s in enumerate(main):
        c = by[s["city"]]
        if i == 0:
            line.append(f"M{c['x']:.0f},{c['y']:.0f}")
        else:
            a = by[main[i - 1]["city"]]
            mx, my = (a["x"] + c["x"]) / 2 - (c["y"] - a["y"]) * .12, (a["y"] + c["y"]) / 2 + (c["x"] - a["x"]) * .12
            line.append(f"Q{mx:.0f},{my:.0f} {c['x']:.0f},{c['y']:.0f}")
    seen, dots, placed, labels = set(), [], [], []
    for i, s in enumerate(main):
        c = by[s["city"]]
        if s["city"] in seen:
            continue
        seen.add(s["city"])
        dots.append(f'<circle class="stop{" home" if s["city"] == person["home"] else ""}" cx="{c["x"]:.0f}" cy="{c["y"]:.0f}" r="{5 * u:.1f}" data-c="{s["city"]}"/>')
    # labels: the native place, the first and last stop, then the rest in order, each only where it does not touch another
    order = ([person["home"]] if person["home"] in seen else []) + [main[0]["city"], main[-1]["city"]] + [s["city"] for s in main] if main else []
    for cid in order:
        c = by[cid]
        if cid in placed or any(abs(c["x"] - by[o]["x"]) < 46 * u and abs(c["y"] - by[o]["y"]) < 16 * u for o in placed):
            continue
        placed.append(cid)
        labels.append(f'<text x="{c["x"] + 7 * u:.0f}" y="{c["y"] + 4 * u:.0f}" style="font-size:{11 * u:.0f}px">{E(CP.cname(c, lang))}</text>')
    for s in st:
        if s["u"] and s["city"] not in seen:
            c = by[s["city"]]
            seen.add(s["city"])
            dots.append(f'<circle class="stop u" cx="{c["x"]:.0f}" cy="{c["y"]:.0f}" r="{3.5 * u:.1f}" data-c="{s["city"]}"/>')
    return (f'<svg class="route" viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" role="img" aria-label="{E(T(lang, "一生走过的城", "Cities of a life"))}">'
            f'<path class="land" d="{O["nation"]}"/><path class="land" d="{O["islands"]}"/>'
            f'<path class="line halo" d="{"".join(line)}" style="stroke-width:{6 * u:.1f}"/><path class="line" d="{"".join(line)}" style="stroke-width:{2.4 * u:.1f}"/>'
            f'<g class="dots">{"".join(dots)}</g><g class="labels">{"".join(labels)}</g></svg>')


# ------------------------------------------------------------------ pieces of a page

def pname(p, lang):
    return p["en"] if lang == "en" else p["zh"]


def life(p, lang):
    if p["b"] is None and p["d"] is None:
        return ""
    return f'{fmt_year(p["b"], lang) or "?"}–{fmt_year(p["d"], lang) or "?"}'


def person_url(lang, pid):
    return f"/{lang}/person/{pid}/"


def age_words(a, lang):
    return "" if a is None else T(lang, f"约 {a} 岁", f"about {a}")


def years_words(s, lang):
    if s["y0"] is None:
        return T(lang, "年份不详", "year unknown")
    return fmt_year(s["y0"], lang) if s["y0"] == s["y1"] or s["y1"] is None else f'{fmt_year(s["y0"], lang)}–{fmt_year(s["y1"], lang)}'


def what_words(s, lang):
    out = []
    for r in s["recs"]:
        w = r["office"] if (r["office"] and lang == "zh") else T(lang, *CP_KIND[r["kind"]])
        if w not in out:
            out.append(w)
    return T(lang, "；", "; ").join(out[:3])


CP_KIND = {"籍": ("籍贯或出生地", "native place"), "居": ("住过", "lived here"), "官": ("在此做官", "held office here"), "葬": ("葬于此", "buried here")}


def stops_html(person, by, lang):
    items, n, prev_u = [], 0, False
    for s in person["stops"]:
        c = by[s["city"]]
        if s["u"] and not prev_u:
            items.append(f'<li class="und"><h3>{T(lang, "年份不详的足迹", "Undated places")}</h3></li>')
        prev_u = s["u"]
        if not s["u"]:
            n += 1
        then = [r["then"] for r in s["recs"] if r["then"]]
        then_w = then[0] if then and lang == "zh" and then[0] != c["n"].rstrip("市") else ""
        age = age_words(age_at(person["b"], s["y0"]), lang) if any(r["kind"] in ("居", "官") for r in s["recs"]) else ""
        items.append(f'<li data-c="{s["city"]}"><i class="n{" u" if s["u"] else ""}">{n if not s["u"] else "·"}</i><div>'
                     f'<b><a href="../../city/{s["city"]}/">{E(CP.cname(c, lang))}</a>{f"<small>（当时叫{E(then_w)}）</small>" if then_w else ""}</b>'
                     f'<span>{E(years_words(s, lang))}{" · " + E(age) if age else ""} · {E(what_words(s, lang))}</span>'
                     + "</div></li>")
    return f'<ol class="stops">{"".join(items)}</ol>'


def sit_chip(sit, lang, up):
    return f'<a class="pill ghost" href="{up}{lang}/{HUB}/#sit-{sit}">{E(T(lang, SITUATIONS[sit][0], SITUATIONS[sit][1]))}</a>'


def moment_html(m, M, lang, up, with_name=True):
    p = M["people"][m["pid"]]
    c = M["by"][m["city"]]
    when = " · ".join(x for x in [fmt_year(m["year"], lang), age_words(m["age"], lang)] if x)
    who = (f'<a href="{up}{lang}/person/{m["pid"]}/">{E(pname(p, lang))}</a>' if with_name else "")
    head = f'<p class="mh">{who}<span>{E(CP.cname(c, lang))}{" · " + E(when) if when else ""}</span></p>'
    if m["derived"]:
        h = M["by"][m["from"]]
        if m["sit"] == "leave":
            body = T(lang, f"史料记下{p['zh']}离开家乡{CP.cname(h, lang)}之后的第一站：{CP.cname(c, lang)}。",
                     f"The first place the records find {p['en']} after leaving home ({CP.cname(h, lang)}): {CP.cname(c, lang)}.")
        else:
            body = T(lang, f"离家乡{CP.cname(h, lang)}最远的一站：{CP.cname(c, lang)}，直线约 {m['km']:,} 公里。",
                     f"The stop farthest from home ({CP.cname(h, lang)}): {CP.cname(c, lang)}, about {m['km']:,} km as the crow flies.")
        return f'<li class="moment">{head}<p>{E(body)}</p><p class="src">{T(lang, "据 CBDB 记载的籍贯和年份推算", "Worked out from the native place and years in CBDB")}</p></li>'
    return (f'<li class="moment">{head}<p>{E(m["en"] if lang == "en" else m["zh"])}</p><details><summary>{T(lang, "原文", "Source")}</summary>'
            f'<blockquote lang="zh-Hant">{E(m["q"])}</blockquote><p class="src">{E(m["ref"] or "")}{T(lang, "（据 CBDB 所引）", " (as quoted by CBDB)")}</p></details></li>')


def been_box(person, lang, by):
    cities = []
    for s in person["stops"]:
        if s["city"] not in cities:
            cities.append(s["city"])
    chips = "".join(f'<button type="button" class="chip" data-been="{c}" aria-pressed="false">{E(CP.cname(by[c], lang))}</button>' for c in cities)
    return (f'<section class="card been" data-been-box data-name="{E(pname(person, lang))}">'
            f'<h2>{T(lang, "这些城，你去过哪几座？", "Which of these have you been to?")}</h2>'
            f'<div class="chips">{chips}</div><p class="been-sum" data-been-sum hidden></p>'
            f'<p class="note">{T(lang, "点一下记下。只存在你这台设备的浏览器里，不上传。", "Tap to mark. Kept only in this browser on this device; nothing is sent.")}</p></section>\n')


def contemporaries(person, M, n=5):
    if person["b"] is None or person["d"] is None:
        return []
    out = []
    for pid in M["ids"]:
        q = M["people"][pid]
        if pid == person["id"] or q["b"] is None or q["d"] is None:
            continue
        overlap = min(person["d"], q["d"]) - max(person["b"], q["b"])
        if overlap >= 10:
            out.append(pid)
    return out[:n]


def person_page(pid, lang, M, O):
    p = M["people"][pid]
    by = M["by"]
    up = "../../../"
    nm = pname(p, lang)
    other = p["zh"] if lang == "en" else (p["en"] if p["en"] != p["zh"] else "")
    main = [s for s in p["stops"] if not s["u"]]
    ncity = len({s["city"] for s in p["stops"]})
    home = by[p["home"]] if p["home"] else None
    dyn = p["dyn"] if p["dyn"] and p["dyn"] != "未详" else ""
    meta = " · ".join(x for x in [E(dyn) if lang == "zh" else (f'<span lang="zh-Hans">{E(dyn)}</span>' if dyn else ""), E(life(p, lang))] if x)
    cities_line = T(lang, f"一生走过今天的 {ncity} 座城", f"{ncity} of today's cities in one life")
    title = T(lang, f"{p['zh']}一生走过的城：{ncity} 座城的路线与故事 · 江山图鉴",
              f"{nm} ({p['zh']}): the cities of a life, {ncity} stops on today's map · Jiangshan Atlas")
    first_w = ""
    if home:
        first_w = T(lang, f"籍贯{CP.cname(home, lang)}。", f"Native place: {CP.cname(home, lang)}. ")
    desc = T(lang, f"{p['zh']}（{dyn + '，' if dyn else ''}{life(p, lang)}）一生走过的城：{first_w}按年份排成一条路线，标在今天的地图上；每一站有年份和出处。",
             f"Where {nm} ({p['zh']}, {life(p, lang)}) lived, served and travelled: {first_w}{ncity} stops on today's map of China, in order, each with its year and source.")
    alts = {l: person_url(l, pid) for l in CP.LANGS}
    moms = [m for m in M["moments"] if m["pid"] == pid]
    sits = []
    for m in moms:
        if m["sit"] not in sits:
            sits.append(m["sit"])
    open_href = f'{up}?person={pid}' + ("&amp;lang=en" if lang == "en" else "")
    crumbs = (f'<nav class="crumbs" aria-label="{T(lang, "位置", "Breadcrumb")}"><a href="{up}{lang}/{HUB}/">{T(lang, "古人与我", "People of the past and you")}</a>'
              f' <i>›</i> <span>{E(nm)}</span></nav>')
    other_html = f'<p class="other" lang="{"zh-Hans" if lang == "en" else "en"}">{E(other)}</p>' if other else ""
    hero = (f'<section class="hero card"><span class="seal big" aria-hidden="true"><span>{E(short_zh(p["zh"])[:2])}</span></span>'
            f'<div><h1>{E(nm)}</h1>{other_html}'
            f'<p class="meta">{meta}</p></div>'
            f'<a class="pill primary open" href="{open_href}">{T(lang, "在地图上看这条路", "See the route on the map")} →</a></section>\n')
    route = (f'<section class="card"><h2>{cities_line}<small>{T(lang, f"{len(main)} 站有先后", f"{len(main)} stops in order")}</small></h2>'
             f'{route_svg(p, by, O, lang)}{stops_html(p, by, lang)}'
             f'<p class="credit">{T(lang, "据 CBDB 2025-10-10 版记载，按今天的城市归位；只记到省、坐标可疑的地点不上图；年份早于出生的记录不写年份。年龄按出生年推算，古今算法不同，所以写「约」。", "As recorded by CBDB (2025-10-10), filed under today\'s cities; places known only to the province, or with doubtful points, are left out; a year before the birth is not shown. Ages are worked out from the birth year, so they are approximate.")}</p></section>\n')
    sit_html = ""
    if moms:
        sit_html = (f'<section class="card"><h2>{T(lang, f"{p['zh']}也经历过", f"{nm} went through this too")}</h2>'
                    f'<ul class="moments">{"".join(moment_html(m, M, lang, up, with_name=False).replace("<li class=\"moment\">", f"<li class=\"moment\"><em class=\"sit\">{E(T(lang, SITUATIONS[m['sit']][0], SITUATIONS[m['sit']][1]))}</em>", 1) for m in moms)}</ul>'
                    f'<p class="chips links">{"".join(sit_chip(s, lang, up) for s in sits)}</p></section>\n')
    cont = contemporaries(p, M)
    cont_html = ""
    if cont:
        cont_html = (f'<section class="card"><h2>{T(lang, "同一时代的人", "Living at the same time")}</h2><ul class="chips links">'
                     + "".join(f'<li><a href="../../person/{q}/">{E(pname(M["people"][q], lang))}</a></li>' for q in cont)
                     + f'</ul><p><a class="pill" href="{up}{lang}/{HUB}/?y={(p["b"] + p["d"]) // 2}#year">{T(lang, "拖时间轴看那些年", "Open those years on the timeline")} →</a></p></section>\n')
    body = (f'<main>\n{crumbs}\n{hero}{route}{been_box(p, lang, by)}{sit_html}{cont_html}'
            f'<p class="credit">{CP.cbdb_credit(lang, up)}</p>\n</main>\n')
    page = (CP.head(lang, title, desc, person_url(lang, pid), alts, False, 3)
            + "<body>\n" + CP.topbar(lang, 3, f'{up}{"zh" if lang == "en" else "en"}/person/{pid}/') + body + been_script(lang) + CP.footer(lang, 3) + "</body>\n</html>\n")
    return page


def been_script(lang):
    """The visitor's own cities: read and written in this browser only (decision 2026-12-05)."""
    return ("<script>\n(function () {\n"
            f'  var K = "{BEEN_KEY}", EN = {"true" if lang == "en" else "false"};\n'
            "  function get() { try { var a = JSON.parse(localStorage.getItem(K) || \"[]\"); return Array.isArray(a) ? a.filter(function (x) { return /^\\d{6}$/.test(x); }) : []; } catch (e) { return []; } }\n"
            "  function set(a) { try { localStorage.setItem(K, JSON.stringify(a)); } catch (e) { } }\n"
            "  var box = document.querySelector(\"[data-been-box]\"); if (!box) return;\n"
            "  var chips = box.querySelectorAll(\"[data-been]\"), sum = box.querySelector(\"[data-been-sum]\");\n"
            "  function draw() { var b = get(), hit = [];\n"
            "    chips.forEach(function (c) { var on = b.indexOf(c.dataset.been) >= 0; c.setAttribute(\"aria-pressed\", on ? \"true\" : \"false\"); if (on) hit.push(c.textContent); });\n"
            "    document.querySelectorAll(\"svg.route circle[data-c]\").forEach(function (d) { d.classList.toggle(\"mine\", b.indexOf(d.dataset.c) >= 0); });\n"
            "    if (!hit.length) { sum.hidden = true; return; } sum.hidden = false;\n"
            "    sum.textContent = EN ? \"You and \" + box.dataset.name + \" have both been to \" + hit.length + (hit.length > 1 ? \" places: \" : \" place: \") + hit.join(\", \") + \".\" : \"你和\" + box.dataset.name + \"都到过 \" + hit.length + \" 座城：\" + hit.join(\"、\") + \"。\"; }\n"
            "  chips.forEach(function (c) { c.addEventListener(\"click\", function () { var b = get(), i = b.indexOf(c.dataset.been); if (i >= 0) b.splice(i, 1); else b.push(c.dataset.been); set(b); draw(); }); });\n"
            "  draw();\n})();\n</script>\n")


# ------------------------------------------------------------------ the hub: 古人与我

def hub_data(M, lang):
    """What the hub's script needs, kept small: people (id, name, years, dynasty, native city, stops) and every city."""
    people = []
    for pid in M["ids"]:
        p = M["people"][pid]
        people.append([pid, pname(p, lang), p["b"], p["d"], p["dyn"] if p["dyn"] != "未详" else "", p["home"],
                       [[s["city"], s["y0"], s["y1"]] for s in p["stops"] if not s["u"]], [s["city"] for s in p["stops"] if s["u"]]])
    cities = {c["id"]: [CP.cname(c, lang, True), round(c["x"]), round(c["y"]), c["n"], c.get("en") or ""] for c in M["by"].values()}
    return {"people": people, "cities": cities}


FAMOUS = 12


def hub_page(lang, M, O):
    up = "../../"
    title = T(lang, "古人与我：拖动年份看那一年谁在哪里，看谁和你走过同样的城 · 江山图鉴",
              "People of the past and you: who was where in any year, and who walked the cities you know · Jiangshan Atlas")
    desc = T(lang, f"{len(M['ids'])} 位古人一生走过的城，标在今天的地图上：拖动时间轴看那一年谁在哪里；点出你去过的城，看哪位古人和你走过最多同样的地方；按离家、被贬、送别这些人人都会遇到的处境读他们的故事。",
             f"The routes of {len(M['ids'])} people of China's past on today's map: drag the timeline to see who was where; mark the cities you have been to and find who walked the most of them; read their lives by situations everyone meets: leaving home, being sent away, farewells.")
    alts = {l: f"/{l}/{HUB}/" for l in CP.LANGS}
    famous = "".join(f'<a class="who" href="{up}{lang}/person/{pid}/"><span class="seal" aria-hidden="true"><span>{E(short_zh(M["people"][pid]["zh"])[:2])}</span></span>'
                     f'<b>{E(short_zh(M["people"][pid]["zh"]) if lang == "zh" else M["people"][pid]["en"].split(" (")[0])}</b><small>{E(M["people"][pid]["dyn"] if lang == "zh" else life(M["people"][pid], lang))}</small></a>'
                     for pid in M["ids"][:FAMOUS])
    eras = "".join(f'<button type="button" class="pill ghost" data-era="{y}">{E(T(lang, zh, en))}</button>' for y, zh, en in ERA_JUMPS)
    ys = [M["people"][pid]["b"] for pid in M["ids"] if M["people"][pid]["b"] is not None]
    ye = [M["people"][pid]["d"] for pid in M["ids"] if M["people"][pid]["d"] is not None]
    lo, hi = min(ys), max(ye)
    sit_tabs = "".join(f'<button type="button" class="pill ghost" data-sit="{k}">{E(T(lang, v[0], v[1]))}</button>' for k, v in SITUATIONS.items())
    sit_lists = ""
    for k, v in SITUATIONS.items():
        ms = [m for m in M["moments"] if m["sit"] == k]
        ms.sort(key=lambda m: (m["derived"], M["ids"].index(m["pid"])))
        sit_lists += (f'<div class="sitlist" data-sitlist="{k}"><p class="today">{E(T(lang, "放到今天：" + v[2], "Today: " + v[3]))}</p>'
                      f'<ul class="moments">{"".join(moment_html(m, M, lang, up) for m in ms[:24])}</ul></div>')
    by_dyn = {}
    for pid in M["ids"]:
        by_dyn.setdefault(M["people"][pid]["dyn"] or "未详", []).append(pid)
    order = sorted(by_dyn, key=lambda d: (d == "未详", 0) if d == "未详" else (False, min((M["people"][q]["b"] if M["people"][q]["b"] is not None else (M["people"][q]["d"] or 9999)) for q in by_dyn[d])))
    directory = "".join(f'<h3{"" if lang == "zh" else " lang=zh-Hans"}>{E(d if d != "未详" else T(lang, "朝代未详", "Dynasty not recorded"))}</h3><ul class="chips links">'
                        + "".join(f'<li><a href="{up}{lang}/person/{q}/">{E(pname(M["people"][q], lang))}</a></li>' for q in by_dyn[d]) + "</ul>"
                        for d in order)
    data = json.dumps(hub_data(M, lang), ensure_ascii=False, separators=(",", ":"))
    body = (f'<main>\n<section class="hero card hub-hero"><div><h1>{T(lang, "古人与我", "People of the past and you")}</h1>'
            f'<p class="meta">{T(lang, f"{len(M["ids"])} 位古人一生走过的城，都标在今天的地图上。从你熟悉的人开始，或者拖一拖年份。", f"The routes of {len(M["ids"])} people of China\'s past, on today\'s map. Start with someone you know, or drag through the years.")}</p></div></section>\n'
            f'<section class="card"><h2>{T(lang, "从熟悉的人开始", "Start with a name you know")}</h2><div class="famous">{famous}</div></section>\n'
            f'<nav class="tabs" role="tablist"><a href="#year" role="tab" data-tab="year">{T(lang, "那一年", "That year")}</a>'
            f'<a href="#been" role="tab" data-tab="been">{T(lang, "我去过的城", "My cities")}</a><a href="#sit" role="tab" data-tab="sit">{T(lang, "人生处境", "Situations")}</a></nav>\n'
            f'<section class="card panel" id="year" data-panel="year"><h2>{T(lang, "那一年，谁在哪里", "That year: who was where")}</h2>'
            f'<div class="yr"><b data-yr>{START_YEAR}</b><span data-yr-sub></span></div>'
            f'<input type="range" min="{lo}" max="{hi}" value="{START_YEAR}" step="1" data-slider aria-label="{T(lang, "年份", "Year")}">'
            f'<div class="eras">{eras}</div>{full_map_svg(O, "cnmap", "<g data-dots></g>")}<ol class="alive" data-alive></ol>'
            f'<p class="note">{T(lang, "只列这 100 位里那一年在世的人，按名气排先后。城名是史料记下的那一年所在的地方；那一年没记下的，写上一次被记下的地方。", "Only the people of these hundred alive that year, best known first. Where a record covers the year, the city is where they were; otherwise, the last place the records found them.")}</p></section>\n'
            f'<section class="card panel" id="been" data-panel="been"><h2>{T(lang, "你去过的城，古人也去过", "Your cities, their cities")}</h2>'
            f'<div class="pick"><input type="search" data-q placeholder="{T(lang, "输入城市名，比如 杭州", "Type a city, e.g. Hangzhou")}" aria-label="{T(lang, "城市", "City")}" autocomplete="off"><ul class="sugg" data-sugg></ul></div>'
            f'<div class="chips" data-mine></div><p class="note">{T(lang, "只存在你这台设备的浏览器里，不上传。", "Kept only in this browser on this device; nothing is sent.")}</p>'
            f'{full_map_svg(O, "cnmap", "<g data-route></g><g data-mydots></g>")}<ol class="match" data-match></ol>'
            f'<p class="share" data-share-row hidden><button type="button" class="pill primary" data-share>{T(lang, "把这句话发给朋友", "Share this line")}</button><span data-shared></span></p></section>\n'
            f'<section class="card panel" id="sit" data-panel="sit"><h2>{T(lang, "人生处境：谁年轻的时候没遇到过", "Situations everyone meets")}</h2>'
            f'<div class="sits">{sit_tabs}</div>{sit_lists}'
            f'<p class="note">{T(lang, "有「原文」的句子都能点开看出处；「据 CBDB 推算」的是从籍贯和年份读出来的。", "Lines with Source open to the original words; the others are read from the native place and years CBDB records.")}</p></section>\n'
            f'<section class="card"><h2>{T(lang, f"全部 {len(M["ids"])} 位", f"All {len(M["ids"])}")}<small>{T(lang, "按朝代", "by dynasty")}</small></h2>{directory}</section>\n'
            f'<p class="credit">{CP.cbdb_credit(lang, up)}</p>\n</main>\n'
            f'<script type="application/json" id="hub-data">{data.replace("</", "<\\/")}</script>\n')
    page = (CP.head(lang, title, desc, f"/{lang}/{HUB}/", alts, False, 2)
            + "<body>\n" + CP.topbar(lang, 2, f'{up}{"zh" if lang == "en" else "en"}/{HUB}/') + body + hub_script(lang) + CP.footer(lang, 2) + "</body>\n</html>\n")
    return page


def hub_script(lang):
    js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "people.js"), encoding="utf-8").read()
    return f'<script>\nvar EN = {"true" if lang == "en" else "false"}, BEEN_KEY = "{BEEN_KEY}";\n{js}</script>\n'


# ------------------------------------------------------------------ writing

def build(out, D):
    """Write the person pages and the hub; returns [(path, alts, indexable)] for the sitemap."""
    M = model(D)
    O = outline_paths(json.load(open(os.path.join(CP.SRC, "geo.json"), encoding="utf-8")))
    pages = []

    def write(path, text):
        f = os.path.join(out, path.strip("/"), "index.html")
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)

    for pid in M["ids"]:
        alts = {l: person_url(l, pid) for l in CP.LANGS}
        for lang in CP.LANGS:
            write(person_url(lang, pid), person_page(pid, lang, M, O))
            pages.append((person_url(lang, pid), alts, True))
    for lang in CP.LANGS:
        write(f"/{lang}/{HUB}/", hub_page(lang, M, O))
        pages.append((f"/{lang}/{HUB}/", {l: f"/{l}/{HUB}/" for l in CP.LANGS}, True))
    return pages, M


def brush_chars(M):
    s = set("古人与我")
    for p in M["people"].values():
        s.update(p["zh"] + p["en"])
    return s
