"""The realm layer of the year ruler (explorations/design-freeze/data/realm.json, built by build_realm.py from CBDB)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "explorations", "design-freeze", "data")
REALM = json.load(open(os.path.join(DATA, "realm.json"), encoding="utf-8"))
CITY = {c["n"]: c["id"] for c in json.load(open(os.path.join(DATA, "cities.json"), encoding="utf-8"))}
NAMES = [g[0] for g in REALM["regimes"]]


def at(city, y):
    """As the page does it: of the dynasties on record that year, the one with the shortest run (the dated one)."""
    best = None
    for r, f, l in REALM["cities"].get(CITY[city], []):
        if f <= y <= l and (best is None or l - f < best[1]):
            best = (r, l - f)
    return NAMES[best[0]] if best else None


def test_shape_and_source():
    assert REALM["source"]["release"] == "2025-10-10" and "NC" in REALM["source"]["licence"]
    assert NAMES == ["唐", "辽", "宋", "金", "元", "明", "清"]
    assert REALM["span"] == [[618, 907], [960, 1911]]       # no Sui, no Five Dynasties: CBDB has no prefectures for them
    for cid, rows in REALM["cities"].items():
        assert cid in CITY.values()
        for r, f, l in rows:
            g = REALM["regimes"][r]
            assert g[2] <= f <= l <= g[3], (cid, r, f, l)


def test_known_changes_show():
    assert at("武威", 755) == "唐" and at("武威", 800) is None and at("武威", 870) == "唐"   # 涼州 lost to Tibet 764-861
    assert at("开封", 1101) == "宋" and at("开封", 1200) == "金"
    assert at("杭州", 1200) == "宋" and at("杭州", 1300) == "元"
    assert at("北京", 1000) == "辽" and at("北京", 1200) == "金"
    assert at("海口", 1700) == "清"                          # the county keeps its own years under a snapshot prefecture


def test_no_record_stays_empty():
    assert at("拉萨", 755) is None and at("大理", 1000) is None    # 吐蕃, 大理: no tree in CBDB, so no colour
