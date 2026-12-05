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
