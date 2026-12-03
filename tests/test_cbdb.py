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
CREATE TABLE BIOG_ADDR_DATA (c_personid INT, c_addr_id INT, c_addr_type INT, c_sequence INT, c_firstyear INT, c_lastyear INT,
                             c_source INT, c_pages TEXT, c_notes TEXT);
CREATE TABLE TEXT_CODES (c_textid INT, c_title_chn TEXT);
CREATE TABLE POSTED_TO_OFFICE_DATA (c_personid INT, c_office_id INT, c_posting_id INT, c_sequence INT, c_firstyear INT, c_lastyear INT,
                                    c_source INT, c_pages TEXT, c_notes TEXT);
CREATE TABLE POSTED_TO_ADDR_DATA (c_posting_id INT, c_personid INT, c_office_id INT, c_addr_id INT);
CREATE TABLE OFFICE_CODES (c_office_id INT, c_office_chn TEXT);
CREATE TABLE ASSOC_CODES (c_assoc_code INT, c_assoc_pair INT, c_assoc_desc_chn TEXT);
CREATE TABLE ASSOC_DATA (c_assoc_code INT, c_personid INT, c_assoc_id INT, c_assoc_first_year INT, c_sequence INT,
                         c_source INT, c_pages TEXT, c_notes TEXT);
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
        (9004, "蘇軾", "Su Shi", 1036, 1036, 1101, 15, 0, None, None),      # a second record of the same person
        (11415, "方子容", None, None, None, None, 15, 0, None, None)])       # no Wikipedia article: named in a tie only
    con.executemany("INSERT INTO TEXT_CODES VALUES (?,?)", [(0, "未知"), (7, "宋史:列傳")])   # 0: no book named
    con.executemany("INSERT INTO BIOG_ADDR_DATA VALUES (?,?,?,?,?,?,?,?,?)", [
        (3767, 200, 1, 1, 0, 0, None, None, None), (3767, 201, 3, 2, 1071, 1074, 7, "10801", "通判杭州。\r\n"),
        (3767, 11242, 3, 3, 1077, 1079, None, None, " "), (3767, 202, 3, 4, 1080, 1084, 7, None, "謫居黃州。"),
        (3767, 200, 13, 5, 1036, None, None, None, None), (9001, 201, 9, 1, 0, 0, None, None, None),
        (9001, 3424, 3, 2, 1140, None, None, None, None)])
    con.executemany("INSERT INTO POSTED_TO_OFFICE_DATA VALUES (?,?,?,?,?,?,?,?,?)", [
        (3767, 7, 1, 1, 1071, 1074, None, None, None), (3767, 8, 2, 2, 1974, 1076, None, None, None),   # 1974: a typo
        (3767, 9, 3, 3, 1101, None, None, None, "提舉成都玉局觀\r\n"),       # no point, but a note: kept
        (3767, 10, 4, 4, 1086, None, None, None, None)])                      # no point, no note: left out
    con.executemany("INSERT INTO POSTED_TO_ADDR_DATA VALUES (?,?,?,?)", [(1, 3767, 7, 201), (2, 3767, 8, 11242),
                                                                         (3, 3767, 9, 202), (4, 3767, 10, 202)])
    con.executemany("INSERT INTO OFFICE_CODES VALUES (?,?)", [(7, "通判某州軍州事"), (8, "知某州軍州事"), (9, "提舉宮觀"),
                                                             (10, "知禮部貢舉事")])
    con.executemany("INSERT INTO ASSOC_CODES VALUES (?,?,?)", [(1, 1, "相唱和"), (2, 2, "友"), (3, 4, "是Y的恩主"), (4, 3, "恩主是Y")])
    con.executemany("INSERT INTO ASSOC_DATA VALUES (?,?,?,?,?,?,?,?)", [
        (1, 3767, 11415, -1, 1, 7, "3", "累官守惠州 適蘇軾謫惠 日與相倡和"),   # filed on both people, the note twice
        (1, 11415, 3767, -1, 1, 7, "3", "累官守惠州 適蘇軾謫惠 日與相倡和"),
        (3, 9001, 3767, 1080, 1, 0, None, "謫黃時與之友善"),                  # only on the other person's record
        (2, 3767, 9001, -1, 2, None, None, " ")])                             # a blank note: no tie kept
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
    assert su["places"][0] == [1, 200, None, None, None]          # CBDB's 0 for an unknown year becomes None; no note
    assert [r[1] for r in su["places"]] == [200, 201, 11242]      # unlocated places and banner records are left out
    assert su["places"][1][4] == ["宋史:列傳", "10801", "通判杭州。"]   # the note CBDB keeps, with its book and page
    assert su["places"][2][4] is None                              # a blank note is no note
    assert su["elsewhere"] == [[3, 202, 1080, 1084, "[未詳]", ["宋史:列傳", None, "謫居黃州。"]]]   # no point: kept for its note
    assert su["posts"] == [["通判某州軍州事", 201, 1071, 1074, None],
                           ["提舉宮觀", 202, 1101, None, [None, None, "提舉成都玉局觀"]],       # no point, kept for its note
                           ["知某州軍州事", 11242, None, 1076, None]]       # sorted by CBDB's 1974, which is no year here
    # ties to other people, once per person and note, from either side's record; -1 (unknown year) is None. A tie read
    # from the other person's row is turned around (是Y的恩主 → 恩主是Y); CBDB's book 0 (「未知」) is no book
    assert su["assoc"] == [[11415, "方子容", "相唱和", None, ["宋史:列傳", "3", "累官守惠州 適蘇軾謫惠 日與相倡和"]],
                           [9001, "某甲", "恩主是Y", 1080, [None, None, "謫黃時與之友善"]]]
    assert people[9001]["assoc"] == [[3767, "蘇軾", "是Y的恩主", 1080, [None, None, "謫黃時與之友善"]]]
    assert people[9001]["birth"] is None and people[9001]["death"] is None
    xz = out["addresses"][11242]
    assert xz[6] and "京東西路" in xz[6]                             # the Song 徐州 point is suspect
    assert "同一处错误" in out["addresses"][3424][6]                   # copied to another period: suspect too
    assert out["addresses"][201][6] is None
    assert out["counts"]["kept"] == 2 and out["counts"]["suspect"] == 2
    assert out["borrowed"] == {} and out["counts"]["borrowed"] == 0


