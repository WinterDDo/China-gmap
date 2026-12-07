"""就在你脚下 (build_people.underfoot): every person tied to a city is listed, by era and year, never by fame; a person
CBDB gives no clear dynasty is placed by year, and one with neither stays last as 年代不详."""

import json
import sys

import pytest
from conftest import ROOT

pytest.importorskip("pypinyin")
sys.path.insert(0, str(ROOT / "explorations" / "design-freeze"))
import build_people as bp  # noqa: E402


def test_the_era_comes_from_the_dynasty_else_from_the_year():
    assert bp.era_of("宋", [None]) == bp.era_of("南宋", [1200]) == 4
    assert bp.era_of("清", [1630]) == 7                       # CBDB's dynasty wins over a birth in late Ming
    assert bp.era_of("吴", [190]) == 1 and bp.era_of("吴", [900]) == 3   # 吴 could be 三国吴 or 杨吴: the year decides
    assert bp.era_of("未详", [1500]) == 6 and bp.era_of(None, [-300]) == 0
    assert bp.ERAS_OF[bp.era_of("未详", [None, None])] == ["年代不详", "Era unknown"]


def test_everyone_is_listed_by_era_and_year_not_by_fame(tmp_path):
    line = lambda kind, y=None, office=None: ["330100", kind, y, None, "錢塘", office]  # noqa: E731
    people = {
        1: ["苏轼", "Su Shi", 1037, 1101, "宋", 40, "Q1", [line("官", 1089, "知杭州")]],
        2: ["无名", None, None, None, "宋", 1, None, [line("居", 1050)]],
        3: ["白居易", "Bai Juyi", 772, 846, "唐", 35, "Q2", [line("官", 822, "刺史")]],
        4: ["某", None, None, None, "未详", 1, None, [line("籍")]],
        5: ["林逋", None, 967, 1028, "宋", 3, None, [line("居"), ["320100", "籍", None, None, "x", None, {"l": []}]]],
    }
    ties = {"330100": {pid: {p[7][0][1]} for pid, p in people.items()}}
    (tmp_path / "underfoot").mkdir()
    (tmp_path / "underfoot" / "999999.json").write_text("{}")          # a city that lost its people loses its file
    bp.underfoot(people, ties, {4: None}, str(tmp_path))
    assert not (tmp_path / "underfoot" / "999999.json").exists()
    out = json.loads((tmp_path / "underfoot" / "330100.json").read_text())
    assert [r[0] for r in out["rows"]] == [3, 5, 1, 2, 4]              # 唐 before 宋; in 宋 by year (林逋 967 before 苏轼); fame plays no part
    assert out["rows"][3] == [2, 4, "居", 1050]                        # no birth year: the first year in this city
    assert len(out["people"]) == 5 and out["people"]["5"][7][1] == ["320100", "籍", None, None, "x", None]  # no story pages


def test_a_place_with_a_namesake_of_the_same_years_far_away_is_in_doubt():
    addresses = {"1": ["德化", 1368, 1643, "Xian", 116.0, 29.7, None], "2": ["德化", 1368, 1643, "Xian", 118.2, 25.5, None],
                 "3": ["德化", 1700, 1800, "Xian", 110.0, 30.0, None], "4": ["德化", 1368, 1643, "Xian", 116.1, 29.7, None],
                 "5": ["某州", 1368, 1643, "Sheng", 100.0, 30.0, None], "6": ["某州", 1368, 1643, "Sheng", 120.0, 30.0, None]}
    # 1 and 2 overlap and lie far apart; 3 is of other years; 4 is close to 1 (the same place); provinces don't count
    assert bp.namesakes(addresses) == {"1", "2", "4"}
    assert not bp.namesakes({"4808": ["山陰", 1368, 1643, "Xian", 112.9, 39.4, None],
                             "5397": ["山陰", 1368, 1643, "Xian", 120.6, 30.0, None]})   # the Shanxi one is left out already


def test_only_the_less_used_namesake_is_in_doubt():
    addresses = {"1": ["福州", 960, 1279, "Zhou", 119.3, 26.1, None], "2": ["福州", 908, 1121, "Zhou", 122.6, 42.7, None]}
    assert bp.namesakes(addresses, {"1": 300, "2": 2}) == {"2"}       # the Song one is not in doubt for the Liao one
    assert bp.plausible("明", 1) is None and bp.plausible("明", 1505) == 1505 and bp.plausible("未详", 1) == 1
