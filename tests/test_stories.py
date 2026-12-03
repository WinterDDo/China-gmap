"""Life stories (explorations/design-freeze/stories/, checked by build_people.py): every quote must be in the note CBDB
keeps (with the record, another record, a posting, or a tie to another person), every year the story adds must be
written in a quote, every record on the map gets exactly one page, in the order of the life. The owner chose sourced
stories (2026-12-03) and then let a line no source supports be told, marked 来源可能不实, without numbers or years."""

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
EXPECTED = {(10, 3, None): ("510100", "居", "峨眉", None), (11, 3, 730): ("610100", "居", "長安", None),
            (12, 1, None): ("370800", "籍", "任城", None)}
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
    (lambda st: st["pages"][0].pop("year"), "要写明什么时候"),                                     # in the life, but when?
    (lambda st: st["pages"].append(st["undated"].pop()), "只能排在一生的开头"),                    # a native place after 730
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
        quotes = lambda ln: [] if ln.get("wild") else ln["q"] if isinstance(ln["q"], list) else [ln["q"]]  # noqa: E731
        as_written = [[[ln["k"], ln["zh"], ln["en"], quotes(ln)] for ln in pg["lines"]] for pg in pages]
        assert as_built == as_written, f"{st['name']}：故事改过但没有重新生成 people.json"
        assert [e[2] for e in built][:len(st["pages"])] == [pg.get("year", pg["rec"][2]) for pg in st["pages"]]
        assert [bool(e[6].get("u")) for e in built] == [False] * len(st["pages"]) + [True] * len(st.get("undated", []))


# a posting, a tie to another person, and a line no source supports
POSTED = dict(copy.deepcopy(P), posts=[["知某州軍州事", 4, 760, 761, ["某譜", None, "以某官安置某州。"]]],
              assoc=[[77, "某乙", "相唱和", None, ["宋人傳記資料索引(電子版)", "5", "累官守某州 適某甲謫此 日與相倡和"]]])
POSTED_EXPECTED = {**EXPECTED, (4, "官", 760, "知某州軍州事"): ("430100", "官", "某州", "知某州軍州事")}
POSTED_PAGE = {"rec": [4, "官", 760, "知某州軍州事"], "lines": [
    {"k": "来", "zh": "他被安置在某州。", "en": "He was sent to live in Mouzhou.", "q": "以某官安置某州"},
    {"k": "在", "zh": "知州某乙天天和他唱和。", "en": "The prefect, Mou Yi, wrote poems with him daily.", "q": "適某甲謫此 日與相倡和",
     "with": 77},
    {"k": "去", "zh": "他在城东开荒种地。", "en": "He farmed a slope east of town.", "wild": True}]}


def with_posting(change=lambda st: None):
    st = copy.deepcopy(STORY)
    st["pages"].append(copy.deepcopy(POSTED_PAGE))
    change(st)
    return bp.story_line(POSTED, st, POSTED_EXPECTED, lambda s: s)


def test_a_posting_has_its_page_quoting_its_note_a_tie_and_a_marked_line():
    out = with_posting()
    page = out[2]
    assert page[:6] == ["430100", "官", 760, 761, "某州", "知某州軍州事"]
    assert page[6]["l"][0][3:] == [["以某官安置某州"], "《某譜》"]
    assert page[6]["l"][1][3:] == [["適某甲謫此 日與相倡和"], "《宋人傳記資料索引(電子版)》·某與某乙"]   # the tie it is filed on
    assert page[6]["l"][2] == ["去", "他在城东开荒种地。", "He farmed a slope east of town.", [], None]   # shown as 来源可能不实


def wild(**kw):
    return lambda st: st["pages"][2]["lines"][2].update(**kw)


@pytest.mark.parametrize("change, says", [
    (wild(q="以某官安置某州"), "就不再引原文"),                                         # marked untrue, yet quoting
    (wild(zh="他在城东开荒种地，住了三年。"), "不写年份和数字"),                          # a number no source gives
    (wild(en="In 1080 he farmed a slope."), "不写年份和数字"),
    (wild(zh="两年后他开荒种地。"), "不写年份和数字"),                                     # a length of time
    (wild(zh="他在这里住了三十多年。"), "不写年份和数字"),
    (wild(zh="元祐年间他在城东开荒。"), "不写年份和数字"),                                 # an era year
    (wild(zh="他第一次开荒种地。"), "不写年份和数字"),                                     # an order
    (wild(en="He farmed there for two years."), "不写年份和数字"),                         # a number word
    (lambda st: st["pages"][2]["lines"][2].pop("wild"), "要标 wild"),                 # no quote, not marked
    (lambda st: st["pages"][2]["lines"][1].update(q="日與相倡和詩"), "交往原文"),        # not in the tie's note
    (lambda st: st["pages"][2]["lines"][1].update(**{"with": 78}), "交往原文"),          # no tie with that person
])
def test_a_posting_page_that_strays_stops_the_build(change, says):
    with pytest.raises(AssertionError, match=says):
        with_posting(change)


def test_a_native_place_may_open_a_life_and_a_grave_close_it_without_a_year():
    p = copy.deepcopy(P)
    p["places"].append([9, 13, None, None, None])
    expected = {**EXPECTED, (13, 9, None): ("370800", "葬", "某陵", None)}
    st = copy.deepcopy(STORY)
    st["pages"].insert(0, st["undated"].pop())                  # 任城, the native place, first
    st["pages"].append({"rec": [13, 9, None], "lines": []})     # the grave last
    out = bp.story_line(p, st, expected, lambda s: s)
    assert [e[1] for e in out] == ["籍", "居", "居", "葬"] and out[0][2] is None and out[-1][2] is None
    st["pages"].insert(2, st["pages"].pop())                    # the grave before 730
    with pytest.raises(AssertionError, match="葬地之后"):
        bp.story_line(p, st, expected, lambda s: s)
    st = copy.deepcopy(STORY)
    st["pages"].insert(0, st["undated"].pop())
    emei = st["pages"].pop(1)
    emei.pop("year")
    emei["when"] = {"q": "辭親遠遊", "zh": "离家远游时", "en": "When he left home"}
    st["pages"] += [{"rec": [13, 9, None], "lines": []}, emei]    # a page told by its when, after the grave
    with pytest.raises(AssertionError, match="葬地之后"):
        bp.story_line(p, st, expected, lambda s: s)


def test_an_office_gets_its_place_and_old_names_match_todays():
    assert bp.office_at("知某州軍州事", "密州") == "知密州軍州事"
    assert bp.office_at("通判某州軍州事", "杭州") == "通判杭州軍州事"
    assert bp.office_at("知某府軍府事", "開封") == "知某府軍府事"            # 開封 does not end in 府: left as CBDB writes it
    simp = bp.to_simplified()
    assert bp.stem("定州市", simp) == bp.stem("定州", simp) == "定"         # a county-level city keeps its old name
    assert bp.stem("郑州市", simp) == bp.stem("鄭州", simp) == "郑"
    assert bp.stem("庆城县", simp) == "庆城" != bp.stem("慶州", simp)       # 城 is part of the name: 慶州 is not 庆城
    assert bp.stem("江城区", simp) == "江城" and bp.stem("柳城县", simp) == "柳城"
