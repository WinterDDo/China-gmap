"""World preview (path 丙): build_world.py turns a Wikidata answer into data/world.json; tools/site/world.html draws it.

The fixture is made-up data in the shape of a Wikidata answer, so every branch is covered: a dated stop, a stop with
no year, a place that is a country, a place with no coordinates, a year known only to the decade, a burial in the
place of death."""
import json
import os
import re
import sys

import pytest
from conftest import FIXTURES, ROOT

sys.path.insert(0, os.path.join(ROOT, "explorations", "design-freeze"))
import build_world as bw  # noqa: E402

SITE = os.path.join(ROOT, "tools", "site")


@pytest.fixture
def built(tmp_path):
    return bw.build(os.path.join(FIXTURES, "world_wikidata.json"), str(tmp_path / "world.json"), show=["Q5582"])


def test_dated_stops_run_in_time_order_with_the_age_at_each(built):
    p = built["people"][0]
    assert [(s["en"], s["kind"], s["from"]) for s in p["stops"]] == [
        ("Town A", "born", 1853), ("City B", "lived", 1869), ("City J", "lived", 1879), ("City C", "lived", 1888), ("Village H", "died", 1890)]
    assert [s["age"] for s in p["stops"]] == [None, 16, 26, 35, 37]
    assert p["stops"][1]["to"] == 1873


def test_a_place_without_a_year_is_listed_apart_never_guessed_into_the_line(built):
    p = built["people"][0]
    assert sorted(s["en"] for s in p["undated"]) == ["City D", "City G"]     # City G's year is only known to the decade
    assert all(s["from"] is None and "age" not in s for s in p["undated"])


def test_countries_and_places_without_coordinates_are_left_out(built):
    names = [s["en"] for s in built["people"][0]["stops"] + built["people"][0]["undated"]]
    assert "Country E" not in names and "Place F" not in names


def test_every_stop_links_to_its_own_wikidata_statement(built):
    p = built["people"][0]
    for s in p["stops"] + p["undated"] + p["burial"]:
        assert re.fullmatch(r"https://www\.wikidata\.org/wiki/Q5582#Q5582\$[a-z]", s["src"]), s["src"]
    assert p["src"] == "https://www.wikidata.org/wiki/Q5582"


def test_a_wrong_id_stops_the_build(tmp_path):
    raw = json.load(open(os.path.join(FIXTURES, "world_wikidata.json"), encoding="utf-8"))
    raw["answers"]["people"]["results"]["bindings"][0]["en"]["value"] = "Someone else"
    f = tmp_path / "raw.json"
    f.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(SystemExit):
        bw.build(str(f), str(tmp_path / "o.json"), show=["Q5582"])


def test_the_query_asks_only_for_the_five_kinds_of_place_and_drops_deprecated_statements():
    q = bw.queries()["stops"]
    for p in ("P19", "P551", "P937", "P20", "P119"):
        assert f"p:{p} ps:{p}" in q
    assert "DeprecatedRank" in q


def test_the_land_is_coastlines_only():
    land = json.load(open(os.path.join(ROOT, "explorations", "design-freeze", "data", "world_land.json"), encoding="utf-8"))
    assert "no borders" in land["about"] and len(land["rings"]) > 500
    assert all(len(r) % 2 == 0 for r in land["rings"])


def test_the_page_draws_no_borders_and_names_its_sources_in_both_languages():
    html = open(os.path.join(SITE, "world.html"), encoding="utf-8").read()
    assert "border" not in re.sub(r"<!--.*?-->|no borders|不画国界|Land and sea only", "", html, flags=re.S).replace("border:", "").replace("border-radius", "")
    for s in ("Wikidata", "维基数据", "Natural Earth", "CC0"):
        assert s in html


def test_the_vote_choices_are_the_same_on_the_page_and_the_dashboard():
    page = open(os.path.join(SITE, "world.html"), encoding="utf-8").read()
    stats = open(os.path.join(SITE, "stats.html"), encoding="utf-8").read()
    vote = dict((c, zh) for c, zh in re.findall(r'\["([A-Z]{2})", "([^"]+)", "[^"]+"\]', page))
    board = dict(re.findall(r'([A-Z]{2}): "([^"]+)"', stats[stats.index("n: {"):stats.index("}", stats.index("n: {"))]))
    assert vote and vote == board


def test_a_dated_burial_stays_off_the_line_and_off_the_age_count(tmp_path):
    # Marie Curie was moved to the Panthéon in 1995: a line through it would give her an age of 128
    raw = json.load(open(os.path.join(FIXTURES, "world_wikidata.json"), encoding="utf-8"))
    for b in raw["answers"]["stops"]["results"]["bindings"]:
        if b["prop"]["value"] == "P119":
            b["start"], b["startP"] = {"value": "+1995-04-20T00:00:00Z"}, {"value": "11"}
    f = tmp_path / "raw.json"
    f.write_text(json.dumps(raw), encoding="utf-8")
    p = bw.build(str(f), str(tmp_path / "o.json"), show=["Q5582"])["people"][0]
    assert all(s["kind"] != "buried" for s in p["stops"]) and [s["en"] for s in p["burial"]] == ["Village H"]


def test_names_fall_back_to_mul_and_plain_zh_and_come_out_simplified(tmp_path):
    q = bw.queries()
    for part in ('"mul"', '"zh-hans"', '"zh"', "COALESCE"):
        assert part in q["stops"] and part in q["people"]
    raw = json.load(open(os.path.join(FIXTURES, "world_wikidata.json"), encoding="utf-8"))
    raw["answers"]["stops"]["results"]["bindings"][0]["zh"] = {"value": "聖保羅"}
    f = tmp_path / "raw.json"
    f.write_text(json.dumps(raw), encoding="utf-8")
    p = bw.build(str(f), str(tmp_path / "o.json"), show=["Q5582"])["people"][0]
    assert "圣保罗" in [s["zh"] for s in p["stops"] + p["undated"] + p["burial"]]


def test_the_page_styles_no_class_that_pages_css_also_styles():
    # 古人与我 added a .stops list to pages.css; this page's own .stops list then lost its layout,
    # and its .who row of people picked up the hub's .who tile (12-07)
    html = open(os.path.join(SITE, "world.html"), encoding="utf-8").read()
    css = open(os.path.join(SITE, "pages.css"), encoding="utf-8").read()
    own = set(re.findall(r"^\.([a-z][\w-]*)", html[html.index("<style>"):html.index("</style>")], flags=re.M))
    shared = set(re.findall(r"\.([a-z][\w-]*)", css))
    assert own & shared <= {"credit", "src"}, own & shared        # those two are meant to build on the shared look