def test_a_twin_record_is_not_fuller_for_postings_off_the_map(tmp_path):
    db = tmp_path / "cbdb.db"
    make_db(db)
    con = sqlite3.connect(db)                 # the twin 9004 gets many postings, all at a place with no point, all noted
    con.executemany("INSERT INTO POSTED_TO_OFFICE_DATA VALUES (?,?,?,?,?,?,?,?,?)",
                    [(9004, 9, 10 + i, i, 1090 + i, None, None, None, "某觀") for i in range(9)])
    con.executemany("INSERT INTO POSTED_TO_ADDR_DATA VALUES (?,?,?,?)", [(10 + i, 9004, 9, 202) for i in range(9)])
    con.commit()
    con.close()
    out = cbdb.tidy(db, SITELINKS)
    assert [p["id"] for p in out["people"] if p["wikidata"] == "Q36020"] == [3767]   # the record with map points wins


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
    su = data["people"][0]
    unnoted = {**data, "people": [dict(su, posts=su["posts"] + [["知禮部貢舉事", 202, 1086, None, None]])]}
    assert any("不在地点表里" in p for p in check_cbdb(unnoted))          # a posting without a point needs its note
    bare = {**data, "people": [dict(su, assoc=[[9001, "某甲", "友", 0, None]])]}
    assert any("交往记录" in p for p in check_cbdb(bare))


def test_sitelinks_file_keeps_the_best_linked_item(tmp_path):
    f = tmp_path / "sl.csv"
    f.write_text("p,id,sl\nhttp://www.wikidata.org/entity/Q1,0003767,3\nhttp://www.wikidata.org/entity/Q36020,0003767,55\n"
                 "http://www.wikidata.org/entity/Q9,bad,1\n", encoding="utf-8")
    assert cbdb.read_sitelinks(f) == {3767: ("Q36020", 55)}


# lenders(): rows are [name, first year, last year, admin type, x, y], as tidy() reads ADDR_CODES
def test_a_place_without_a_point_borrows_one_only_from_its_own_namesake():
    addr = {
        1: ["唐", 618, 907, "Chaodai", None, None], 2: ["宋", 960, 1279, "Chaodai", None, None],
        10: ["綿州", 618, 907, "Zhou", None, None],                # Tang, filed only under the dynasty: no parent to match
        11: ["綿州", 700, 1000, "Zhou", 104.73, 31.47],           # same name, years overlap: lends its point
        20: ["益州", 618, 755, "Zhou", None, None],
        21: ["益州", 960, 1279, "Zhou", 104.07, 30.67],           # same name, no years in common: no
        30: ["劍南道", 627, 907, "Dao", None, None], 31: ["劍南道", 627, 907, "Dao", None, None],
        32: ["昌明", None, None, "Xian", None, None],              # under 劍南道 (no point)
        33: ["昌明", None, None, "Xian", 104.85, 31.78],          # under another 劍南道 record: same parent name, lends
        34: ["昌明", None, None, "Xian", 110.0, 25.0],            # under 嶺南道: parent differs, not asked
        35: ["嶺南道", 627, 907, "Dao", None, None],
        40: ["安邑", 600, 900, "Xian", None, None],
        41: ["安邑", 600, 900, "Xian", 111.0, 35.0], 42: ["安邑", 700, 800, "Xian", 112.0, 35.0],   # namesakes 90 km apart
        50: ["青山", 600, 900, "Xian", None, None],
        51: ["青山", 600, 900, "Xian", 118.5, 31.6],              # the only namesake, but its point is suspect
        60: ["延綏鎮", 1368, 1643, "Zhen", None, None],           # no parent at all: nothing to tell namesakes apart
        61: ["延綏鎮", 1368, 1643, "Zhen", 111.05, 40.21],
        70: ["長樂", 600, 900, "Xian", None, None],               # three namesakes: each within 25 km of the first,
        71: ["長樂", 600, 900, "Xian", 119.30, 26.0],             # but the outer two 34 km apart
        72: ["長樂", 600, 900, "Xian", 119.47, 26.0], 73: ["長樂", 600, 900, "Xian", 119.13, 26.0],
    }
    parents = {10: {1}, 11: {1}, 20: {1}, 21: {2}, 32: {30}, 33: {31}, 34: {35}, 40: {1}, 41: {1}, 42: {1}, 50: {1}, 51: {1},
               61: {1}, 70: {1}, 71: {1}, 72: {1}, 73: {1}}
    lent = cbdb.lenders(addr, parents, bad={51: "far from its parent"})
    assert lent == {10: 11, 32: 33}
    # 益州: no namesake in its years; 安邑: the namesakes disagree by more than BORROW_KM; 青山: the lender is suspect;
    # 延綏鎮: no parent; 長樂: every two namesakes must agree, not only each with the first
    assert cbdb.km(addr[41][4:6], addr[42][4:6]) > cbdb.BORROW_KM
    assert max(cbdb.km(addr[71][4:6], addr[b][4:6]) for b in (72, 73)) <= cbdb.BORROW_KM < cbdb.km(addr[72][4:6], addr[73][4:6])


