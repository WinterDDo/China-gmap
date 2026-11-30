"""The national border as the website draws it (explorations/design-freeze/data/geo.json).

A map of China published to the public is judged first on what it includes: Taiwan with its islands, 钓鱼岛 and 赤尾屿,
藏南, 阿克赛钦, the South China Sea islands with the ten-dash line. The outline comes from DataV.GeoAtlas, which follows the
standard map; neighbours come from Natural Earth and must never cover any of it. This keeps both true on every commit.
It is not a substitute for a map review number (审图号), which the public beta does not have (docs/DECISIONS.md, 2026-11-30)."""
import json
import math

from conftest import ROOT

GEO = json.load(open(ROOT / "explorations" / "design-freeze" / "data" / "geo.json", encoding="utf-8"))
D = math.pi / 180
R, P1, P2, L0 = 6371.0088, 25 * D, 47 * D, 105 * D
N = (math.sin(P1) + math.sin(P2)) / 2
C = math.cos(P1) ** 2 + 2 * N * math.sin(P1)
R0 = R * math.sqrt(C) / N
OURS = {"达旺（藏南）": (91.86, 27.59), "伊塔那加（藏南）": (93.62, 27.08), "阿克赛钦": (79.5, 35.2), "台北": (121.56, 25.04),
        "钓鱼岛": (123.47, 25.75), "赤尾屿": (124.56, 25.92), "马公（澎湖）": (119.57, 23.57), "兰屿": (121.55, 22.04),
        "金门": (118.35, 24.44), "三亚": (109.5, 18.25), "乌鲁木齐": (87.6, 43.8), "拉萨": (91.1, 29.65)}


def proj(lon, lat):
    rho = R * math.sqrt(C - 2 * N * math.sin(lat * D)) / N
    th = N * (lon * D - L0)
    return rho * math.sin(th) - GEO["frame"]["x0"], GEO["frame"]["y1"] - (R0 - rho * math.cos(th))


def rings(obj):
    if isinstance(obj, list) and obj and isinstance(obj[0], list) and obj[0] and isinstance(obj[0][0], (int, float)):
        return [obj]
    return [r for o in (obj if isinstance(obj, list) else []) for r in rings(o)]


def inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def test_china_includes_its_territory_and_no_neighbour_covers_it():
    nation = rings(GEO["nation"])
    neighbours = [(n["name"], rings(n["rings"])) for n in GEO["neighbours"]]
    for name, (lon, lat) in OURS.items():
        x, y = proj(lon, lat)
        assert any(inside(x, y, r) for r in nation), f"{name} is not inside the national outline"
        assert not [n for n, rs in neighbours if any(inside(x, y, r) for r in rs)], f"{name} lies inside a neighbour"


def test_no_part_of_china_is_listed_as_a_neighbour():
    names = {n["name"] for n in GEO["neighbours"]} | {n["iso"] for n in GEO["neighbours"]}
    assert not names & {"中国", "台湾", "香港", "澳门", "黄岩岛", "CHN", "TWN", "HKG", "MAC", "SCR"}


def test_the_south_china_sea_inset_has_the_ten_dashes_and_its_islands():
    assert len(GEO["jd"]) == 10                 # the 2013 standard map: ten dashes, the tenth east of Taiwan
    assert len(GEO["inset_islands"]) >= 100
