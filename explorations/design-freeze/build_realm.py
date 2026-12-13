"""Which of today's cities had a prefecture or county of which dynasty in a given year: the realm layer of the year ruler.

Input   CBDB 2025-10-10 (pipeline source `cbdb`: python -m pipeline fetch cbdb unpacks to data/raw/cbdb/extract/latest.db),
        and this folder's data/geo.json, data/cities.json, data/cityview.json (as build_people.py).
Output  data/realm.json
        source    release and licence (CBDB 2025-10-10, CC BY-NC-SA 4.0)
        regimes   [[中文, English, first year, last year], ...]  the dynasty trees CBDB files its places under
        span      [[first, last], ...] the years the layer is shown: those with a 唐/宋/元/明/清 tree. Outside them
                  (the Sui, 908-959) CBDB has no prefectures of the main dynasty, and lighting only the 遼 would mislead.
        cities    {city id: [[regime index, first year, last year], ...]}  merged runs of years
        abroad    [[regime index, first year, last year], ...]  one per place of that dynasty outside today's cities
                  (merged by place), for the line "另有 n 处在今天的国境以外"

Steps   CBDB files each place under a parent with the years of that tie (ADDR_BELONGS_DATA), up to a dynasty node
        (唐朝, 遼朝, 宋朝, 金朝, 元朝, 明朝, 清朝). A place counts for a year when the year lies in its own years, in a
        tie that reaches the dynasty, and in the dynasty's own years. Only seats of real local government count
        (KEEP: 州, 府, 縣, 軍, 衛, 廳, 土司, 宗, 羈縻州, 旗...); circuits, routes, fiefs and post stations do not.
        A point is filed under the prefecture of today whose shape holds it (build_people.Filer). Places without a
        point borrow one as in the pipeline (lenders); points CBDB's own check marks suspect are left out unless a
        city or county of today with the same name lies within 30 km (as build_people.py).
        Nothing is inferred: a year with no record leaves the city unlit. Other states of the time (西夏, 吐蕃, 大理,
        南詔...) have no tree in CBDB, so their lands show as "no record", which the page says in words.
"""
import json
import os
import sqlite3
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from pipeline.sources.cbdb import RELEASE, LICENCE, lenders, suspects, year  # noqa: E402
from build_people import Filer, to_simplified  # noqa: E402

DB = os.path.join(ROOT, "data", "raw", "cbdb", "extract", "latest.db")
REGIMES = [(14488, "唐", "Tang"), (3797, "辽", "Liao"), (10989, "宋", "Song"), (2814, "金", "Jin"),
           (16776, "元", "Yuan"), (4329, "明", "Ming"), (6756, "清", "Qing")]
TANG = 0
MAIN = {"唐", "宋", "元", "明", "清"}
KEEP = {"Xian", "xian", "Zhou", "Fu", "Wei", "Jun", "Jun Commandery", "Ting", "Zhilizhou", "Zhiliting", "Zhangguansi",
        "Zong", "Zhixiadifang", "Jimizhou", "Qi", "County"}


def cut(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return (lo, hi) if lo <= hi else None


def merge(runs):
    out = []
    for f, l in sorted(runs):
        if out and f <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], l)
        else:
            out.append([f, l])
    return out


