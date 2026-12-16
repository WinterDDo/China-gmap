"""The first screen (design freeze 5.35): the start cards name people of the past, and every name, and what it says they
did in that city, must be what data/people.json (CBDB) records. The loading screen's words count the people too."""
import json
import re

from conftest import ROOT

DF = ROOT / "explorations" / "design-freeze"
PAGE = (DF / "index.html").read_text(encoding="utf-8")
PEOPLE = json.loads((DF / "data" / "people.json").read_text(encoding="utf-8"))["people"]


def start_people():
    m = re.search(r"const START_PEOPLE = (\{.*?\});\n", PAGE, re.S)
    assert m, "START_PEOPLE not found in the page"
    return json.loads(re.sub(r"(?<=[{,\s])\"?(\d+)\"?:", r'"\1":', m.group(1)))


def test_every_start_city_has_people():
    start = re.search(r"const START16 = (\[.*?\]);", PAGE).group(1)
    sp = start_people()
    assert set(json.loads(start)) == set(sp)
    phone = re.search(r"const START_M = (\[.*?\]);", PAGE).group(1)
    assert set(json.loads(phone)) <= set(sp)


def test_start_people_match_cbdb():
    for city, rows in start_people().items():
        assert rows, city
        for pid, kind, zh, en in rows:
            p = PEOPLE[pid]
            assert (p[0], p[1]) == (zh, en), (pid, zh, en)
            kinds = {st[1] for st in p[7] if st[0] == city}
            assert kind in kinds, f"{zh} has no {kind} record in {city} (has {kinds})"


def test_loading_words_count_people():
    assert "四千多位古人" in PAGE and "Over four thousand lives" in PAGE
    assert 4000 <= len(PEOPLE) < 5000, "update the loading screen's words (and POSTER_PEOPLE in tools/build_site.py)"
