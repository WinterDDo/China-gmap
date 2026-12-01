"""Historical people for the city archive and their life lines, from CBDB (pipeline source `cbdb`, release 2025-10-10).

Input   data/interim/cbdb.json (python -m pipeline fetch cbdb && python -m pipeline process cbdb), and this folder's
        data/geo.json (prefecture shapes in the prototype's Albers frame), data/cities.json, data/cityview.json (counties).
Output  data/people.json
        source   release, licence and credit line (CBDB 2025-10-10, CC BY-NC-SA 4.0; ranking by Wikidata, CC0)
        kinds    the four ways a person is tied to a city: 籍 born or native, 居 lived, 官 held office, 葬 died or buried
        people   {CBDB id: [name, English name, birth, death, dynasty, Wikipedia language editions, Wikidata id,
                            line]}   line = [[city id, kind, first year, last year, place name then, office], ...]
                                     in the order of a life: native place first, then by year, death and burial last;
                                     only entries that fall in one of today's cities
        cities   {city id: {"n": people tied to the city, "by": {kind: count}, "top": [[CBDB id, kinds], ...]}}
                 the TOP best-known people first (most Wikipedia language editions)

Steps   Each CBDB place has a point (longitude, latitude). It is projected with the prototype's Albers and filed under
        the prefecture of today whose shape holds it; points outside China's prefectures are left out, and so are
        places too large or not real enough to stand for one city (provinces, circuits, ministries, fief titles; see
        COARSE). A posting whose place is the subject of the office rather than its seat (a ministry's provincial
        bureau, a provincial examiner; see NOT_WHERE) is not filed under that place. Records found wrong in spot
        checks are listed in KNOWN_WRONG with the reason and left out, not corrected. A point CBDB's
        own check marks suspect (far from the other places under the same parent; see pipeline/sources/cbdb.py) is
        used only when one of today's cities or counties with the same name (read in pinyin, so 鄭州 = 郑州) lies
        within 30 km, compared in simplified characters without the rank (鄭州 = 郑州; 登州 is not 邓州, the very mix-up
        behind the wrong Song 登州 point); otherwise it is left out. A stay that only repeats a posting (same city,
        same years) is dropped. Names are shown in simplified characters (OpenCC t2s).

Usage   python3 build_people.py ../../data/interim/cbdb.json data
Data    China Biographical Database (CBDB), release 2025-10-10, CC BY-NC-SA 4.0. The derived file is offered under the
        same licence. Not for commercial use.
"""
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

from build_transport import point_in_rings, prefecture_index, projector

TOP = 30
# CBDB places too large or not real places to stand for a city: provinces and circuits (a posting "in 云南" can be a
# ministry bureau named after Yunnan in the capital, or the provincial exam held in Kunming), ministries, protectorates,
# military governors' and garrison regions, fief titles (天水郡公 is a title, not a home), banners, states
COARSE = {"Sheng", "Lu", "lu", "Region", "Bu", "Duhufu", "Jiedu", "Jiangjun", "Zhen", "Difang", "Qi", "Independent State",
          "Tribal Federation", "Daoxuanweisi", "Fengjun", "fengjun", "fengguo", "Haianhaishui", "", None}
CONFIRM_KM = 30
# 籍: native place, birthplace, second native place, household registration. Left out: 5 祖籍 and 7 本貫, the
# clan's seat (郡望) rather than the person's own home: every Tang 李 would otherwise be "from" 隴西 (today's Dingxi).
KIND = {1: "籍", 8: "籍", 14: "籍", 16: "籍", 2: "居", 3: "居", 4: "居", 6: "居", 12: "居", 15: "居",
        17: "居", 18: "居", 19: "居", 9: "葬", 10: "葬"}
ORDER = {"籍": 0, "居": 1, "官": 1, "葬": 2}
# postings whose recorded place names what the office deals with, not where it sat: the ministries' provincial bureaus
# (刑部雲南司主事 sat in the capital; CBDB files it under 雲南 county, in today's Dali) and the provincial examiners
# (鄉試考官 for Yunnan examined in Kunming, also filed under 雲南 county)
NOT_WHERE = re.compile(r"^[吏戶户禮礼兵刑工]部.{1,4}司|鄉試|乡试")
# CBDB records found wrong in spot checks, left out (not corrected): (CBDB person id, kind, place as CBDB writes it)
KNOWN_WRONG = {
    (30257, "籍", "洛陽"): "曹操：CBDB 记籍贯洛阳；通行说法是沛国谯县（今亳州），2026-12-01 抽查发现",
    (30261, "籍", "洛陽"): "曹丕：CBDB 记籍贯洛阳；生于谯县（今亳州），2026-12-01 抽查发现",
}
SUFFIX = re.compile(r"(直隸州|直隸廳|都督府|布政司|府|州|縣|县|軍|军|路|廳|厅|衛|卫|監|监|鎮|镇|城|市|区|區|旗|盟)$")


def to_simplified():
    from opencc import OpenCC  # opencc-python-reimplemented
    cc = OpenCC("t2s")
    return cc.convert


def stem(name, simp):
    """The name in simplified characters without its rank (府, 州, 县, …): 鄭州 → 郑, 登州 → 登, 郑州市 → 郑."""
    s = simp(name)
    return SUFFIX.sub("", s) or s


