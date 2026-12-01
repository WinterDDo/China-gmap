"""CBDB (pipeline/sources/cbdb.py): who is kept, what years become, which points are suspect; and the data rules.

No network: a small SQLite file with CBDB's table and column names stands in for the release.
"""
import sqlite3
import sys

from conftest import ROOT

sys.path.insert(0, str(ROOT))
from pipeline.check import check_cbdb  # noqa: E402
from pipeline.sources import cbdb  # noqa: E402

SCHEMA = """
CREATE TABLE BIOG_MAIN (c_personid INT, c_name_chn TEXT, c_name TEXT, c_index_year INT, c_birthyear INT, c_deathyear INT,
                        c_dy INT, c_female INT, c_fl_earliest_year INT, c_fl_latest_year INT);
CREATE TABLE DYNASTIES (c_dy INT, c_dynasty_chn TEXT);
CREATE TABLE ADDR_CODES (c_addr_id INT, c_name_chn TEXT, c_firstyear INT, c_lastyear INT, c_admin_type TEXT, x_coord REAL, y_coord REAL);
CREATE TABLE ADDR_BELONGS_DATA (c_addr_id INT, c_belongs_to INT);
CREATE TABLE BIOG_ADDR_CODES (c_addr_type INT, c_addr_desc_chn TEXT);
CREATE TABLE BIOG_ADDR_DATA (c_personid INT, c_addr_id INT, c_addr_type INT, c_sequence INT, c_firstyear INT, c_lastyear INT);
CREATE TABLE POSTED_TO_OFFICE_DATA (c_personid INT, c_office_id INT, c_posting_id INT, c_sequence INT, c_firstyear INT, c_lastyear INT);
CREATE TABLE POSTED_TO_ADDR_DATA (c_posting_id INT, c_personid INT, c_office_id INT, c_addr_id INT);
CREATE TABLE OFFICE_CODES (c_office_id INT, c_office_chn TEXT);
"""


def make_db(path):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO DYNASTIES VALUES (?,?)", [(15, "宋"), (19, "清")])
    con.executemany("INSERT INTO BIOG_ADDR_CODES VALUES (?,?)", [(1, "籍貫(基本地址)"), (3, "前住地"), (9, "葬地"), (13, "八旗清代")])
    # a parent (京東西路) with four places near each other, and 徐州 given a point 420 km away, as in the real release
    con.executemany("INSERT INTO ADDR_CODES VALUES (?,?,?,?,?,?,?)", [
        (100, "京東西路", 960, 1126, "Lu", None, None),
        (101, "應天府", 960, 1126, "Fu", 115.65, 34.44), (102, "兗州", 960, 1126, "Zhou", 116.85, 35.55),
        (103, "濟州", 960, 1126, "Zhou", 116.58, 35.41), (104, "單州", 960, 1126, "Zhou", 116.08, 34.80),
        (11242, "徐州", 960, 1126, "Zhou", 115.657387, 39.019436),
        (3424, "徐州", 1137, 1234, "Zhou", 115.657387, 39.019436),          # the same wrong point, another period
        (200, "眉山", 0, 0, "Xian", 103.83, 30.05), (201, "杭州", 960, 1126, "Zhou", 120.17, 30.29),
        (202, "[未詳]", 0, 0, None, None, None)])
    con.executemany("INSERT INTO ADDR_BELONGS_DATA VALUES (?,?)", [(a, 100) for a in (101, 102, 103, 104, 11242)])
    con.executemany("INSERT INTO BIOG_MAIN VALUES (?,?,?,?,?,?,?,?,?,?)", [
        (3767, "蘇軾", "Su Shi", 1036, 1036, 1101, 15, 0, None, None),
        (9001, "某甲", "Mou Jia", 1060, 0, 0, 15, 0, None, None),          # 0 = unknown
        (9002, "某乙", None, None, 1906, 1967, 19, 0, None, None),          # born after 1900: not history
        (339780, "溥仪", None, None, None, None, 19, 0, None, None),        # no year at all
        (9003, "無名", None, 1100, 1040, 1100, 15, 0, None, None),          # no Wikipedia article: not kept
        (9004, "蘇軾", "Su Shi", 1036, 1036, 1101, 15, 0, None, None)])     # a second record of the same person
    con.executemany("INSERT INTO BIOG_ADDR_DATA VALUES (?,?,?,?,?,?)", [
        (3767, 200, 1, 1, 0, 0), (3767, 201, 3, 2, 1071, 1074), (3767, 11242, 3, 3, 1077, 1079),
        (3767, 202, 3, 4, 1080, 1084), (3767, 200, 13, 5, 1036, None), (9001, 201, 9, 1, 0, 0),
        (9001, 3424, 3, 2, 1140, None)])
    con.executemany("INSERT INTO POSTED_TO_OFFICE_DATA VALUES (?,?,?,?,?,?)", [
        (3767, 7, 1, 1, 1071, 1074), (3767, 8, 2, 2, 1974, 1076)])            # 1974: a typo for 1074 in the release
    con.executemany("INSERT INTO POSTED_TO_ADDR_DATA VALUES (?,?,?,?)", [(1, 3767, 7, 201), (2, 3767, 8, 11242)])
    con.executemany("INSERT INTO OFFICE_CODES VALUES (?,?)", [(7, "通判某州軍州事"), (8, "知某州軍州事")])
    con.commit()
    con.close()