def build(db=DB, data_dir=os.path.join(HERE, "data")):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    q = lambda s, *a: con.execute(s, a).fetchall()  # noqa: E731
    addr = {a: [n, year(fy), year(ly), t, x or None, y or None]
            for a, n, fy, ly, t, x, y in q("SELECT c_addr_id, c_name_chn, c_firstyear, c_lastyear, c_admin_type, x_coord, y_coord FROM ADDR_CODES")}
    ties = defaultdict(list)                       # place -> [(parent, first, last)]
    parents = defaultdict(set)
    for a, p, f, l in q("SELECT c_addr_id, c_belongs_to, c_firstyear, c_lastyear FROM ADDR_BELONGS_DATA"):
        ties[a].append((p, year(f), year(l)))
        parents[a].add(p)
    bad = suspects(addr, parents)
    pointless = {a for a, r in addr.items() if r[4] is None or r[5] is None}
    lent = lenders(addr, parents, bad)
    for a, b in lent.items():
        addr[a][4:6] = addr[b][4:6]
    bad.update({a: why for a, why in suspects(addr, parents).items() if a in lent})

    roots = {rid: i for i, (rid, _, _) in enumerate(REGIMES)}
    REG_YEARS = [(addr[rid][1], addr[rid][2]) for rid, _, _ in REGIMES]
    memo = {}

    def reach(a, seen=()):
        """The dynasty trees place a reaches through its ties."""
        if a in roots:
            return {roots[a]}
        if a in memo:
            return memo[a]
        out = set()
        for p, _, _ in ties.get(a, ()):
            if p not in seen and len(seen) < 12:
                out |= reach(p, seen + (a,))
        if not seen:
            memo[a] = out
        return out

    def runs(a):
        """{regime index: [(first, last)]}: the place's own years inside each dynasty it hangs under. The years of
        the ties and of the parents are not used: parents are often snapshots (the Qing 瓊州府 is filed 1820-1911,
        its county 瓊山 1644-1911; the Song 開封府 1053-1119, its county 開封 960-1126)."""
        _, fy, ly = addr[a][:3]
        own = (fy if fy is not None else -9999, ly if ly is not None else 9999)
        out = {}
        for r in reach(a):
            c = cut(own, (REG_YEARS[r]))
            if c:
                out[r] = [c]
        return out

    filer = Filer(data_dir, to_simplified())
    # finer years without a point: CBDB keeps the Tang prefectures twice, once with a point and the years of one
    # snapshot stretched over the dynasty (涼州 741-959), once without a point but with the real runs (涼州 618-742,
    # 756-764, 861-907: lost to Tibet between). The point takes the finer runs of the same name in the same tree.
    fine = defaultdict(lambda: defaultdict(list))
    for a, (n, fy, ly, t, x, y) in addr.items():
        if t in KEEP and a in pointless:
            for r, xs in runs(a).items():
                if r == TANG:            # elsewhere a pointless namesake is not a finer copy (宋 開封府 1053-1119)
                    fine[n][r].extend(xs)
    cities, abroad, skipped = defaultdict(list), defaultdict(list), 0
    for a, (n, fy, ly, t, x, y) in addr.items():
        if t not in KEEP or x is None or y is None:
            continue
        rr = {r: (merge(fine[n][r]) if fine.get(n, {}).get(r) else xs) for r, xs in runs(a).items()}
        # the Tang: only places with those finer runs (its counties carry only the stretched snapshot years)
        rr = {r: xs for r, xs in rr.items() if r != TANG or fine.get(n, {}).get(r)}
        if not rr:
            continue
        if not rr:
            continue
        if a in bad and not filer.confirmed(n, x, y):
            skipped += 1
            continue
        cid = filer.city(x, y)
        for r, xs in rr.items():
            for f, l in xs:
                if cid:
                    cities[cid].append((r, f, l))
                else:
                    abroad[(r, round(x * 2) / 2, round(y * 2) / 2)].append((f, l))

    regimes, out = [], {}
    for rid, zh, en in REGIMES:
        f, l = addr[rid][1], addr[rid][2]
        regimes.append([zh, en, f, l])
    for cid, rows in cities.items():
        by = defaultdict(list)
        for r, f, l in rows:
            by[r].append((f, l))
        out[cid] = [[r, f, l] for r in sorted(by) for f, l in merge(by[r])]
    ab = [[r, f, l] for (r, _, _), xs in sorted(abroad.items()) for f, l in merge(xs)]
    span = merge([(f, l) for zh, en, f, l in regimes if zh in MAIN])
    res = {"source": {"release": RELEASE, "licence": LICENCE,
                      "credit": "中国历代人物传记资料库（CBDB）2025-10-10 版地名表（ADDR_CODES、ADDR_BELONGS_DATA）"},
           "regimes": regimes, "span": span, "cities": dict(sorted(out.items())), "abroad": ab}
    with open(os.path.join(data_dir, "realm.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"realm: {len(out)} cities, {len(ab)} runs abroad, {skipped} suspect points left out, span {span}")
    return res


if __name__ == "__main__":
    build()
