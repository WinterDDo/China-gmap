"""Each city's point on the map is its seat (驻地): the map puts the city's name and flag there, and the city pages
measure 「往X约 N 公里」 between these points.

The points come from DataV's prefecture `center` (explorations/style-proposals/prep.py). Where DataV's is not the seat,
prep.py's SEAT_FIX takes the seat from DataV's own county-level record: 大兴安岭's `center` was 塔河县's, about 216 km
north of the 行署 in 加格达奇 (owner, 2026-12-26; docs/DECISIONS.md)."""

import json
import math
import re
import sys

from conftest import ROOT

sys.path.insert(0, str(ROOT))
from pipeline.core.geo import albers, from_map  # noqa: E402

DESIGN = ROOT / "explorations" / "design-freeze" / "data"
STYLES = ROOT / "explorations" / "style-proposals" / "data"
JIAGEDAQI = (124.126716, 50.424654)   # DataV 232700_full.json, 加格达奇区 (232718) `center`


def load(path):
    return json.load(open(path, encoding="utf-8"))


def km(a, b):
    (lon1, lat1), (lon2, lat2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def inside(pt, polys):
    def pip(ring):
        x, y = pt
        hit = False
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i], ring[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                hit = not hit
        return hit
    return any(pip(poly[0]) and not any(pip(h) for h in poly[1:]) for poly in polys)


def test_da_hinggan_ling_sits_at_jiagedaqi_not_tahe():
    c = next(c for c in load(DESIGN / "cities.json") if c["id"] == "232700")
    assert km(tuple(map(float, from_map(c["x"], c["y"]))), JIAGEDAQI) < 1
    assert km(tuple(map(float, from_map(c["x"], c["y"]))), (124.711526, 52.335262)) > 200   # DataV's 塔河 point


def test_seat_fix_in_the_generator_is_the_point_in_the_data():
    src = (ROOT / "explorations" / "style-proposals" / "prep.py").read_text(encoding="utf-8")
    assert re.search(r'SEAT_FIX = \{[^}]*"232700": \[124\.126716, 50\.424654\]', src)
    fr = load(STYLES / "geo.json")["frame"]          # prep.py's own frame, unrounded
    ax, ay = albers(*JIAGEDAQI)
    c = next(c for c in load(DESIGN / "cities.json") if c["id"] == "232700")
    assert (c["x"], c["y"]) == (round(ax - fr["x0"], 1), round(fr["y1"] - ay, 1))


def test_both_city_lists_put_every_city_at_the_same_point():
    a = {c["id"]: (c["x"], c["y"]) for c in load(STYLES / "cities.json")}
    b = {c["id"]: (c["x"], c["y"]) for c in load(DESIGN / "cities.json")}
    assert a == b


def test_every_prefecture_point_lies_inside_its_own_outline():
    shapes = {p["id"]: p["rings"] for p in load(DESIGN / "geo.json")["prefectures"]}
    cities = [c for c in load(DESIGN / "cities.json") if c["kind"] not in ("municipality", "sar")]
    assert len(cities) == 332
    outside = [(c["id"], c["n"]) for c in cities if not inside((c["x"], c["y"]), shapes[c["id"]])]
    assert outside == []
