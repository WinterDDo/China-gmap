"""Life stories (explorations/design-freeze/stories/, checked by build_people.py): every quote must be in the note CBDB
keeps, every year the story adds must be written in a quote, every record on the map gets exactly one page, in the
order of the life. The owner chose sourced stories only (2026-12-03)."""

import copy
import json
import sys

import pytest
from conftest import ROOT

pytest.importorskip("pypinyin")
HERE = ROOT / "explorations" / "design-freeze"
sys.path.insert(0, str(HERE))
import build_people as bp  # noqa: E402

BOOK = ["某譜", None, "開元十三年，仗劍去國，辭親遠遊。"]
P = {"id": 1, "birth": 701,
     "places": [[3, 10, None, None, BOOK], [3, 11, 730, 735, ["某譜", "12", "卷三：開元十九年，初入長安。"]], [1, 12, None, None, None]],
     "elsewhere": [[3, 20, None, None, "益州", ["某譜", None, "謁蘇頲於路中。"]]]}
EXPECTED = {(10, 3, None): ("510100", "居", "峨眉"), (11, 3, 730): ("610100", "居", "長安"), (12, 1, None): ("370800", "籍", "任城")}
STORY = {"name": "某", "pages": [
    {"rec": [10, 3, None], "year": 725, "note": {"zh": "峨眉在今乐山。", "en": "Emei is in today's Leshan."}, "lines": [
        {"k": "在", "zh": "路上见了苏颋。", "en": "On the way he met Su Ting.", "q": "謁蘇頲於路中", "rec": [20, 3, None]},
        {"k": "去", "zh": "这年他离家远游。", "en": "That year he left home.", "q": ["開元十三年", "仗劍去國"]}]},
    {"rec": [11, 3, 730], "lines": [{"k": "来", "zh": "他到了长安。", "en": "He came to Chang'an.", "q": "初入長安", "ref": "卷三"}]}],
    "undated": [{"rec": [12, 1, None], "lines": []}]}


def line(story=STORY):
    return bp.story_line(P, story, EXPECTED, lambda s: s)


def test_a_story_becomes_the_life_line_with_its_pages():
    out = line()
    assert [e[:6] for e in out] == [["510100", "居", 725, None, "峨眉", None], ["610100", "居", 730, 735, "長安", None],
                                    ["370800", "籍", None, None, "任城", None]]
    first = out[0][6]
    assert first["l"][1] == ["去", "这年他离家远游。", "That year he left home.", ["開元十三年", "仗劍去國"], "《某譜》"]
    assert first["l"][0][3] == ["謁蘇頲於路中"]                     # quoted from a record that has no point of its own
    assert first["n"] == ["峨眉在今乐山。", "Emei is in today's Leshan."] and "u" not in first
    assert out[1][6]["l"][0][4] == "《某譜》卷三" and out[2][6] == {"l": [], "u": 1}


def test_the_ways_a_source_writes_a_year():
    assert {"開元十三年", "開元十三載", "二十五歲", "年二十五"} <= bp.year_words(725, 701)
    assert "開元元年" in bp.year_words(713, None) and "寶應元年" in bp.year_words(762, None)
    # an age is read as a whole number: 十一歲 (711) is not in 六十一歲, 年二十 (720) is not in 年二十五
    assert bp.writes_year(bp.year_words(761, 701), ["卒年六十一歲）"]) and not bp.writes_year(bp.year_words(711, 701), ["卒年六十一歲）"])
    assert not bp.writes_year(bp.year_words(720, 701), ["太白年二十五。"]) and bp.writes_year(bp.year_words(720, 701), ["太白年二十。"])


def test_a_record_kept_twice_without_a_point_cannot_be_quoted():
    p = copy.deepcopy(P)
    p["elsewhere"].append([3, 20, None, None, "益州", ["某譜", None, "又一條：謁蘇頲於路中。"]])
    with pytest.raises(AssertionError, match="分不清"):
        bp.story_line(p, STORY, EXPECTED, lambda s: s)


def broken(change):
    st = copy.deepcopy(STORY)
    change(st)
    return st


@pytest.mark.parametrize("change, says", [
    (lambda st: st["pages"][0]["lines"][1].update(q="仗劍去鄉"), "不在 CBDB 的原文里"),          # a quote CBDB does not have
    (lambda st: st["pages"][1]["lines"][0].update(ref="卷四"), "不在 CBDB 的原文里"),             # nor a chapter
    (lambda st: st["pages"][0].update(year=726), "找不到"),                                        # a year no quote writes
    (lambda st: st["undated"].clear(), "没有页"),                                                  # a record on the map without a page
    (lambda st: st["undated"].append(st["pages"].pop()), "不放在年份不详里"),                      # a dated record set apart
    (lambda st: st["pages"].reverse(), "顺序不对"),                                                # 730 before 725
    (lambda st: st["pages"].append(st["undated"].pop()), "要写明什么时候"),                        # in the life, but when?
    (lambda st: st["pages"].append(copy.deepcopy(st["pages"][1])), "只能有一页"),                  # two pages for one record
    (lambda st: st["undated"].append({"rec": [99, 3, None], "lines": []}), "不在地图上"),          # a record not on the map
    (lambda st: st["pages"][0]["lines"][0].update(k="后"), "来/在/去"),                            # a step that is not one of three
    (lambda st: st["pages"][0]["lines"][0].update(en=" "), "来/在/去"),                            # no English
    (lambda st: st["pages"][0]["lines"][1].update(q=["開元十三年", "仗劍"]), "太短"),              # a quote too short to prove anything
    (lambda st: st["pages"][1].update(year=731) or st["pages"][1]["lines"][0].update(q=["開元十九年", "初入長安"]),
     "只能把它当上限"),                                                                             # later than CBDB's 730
    (lambda st: st["undated"][0].update(when={"zh": "某时", "en": "some time", "q": "辭親遠遊之後"}), "时间的依据"),
])
def test_a_story_that_strays_from_its_sources_stops_the_build(change, says):
    with pytest.raises(AssertionError, match=says):
        line(broken(change))


def test_the_built_people_file_carries_the_stories_as_written():
    people = json.load(open(HERE / "data" / "people.json", encoding="utf-8"))["people"]
    for st in bp.load_stories().values():
        built = people[str(st["person"])][7]
        pages = st["pages"] + st.get("undated", [])
        as_built = [[ln[:4] for ln in e[6]["l"]] for e in built]
        as_written = [[[ln["k"], ln["zh"], ln["en"], ln["q"] if isinstance(ln["q"], list) else [ln["q"]]] for ln in pg["lines"]]
                      for pg in pages]
        assert as_built == as_written, f"{st['name']}：故事改过但没有重新生成 people.json"
        assert [e[2] for e in built][:len(st["pages"])] == [pg.get("year", pg["rec"][2]) for pg in st["pages"]]
        assert [bool(e[6].get("u")) for e in built] == [False] * len(st["pages"]) + [True] * len(st.get("undated", []))