def test_a_borrowed_point_places_the_record_and_is_listed(tmp_path):
    db = tmp_path / "cbdb.db"
    make_db(db)
    con = sqlite3.connect(db)
    con.execute("INSERT INTO ADDR_CODES VALUES (300, '杭州', 1000, 1100, 'Zhou', NULL, NULL)")   # a namesake of 201,
    con.execute("INSERT INTO ADDR_CODES VALUES (2, '宋', 960, 1279, 'Chaodai', NULL, NULL)")     # filed only under the dynasty,
    con.execute("INSERT INTO ADDR_BELONGS_DATA VALUES (300, 2)")                                 # in years that overlap
    con.execute("INSERT INTO BIOG_ADDR_DATA VALUES (9001, 300, 3, 3, 1090, NULL, NULL, NULL, NULL)")
    con.commit()
    con.close()
    out = cbdb.tidy(db, SITELINKS)
    jia = next(p for p in out["people"] if p["id"] == 9001)
    assert [r[1] for r in jia["places"]] == [201, 3424, 300]          # 3424 has a point of its own (a suspect one)
    assert out["borrowed"] == {300: 201} and out["addresses"][300][4:6] == out["addresses"][201][4:6]
    data = {"release": {"date": "2025-10-10", "licence": "CC BY-NC-SA 4.0"}, **out}
    assert check_cbdb(data) == []


def test_a_borrowed_point_far_from_its_own_parent_is_suspect(tmp_path):
    db = tmp_path / "cbdb.db"
    make_db(db)
    con = sqlite3.connect(db)
    # a second 杭州 filed under 京東西路, whose other places lie 700 km north: it may borrow 201's point, then is suspect
    con.execute("INSERT INTO ADDR_CODES VALUES (301, '杭州', 1000, 1100, 'Zhou', NULL, NULL)")
    con.execute("INSERT INTO ADDR_CODES VALUES (99, '兩浙路', 960, 1126, 'Lu', NULL, NULL)")
    con.executemany("INSERT INTO ADDR_BELONGS_DATA VALUES (?,?)", [(301, 100), (201, 99)])
    con.execute("INSERT INTO ADDR_CODES VALUES (302, '杭州', 1000, 1100, 'Zhou', NULL, NULL)")
    con.execute("INSERT INTO ADDR_BELONGS_DATA VALUES (302, 99)")
    con.execute("INSERT INTO BIOG_ADDR_DATA VALUES (9001, 302, 3, 3, 1090, NULL, NULL, NULL, NULL)")
    con.commit()
    con.close()
    out = cbdb.tidy(db, SITELINKS)
    assert out["borrowed"] == {302: 201}                           # same parent name: borrowed, and near its parent's places
    assert out["addresses"][302][6] is None
    con = sqlite3.connect(db)
    con.execute("INSERT INTO BIOG_ADDR_DATA VALUES (9001, 301, 3, 4, 1095, NULL, NULL, NULL, NULL)")
    con.execute("INSERT INTO ADDR_BELONGS_DATA VALUES (301, 99)")    # 301 now also under 兩浙路, so it may borrow too
    con.commit()
    con.close()
    out = cbdb.tidy(db, SITELINKS)
    assert out["borrowed"][301] == 201 and "京東西路" in out["addresses"][301][6]   # but it sits far from 京東西路's places