class Filer:
    """Which of today's cities a CBDB point falls in."""

    def __init__(self, data_dir, simp):
        self.simp = simp
        geo = json.load(open(os.path.join(data_dir, "geo.json"), encoding="utf-8"))
        self.cities = {c["id"]: c for c in json.load(open(os.path.join(data_dir, "cities.json"), encoding="utf-8"))}
        self.index = prefecture_index(geo, set(self.cities))
        self.proj = projector(geo["frame"])
        cv = json.load(open(os.path.join(data_dir, "cityview.json"), encoding="utf-8"))
        self.places = defaultdict(list)            # today's name, without its rank -> map points
        for c in self.cities.values():
            self.places[stem(c["n"], simp)].append((c["x"], c["y"]))
        for rows in cv["counties"].values():
            for r in rows:
                self.places[stem(r[1], simp)].append((r[3], r[4]))

    def city(self, lon, lat):
        x, y = self.proj(lon, lat)
        for cid, (x0, y0, x1, y1), rings in self.index:
            if x0 <= x <= x1 and y0 <= y <= y1 and point_in_rings(x, y, rings):
                return cid
        return None

    def confirmed(self, name, lon, lat):
        x, y = self.proj(lon, lat)
        return any(math.hypot(x - px, y - py) <= CONFIRM_KM for px, py in self.places.get(stem(name, self.simp), ()))


def build(interim_path, data_dir):
    src = json.load(open(interim_path, encoding="utf-8"))
    cb = src["data"]
    simp = to_simplified()
    filer = Filer(data_dir, simp)
    stats = Counter()
    where = {}
    for a, row in cb["addresses"].items():
        name, _fy, _ly, admin, lon, lat, suspect = row
        if admin in COARSE:
            stats["too coarse for a city"] += 1
            continue
        if suspect:
            if not filer.confirmed(name, lon, lat):
                stats["suspect left out"] += 1
                continue
            stats["suspect confirmed by a place of today"] += 1
        where[a] = filer.city(lon, lat)
        stats["outside today's cities" if where[a] is None else "filed"] += 1

    people, ties = {}, defaultdict(dict)
    for p in cb["people"]:
        line = []
        for t, a, fy, ly in p["places"]:
            k, cid = KIND.get(t), where.get(str(a))
            if (p["id"], k, cb["addresses"][str(a)][0]) in KNOWN_WRONG:
                stats["known wrong, left out"] += 1
                continue
            if k and cid:
                line.append([cid, k, fy, ly, simp(cb["addresses"][str(a)][0]), None])
        for office, a, fy, ly in p["posts"]:
            if NOT_WHERE.search(office):
                stats["posting named after its subject, not its seat"] += 1
                continue
            cid = where.get(str(a))
            if cid:
                line.append([cid, "官", fy, ly, simp(cb["addresses"][str(a)][0]), simp(office)])
        if not line:
            continue
        # one entry per (city, kind, years, office); a stay that only repeats a posting (same city, same years) goes;
        # then the order of a life
        posted = {(e[0], e[2], e[3]) for e in line if e[1] == "官"}
        seen, uniq = set(), []
        for e in line:
            key = (e[0], e[1], e[2], e[3], e[5])
            if key not in seen and not (e[1] == "居" and (e[0], e[2], e[3]) in posted):
                seen.add(key)
                uniq.append(e)
        when = lambda e: e[2] if e[2] is not None else e[3]  # noqa: E731
        uniq.sort(key=lambda e: (ORDER[e[1]], when(e) is None, when(e) or 0))
        people[p["id"]] = [simp(p["name"]), p["name_en"], p["birth"], p["death"], simp(p["dynasty"] or "") or None,
                           p["sitelinks"], p["wikidata"], uniq]
        for e in uniq:
            ties[e[0]].setdefault(p["id"], set()).add(e[1])

    cities = {}
    for cid, tied in ties.items():
        ranked = sorted(tied, key=lambda pid: (-people[pid][5], pid))
        by = Counter(k for ks in tied.values() for k in ks)
        cities[cid] = {"n": len(tied), "by": dict(by), "top": [[pid, "".join(sorted(tied[pid], key=ORDER.get))] for pid in ranked[:TOP]]}
    shown = {pid for c in cities.values() for pid, _ in c["top"]}
    out = {
        "source": {"name": "中国历代人物传记资料库（CBDB）", "release": cb["release"]["date"], "licence": cb["release"]["licence"],
                   "credit": f"中国历代人物传记资料库（CBDB），{cb['release']['date']} 版，CC BY-NC-SA 4.0；本站据其整理，非商业使用",
                   "ranking": "按维基百科的语言版本数排序（维基数据，CC0）", "homepage": "https://cbdb.hsites.harvard.edu/"},
        "kinds": {"籍": "籍贯、出生", "居": "住过", "官": "做过官", "葬": "去世、安葬"},
        "people": {pid: people[pid] for pid in sorted(shown, key=lambda q: (-people[q][5], q))},
        "cities": dict(sorted(cities.items())),
    }
    path = os.path.join(data_dir, "people.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(dict(stats), f"people with a city: {len(people)}, shown: {len(shown)}, cities: {len(cities)}, {os.path.getsize(path) / 1e6:.2f} MB")
    return out


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