SITELINKS = {3767: ("Q36020", 55), 9001: ("Q1", 2), 9002: ("Q2", 9), 339780: ("Q3", 80), 9004: ("Q36020", 55)}


def test_people_years_places_and_suspect_points(tmp_path):
    db = tmp_path / "cbdb.db"
    make_db(db)
    out = cbdb.tidy(db, SITELINKS)
    people = {p["id"]: p for p in out["people"]}
    assert set(people) == {3767, 9001}          # 9002 born 1906, 溥仪 without years, 9003 without article, 9004 a twin
    su = people[3767]
    assert (su["name"], su["dynasty"], su["birth"], su["death"], su["wikidata"], su["sitelinks"]) == ("蘇軾", "宋", 1036, 1101, "Q36020", 55)
    assert su["places"][0] == [1, 200, None, None]                # CBDB's 0 for an unknown year becomes None
    assert [r[1] for r in su["places"]] == [200, 201, 11242]      # unlocated places and banner records are left out
    assert su["posts"] == [["通判某州軍州事", 201, 1071, 1074], ["知某州軍州事", 11242, None, 1076]]   # 1974 is no year here
    assert people[9001]["birth"] is None and people[9001]["death"] is None
    xz = out["addresses"][11242]
    assert xz[6] and "京東西路" in xz[6]                             # the Song 徐州 point is suspect
    assert "同一处错误" in out["addresses"][3424][6]                   # copied to another period: suspect too
    assert out["addresses"][201][6] is None
    assert out["counts"]["kept"] == 2 and out["counts"]["suspect"] == 2


def test_processed_sample_passes_the_rules_and_a_broken_one_does_not(tmp_path):
    db = tmp_path / "cbdb.db"
    make_db(db)
    out = cbdb.tidy(db, SITELINKS)
    data = {"release": {"date": "2025-10-10", "licence": "CC BY-NC-SA 4.0"}, **out}
    assert check_cbdb(data) == []
    broken = {**data, "people": [dict(data["people"][0], birth=0)]}
    assert any("birth=0" in p for p in check_cbdb(broken))
    modern = {**data, "people": [dict(data["people"][0], birth=1906)]}
    assert any("只讲历史" in p for p in check_cbdb(modern))
    newer = {**data, "release": {"date": "2026-11-28", "licence": "CBDB terms"}}
    assert any("只用 2025-10-10" in p for p in check_cbdb(newer))


def test_sitelinks_file_keeps_the_best_linked_item(tmp_path):
    f = tmp_path / "sl.csv"
    f.write_text("p,id,sl\nhttp://www.wikidata.org/entity/Q1,0003767,3\nhttp://www.wikidata.org/entity/Q36020,0003767,55\n"
                 "http://www.wikidata.org/entity/Q9,bad,1\n", encoding="utf-8")
    assert cbdb.read_sitelinks(f) == {3767: ("Q36020", 55)}
