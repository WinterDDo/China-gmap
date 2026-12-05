"""tools/person_pages.py: 古人与我, a page per well-known person of the past and the hub that ties them to the visitor."""
import re
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import city_pages  # noqa: E402
import person_pages as PP  # noqa: E402


@pytest.fixture(scope="module")
def D():
    return city_pages.load()


@pytest.fixture(scope="module")
def M(D):
    return PP.model(D)


@pytest.fixture(scope="module")
def site(D, tmp_path_factory):
    out = tmp_path_factory.mktemp("people")
    (out / "zh").mkdir()
    pages, _ = PP.build(str(out), D)
    return out, pages


def test_a_hundred_people_each_with_a_route(M):
    assert len(M["ids"]) == PP.N_PEOPLE == len(set(M["ids"]))
    for pid in M["ids"]:
        st = M["people"][pid]["stops"]
        assert len({s["city"] for s in st}) >= 3 or sum(1 for s in st if s["y0"] is not None and not s["u"]) >= 2, pid
    assert {"32540", "3767", "3915", "19713"} <= set(M["ids"])        # 李白, 苏轼, 杜甫, 李清照
    ranks = [M["people"][p]["rank"] for p in M["ids"]]
    assert ranks == sorted(ranks, reverse=True)                         # best known first


def test_every_stop_is_a_cbdb_record_in_one_of_todays_cities(D, M):
    pp = D["people"]["people"]
    for pid in M["ids"]:
        recs = {(e[0], e[1], e[4]) for e in pp[pid][7]}
        for s in M["people"][pid]["stops"]:
            assert s["city"] in M["by"]
            for r in s["recs"]:
                assert (r["city"], r["kind"], r["then"]) in recs


def test_a_year_before_the_birth_is_left_empty_not_moved(M):
    yue = M["people"]["8175"]                                           # 岳飞: CBDB gives 鄂州 the year 5
    assert all(r["y0"] is None or r["y0"] >= 1103 for s in yue["stops"] for r in s["recs"] if r["kind"] != "葬")
    for pid in M["ids"]:
        p = M["people"][pid]
        if p["b"] is None:
            continue
        for s in p["stops"]:
            for r in s["recs"]:
                if r["kind"] != "葬" and r["y0"] is not None:
                    assert r["y0"] >= p["b"], (pid, r)


def test_ages_count_the_missing_year_zero_and_need_both_years():
    assert PP.age_at(1036, 1080) == 44
    assert PP.age_at(-10, 5) == 14
    assert PP.age_at(None, 1080) is None and PP.age_at(1036, None) is None
    assert PP.age_at(1036, 1000) is None


def test_every_told_situation_is_a_sourced_line_found_by_its_original_words(D, M):
    pp = D["people"]["people"]
    told = [m for m in M["moments"] if not m["derived"]]
    assert len(told) == len(PP.MOMENTS)
    for m in told:
        lines = [ln for e in pp[m["pid"]][7] if len(e) > 6 and e[6] for ln in e[6]["l"]]
        hit = [ln for ln in lines if ln[1] == m["zh"] and ln[2] == m["en"]]
        assert hit and hit[0][3], m                                   # a line with original words, never 野史
        assert m["q"] == "……".join(hit[0][3])
        assert m["sit"] in PP.SITUATIONS


def test_a_situation_whose_words_are_gone_stops_the_build(D, monkeypatch):
    monkeypatch.setattr(PP, "MOMENTS", [("exile", "3767", "421100", "这句话不在任何原文里")])
    with pytest.raises(ValueError):
        PP.model(D)


def test_worked_out_situations_follow_the_records(M):
    for m in M["moments"]:
        if not m["derived"]:
            continue
        p = M["people"][m["pid"]]
        assert m["from"] == p["home"] and m["city"] != p["home"]
        assert m["year"] is not None and (p["b"] is None or m["year"] >= p["b"])
        if m["sit"] == "leave":
            assert m["age"] is not None and m["age"] <= PP.LEAVE_MAX_AGE
        if m["sit"] == "far":
            assert m["km"] >= PP.FAR_KM


def test_no_page_asks_the_visitor_their_age(site):
    out, _ = site
    for f in out.rglob("index.html"):
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"你今年|你几岁|你的年龄|输入年龄|your age|how old are you", t, re.I), f


def test_the_visitors_cities_stay_in_the_browser(site):
    out, _ = site
    js = (ROOT / "tools" / "site" / "people.js").read_text(encoding="utf-8")
    assert "localStorage" in js and not re.search(r"fetch\(|XMLHttpRequest|sendBeacon|\.cookie", js)
    hub = (out / "zh" / "people" / "index.html").read_text(encoding="utf-8")
    assert "只存在你这台设备的浏览器里，不上传" in hub
    assert "Kept only in this browser on this device; nothing is sent" in (out / "en" / "people" / "index.html").read_text(encoding="utf-8")


def test_pages_in_both_languages_with_their_links(site, M):
    out, pages = site
    assert len(pages) == 2 * PP.N_PEOPLE + 2
    for pid in M["ids"]:
        for lang in ("zh", "en"):
            t = (out / lang / "person" / pid / "index.html").read_text(encoding="utf-8")
            assert f'href="https://www.chinamap.app/{lang}/person/{pid}/"' in t           # canonical
            assert f"?person={pid}" in t                                               # opens the route on the map
            assert "CC BY-NC-SA 4.0" in t
            for other in re.findall(r'href="\.\./\.\./person/(\d+)/"', t):
                assert other in M["people"]
    su = (out / "zh" / "person" / "3767" / "index.html").read_text(encoding="utf-8")
    assert "<h1>苏轼</h1>" in su and "黄冈" in su and "被贬到远方" in su and "低谷里的朋友" in su
    en = (out / "en" / "person" / "19713" / "index.html").read_text(encoding="utf-8")
    assert "<h1>Li Qingzhao</h1>" in en


def test_the_hub_carries_its_data_and_every_person(site, M):
    import json
    out, _ = site
    for lang in ("zh", "en"):
        t = (out / lang / "people" / "index.html").read_text(encoding="utf-8")
        data = json.loads(re.search(r'<script type="application/json" id="hub-data">(.*?)</script>', t, re.S).group(1).replace("<\\/", "</"))
        assert [p[0] for p in data["people"]] == M["ids"]
        assert len(data["cities"]) == len(M["by"])
        assert len(set(re.findall(r'/person/(\d+)/"', t))) == PP.N_PEOPLE
        for k in PP.SITUATIONS:
            assert f'data-sitlist="{k}"' in t and f'data-sit="{k}"' in t
