"""Historical people and where they lived and served: China Biographical Database (CBDB), standalone release 2025-10-10.

Source: CBDB (Harvard University, Academia Sinica, Peking University), the SQLite build of its standalone release of
2025-10-10, as published on Hugging Face (dataset `cbdb/cbdb-sqlite`). The file is pinned to the commit that uploaded
it (9a967d68, 2025-10-10, then named `latest.7z`; since 2026-05-14 kept as `history/cbdb_20251010.7z`, same bytes:
sha256 9dad9b60…). At that commit the dataset card declared `license: cc-by-nc-sa-4.0`; that card is fetched too, as
the record of the licence the release was published under. CBDB's licence notice of 2026 (LICENSE.md in
cbdb-project/cbdb_sqlite, also fetched) keeps data published on or before the then-current standalone release, within
its data volume, under CC BY-NC-SA 4.0; later data falls under CBDB's own terms, so nothing newer is used here.
The owner chose this release on 2026-12-01 (docs/DECISIONS.md) rather than wait for a reply to the licence request.
Use: non-commercial display only, credited with the release date; derived data under CC BY-NC-SA 4.0.

Who is kept: CBDB has 649,533 people. The site shows the ones people have heard of, so only people that Wikidata links
to a CBDB person ID (property P497) and that have at least one Wikipedia article are kept, ranked by how many language
editions have one (`sitelinks`; Wikidata is CC0, fetched as wikidata_cbdb_sitelinks.csv, used for ranking only).
History only (governance rule): nobody born after 1900, dead after 1949 or active after 1949, and nobody without a
single known year (they cannot be placed in history; 溥仪's stub record is one). Where CBDB holds one person twice
and Wikidata links both records to the same item, the fuller record is kept.

Years: CBDB writes 0 for an unknown year; a year is kept only between -3000 and 1949, so 0 and typos such as 1974 for
1074 (密州 in 蘇軾's record) or 18961 become None. They are not guessed.

Places: CBDB gives each historical place a point (x_coord = longitude, y_coord = latitude). A few points are wrong, e.g.
the Song 徐州 (addr 11242) sits in Hebei and the Song 登州 (addr 11167) at 鄧州 in Henan, while their parents (京東西路,
京東東路) are right. A point is marked suspect when it lies far from the other places under the same parent
(more than max(3 × their median distance from their median point, 250 km); a parent whose places are spread over more
than 300 km is not used to judge), and so is every place of the same name at exactly the same point (the same error
copied to another period: the Tang 登州 sits where the Song one does). Same-named places of other periods are no proof: CBDB has a 徐州 under 保州 in
Hebei (addr 600151) at the very point given to the Song 徐州. Suspect points stay in the output with the reason; the
builder that files them under today's cities uses one only when a place of today with the same name lies close by.

Places without a point: 1,672 of the 52,953 place records of the kept people have none. Most are banners and regions,
but some are towns: 李白's birthplace, the Tang 綿州 (addr 406400), and his whole youth in Sichuan. Such a place borrows the point of a place with the same name
that has one and is not suspect, when they share a parent (by name, a dynasty itself not counting: 涇縣 under 宣州 takes
the point of the 涇縣 under 宣州 of 741–959), or, when its only parents are dynasties, when their years overlap (the Tang
綿州 of 618–742 takes the point of the 綿州 of 741–959; the Tang 益州 of 618–742 finds only the Liao 益州 of 908– in
Jilin and the Song one of 994– and stays without a point). A place with no parent at all borrows nothing. All the
places that qualify must lie within BORROW_KM of each other, or none is used, and a borrowed point then goes through
the same check for suspect points as any other. CBDB's own coding is followed, so a record filed under the wrong place stays wrong (李白's
「還憩江夏、岳陽」 is filed under the 岳陽 in 晉州, Shanxi); the builder lists such records as known wrong. Which place
lent its point is kept in `borrowed`. In the 2025-10-10 release 41 places used by kept people borrow a point; all
were checked by hand on 2026-12-03 against the place's parent and today's map, and all but that 岳陽 are right. One of
them, the 劍浦 of 948–959, then counts as suspect (filed under a 劍州 whose other places are in Sichuan).

Notes: CBDB writes the evidence for a place record (a line of a chronology, a poem's title) in c_notes, with the book in
c_source. They are kept with the record, for the life stories that quote them; so are the notes of postings and of ties
to other people (ASSOC_DATA: often a line of the other person's entry in 宋人傳記資料索引, such as 「適蘇軾謫惠 日與相倡和」).

Output (data/interim/cbdb.json):
    release      {date, sha256, commit, licence, card, notice}
    place_types  {code: CBDB's Chinese description}
    addresses    {addr_id: [name, first year, last year, admin type, lon, lat, suspect reason or None]}
    borrowed     {addr_id: addr_id of the same-named place whose point it uses}
    people       [{id, name, name_en, birth, death, index_year, dynasty, female, wikidata, sitelinks,
                   places: [[type code, addr_id, first year, last year, note]],   note = [book, pages, text] or None
                   elsewhere: [[type code, addr_id, first year, last year, place name, note]]   records whose place has
                              no point even after borrowing, kept only when they carry a note
                   posts:  [[office, addr_id, first year, last year, note]]   a posting whose place has no point is
                           kept only when it carries a note
                   assoc:  [[other person's id, their name, the tie in CBDB's words from this person's side,
                             first year, note]]}]   ties to other people that carry a note (this person's own row first,
                           else the other side's row with the tie turned around), once per person and note; CBDB's
                           -1 for an unknown year becomes None. A note's book is None when CBDB names none (text 0)
                 most-known first
    counts       {people_in_cbdb, kept, with_places, addresses, suspect}
"""

from __future__ import annotations

import csv
import math
import sqlite3
import statistics
from collections import defaultdict
from urllib.parse import quote

from ..core.source import Source, SourceInfo

COMMIT = "9a967d68db544966013ee9f43c512fc53ac40000"         # "Upload latest.7z", 2025-10-10
HF = "https://huggingface.co/datasets/cbdb/cbdb-sqlite"
RELEASE = "2025-10-10"
ARCHIVE = "cbdb_20251010.7z"
ARCHIVE_SHA256 = "9dad9b6015bf90ae19cc7efd7e498e79f86b9e5e5abf84723f9d8607c46358a5"
DB = "extract/latest.db"
CARD = "dataset_card_20251010.md"             # license: cc-by-nc-sa-4.0 at the upload commit
NOTICE = "LICENSE_2026.md"                    # CBDB's notice since the 2026-08-20 terms
WIKIDATA = "wikidata_cbdb_sitelinks.csv"
SPARQL = "SELECT ?p ?id ?sl WHERE { ?p wdt:P497 ?id; wikibase:sitelinks ?sl. FILTER(?sl >= 1) }"
LICENCE = "CC BY-NC-SA 4.0"

YEAR_MIN, YEAR_MAX = -3000, 1949
BORN_AFTER, DEAD_AFTER = 1900, 1949           # history only: nobody who could have held office after 1949
# place types kept (BIOG_ADDR_CODES); left out: -1/0 unknown, 11 clan migration route, 13 banner, 21 owns land there
PLACE_TYPES = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 17, 18, 19)
SUSPECT_KM, SPREAD_MAX_KM = 250, 300
BORROW_KM = 25


def year(v):
    return v if isinstance(v, int) and v != 0 and YEAR_MIN <= v <= YEAR_MAX else None


def km(a, b):
    (x1, y1), (x2, y2) = a, b
    return math.hypot((x1 - x2) * 111.32 * math.cos(math.radians((y1 + y2) / 2)), (y1 - y2) * 111.32)


def suspects(addr: dict, parents: dict) -> dict:
    """{addr_id: reason} for points far from their siblings (see the module notes)."""
    pt = {a: (r[4], r[5]) for a, r in addr.items() if r[4] and r[5]}
    kids = defaultdict(list)
    for a, ps in parents.items():
        for p in ps:
            kids[p].append(a)
    flagged = {}
    for a, here in pt.items():
        verdicts = []
        for p in parents.get(a, ()):
            sib = [pt[s] for s in kids[p] if s != a and s in pt]
            if len(sib) < 3:
                continue
            mid = (statistics.median(x for x, _ in sib), statistics.median(y for _, y in sib))
            spread = statistics.median(km(s, mid) for s in sib)
            if spread > SPREAD_MAX_KM:
                continue
            d = km(here, mid)
            verdicts.append((d > max(3 * spread, SUSPECT_KM), d, p))
        if verdicts and all(v[0] for v in verdicts):
            d, p = min((v[1], v[2]) for v in verdicts)
            parent = addr[p][0] if p in addr else p
            flagged[a] = f"离同属「{parent}」的其他地方约 {d:.0f} 公里"
    # the same name at the very same point is the same error copied to another period (the Tang 登州 shares the point
    # of the Song 登州, whose parent 京東東路 gives it away; the Tang parent 河南道 is too wide to tell)
    spot = lambda a: (addr[a][0], round(pt[a][0], 3), round(pt[a][1], 3))  # noqa: E731
    wrong = {spot(a): a for a in flagged}
    for a in pt:
        if a not in flagged and spot(a) in wrong:
            flagged[a] = f"与同名的地点 {wrong[spot(a)]} 坐标相同，同一处错误"
    return flagged


def lenders(addr: dict, parents: dict, bad: dict) -> dict:
    """{addr_id without a point: addr_id of the same-named place whose point it may use} (see the module notes)."""
    named = defaultdict(list)
    for a, r in addr.items():
        if r[4] and r[5] and a not in bad:
            named[r[0]].append(a)
    up = lambda a: {addr[p][0] for p in parents.get(a, ()) if p in addr and addr[p][3] != "Chaodai"}  # noqa: E731
    dynasty_only = lambda a: bool(parents.get(a)) and all(p in addr and addr[p][3] == "Chaodai" for p in parents[a])  # noqa: E731
    span = lambda a: (addr[a][1], addr[a][2])  # noqa: E731
    out = {}
    for a, r in sorted(addr.items()):
        if (r[4] and r[5]) or not named.get(r[0]):
            continue
        mine = up(a)
        if mine:
            ok = [b for b in named[r[0]] if mine & up(b)]
        elif dynasty_only(a):
            (f1, l1) = span(a)
            ok = [b for b in named[r[0]] if None not in (f1, l1, *span(b)) and f1 <= span(b)[1] and span(b)[0] <= l1]
        else:
            continue                      # no parent at all: nothing to tell one namesake from another
        if ok and all(km(addr[b][4:6], addr[c][4:6]) <= BORROW_KM for b in ok for c in ok):
            out[a] = min(ok)
    return out


def read_sitelinks(path) -> dict:
    """{CBDB person id: (Wikidata id, sitelinks)}, the best-linked item when several share an id."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                pid, sl, q = int(r["id"]), int(r["sl"]), r["p"].rsplit("/", 1)[-1]
            except (KeyError, ValueError):
                continue
            if pid not in out or sl > out[pid][1]:
                out[pid] = (q, sl)
    return out


def tidy(db_path, sitelinks: dict) -> dict:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    q = lambda s, *a: con.execute(s, a).fetchall()  # noqa: E731
    total = q("SELECT count(*) FROM BIOG_MAIN")[0][0]
    dyn = dict(q("SELECT c_dy, c_dynasty_chn FROM DYNASTIES"))
    addr = {a: [n, year(fy), year(ly), t, x or None, y or None]
            for a, n, fy, ly, t, x, y in q("SELECT c_addr_id, c_name_chn, c_firstyear, c_lastyear, c_admin_type, x_coord, y_coord FROM ADDR_CODES")}
    parents = defaultdict(set)
    for a, p in q("SELECT c_addr_id, c_belongs_to FROM ADDR_BELONGS_DATA"):
        parents[a].add(p)
    bad = suspects(addr, parents)
    lent = lenders(addr, parents, bad)
    for a, b in lent.items():
        addr[a][4:6] = addr[b][4:6]
    # a borrowed point is then checked like any other: far from the places under its own parent, it is suspect
    bad.update({a: why for a, why in suspects(addr, parents).items() if a in lent})
    books = dict(q("SELECT c_textid, c_title_chn FROM TEXT_CODES WHERE c_textid > 0"))  # 0 is 「未知」: no book

    people = {}
    for pid, name, name_en, iy, by, dy, d, fem, fl1, fl2 in q(
            "SELECT c_personid, c_name_chn, c_name, c_index_year, c_birthyear, c_deathyear, c_dy, c_female, "
            "c_fl_earliest_year, c_fl_latest_year FROM BIOG_MAIN"):
        if pid not in sitelinks:
            continue
        if not any(year(v) for v in (iy, by, dy, fl1, fl2)):
            continue                      # no year at all: cannot be placed in history (e.g. a stub record for 溥仪)
        if (by or 0) > BORN_AFTER or (dy or 0) > DEAD_AFTER or any(DEAD_AFTER < (v or 0) < 2100 for v in (fl1, fl2)) \
                or DEAD_AFTER + 60 < (iy or 0) < 2100:
            continue
        wd, sl = sitelinks[pid]
        people[pid] = {"id": pid, "name": name, "name_en": name_en or None, "birth": year(by), "death": year(dy),
                       "index_year": year(iy), "dynasty": dyn.get(d), "female": bool(fem), "wikidata": wd, "sitelinks": sl,
                       "places": [], "posts": [], "elsewhere": [], "assoc": []}
    located = lambda a: a in addr and addr[a][4] and addr[a][5]  # noqa: E731
    for pid, a, t, fy, ly, src, pages, note in q(
            "SELECT c_personid, c_addr_id, c_addr_type, c_firstyear, c_lastyear, c_source, c_pages, c_notes FROM BIOG_ADDR_DATA "
            "ORDER BY c_personid, c_sequence, rowid"):
        if pid not in people or t not in PLACE_TYPES:
            continue
        note = [books.get(src), pages or None, note.replace("\r\n", "\n").strip()] if note and note.strip() else None
        if located(a):
            people[pid]["places"].append([t, a, year(fy), year(ly), note])
        elif note:                        # no point anywhere: kept for its note, which a life story may quote
            people[pid]["elsewhere"].append([t, a, year(fy), year(ly), addr[a][0] if a in addr else None, note])
    noted = lambda src, pages, note: [books.get(src), pages or None, note.replace("\r\n", "\n").strip()] \
        if note and note.strip() else None  # noqa: E731
    for pid, office, a, fy, ly, src, pages, note in q(
            "SELECT o.c_personid, oc.c_office_chn, pa.c_addr_id, o.c_firstyear, o.c_lastyear, o.c_source, o.c_pages, o.c_notes "
            "FROM POSTED_TO_OFFICE_DATA o "
            "JOIN POSTED_TO_ADDR_DATA pa ON pa.c_posting_id = o.c_posting_id AND pa.c_office_id = o.c_office_id "
            "JOIN OFFICE_CODES oc ON oc.c_office_id = o.c_office_id ORDER BY o.c_personid, o.c_firstyear, o.c_sequence, o.rowid"):
        note = noted(src, pages, note)
        if pid in people and (located(a) or note):
            people[pid]["posts"].append([office, a, year(fy), year(ly), note])
    ties, pair = {}, {}
    for code, other_side, desc in q("SELECT c_assoc_code, c_assoc_pair, c_assoc_desc_chn FROM ASSOC_CODES"):
        ties[code], pair[code] = desc, other_side
    names = {}
    tied = set()
    rows = list(q(
        "SELECT c_assoc_code, c_personid, c_assoc_id, c_assoc_first_year, c_source, c_pages, c_notes FROM ASSOC_DATA "
        "WHERE c_notes IS NOT NULL AND trim(c_notes) != '' ORDER BY c_personid, c_sequence, rowid"))
    # CBDB files a tie on both people, each row worded from its own person's side (是Y的恩主 / 恩主是Y). A person's own
    # rows go first; the other person's row is used only for a note their own rows lack, with the code turned around.
    for mirrored in (False, True):
        for code, pid, other, fy, src, pages, note in rows:
            me, them = (other, pid) if mirrored else (pid, other)
            note_ = noted(src, pages, note)
            if me in people and them and them != me and (me, them, note_[2]) not in tied:
                tied.add((me, them, note_[2]))
                names.setdefault(them, None)
                label = ties.get(pair.get(code)) if mirrored else ties.get(code)
                people[me]["assoc"].append([them, None, label, year(fy) if (fy or 0) > 0 else None, note_])
    names.update(q("SELECT c_personid, c_name_chn FROM BIOG_MAIN WHERE c_personid IN (%s)" % ",".join(map(str, names)))
                 if names else [])
    for p in people.values():
        for r in p["assoc"]:
            r[1] = names.get(r[0])
    con.close()

    # CBDB sometimes holds one person twice; Wikidata links both to the same item. Keep the fuller record, counting
    # only records with a point on the map (postings kept just for their note do not make a record fuller).
    mapped = lambda p: len(p["places"]) + sum(1 for r in p["posts"] if located(r[1]))  # noqa: E731
    best = {}
    for p in people.values():
        w = best.get(p["wikidata"])
        if w is None or (mapped(p), -p["id"]) > (mapped(w), -w["id"]):
            best[p["wikidata"]] = p
    kept = sorted(best.values(), key=lambda p: (-p["sitelinks"], p["id"]))
    used = {r[1] for p in kept for r in p["places"] + p["posts"] if located(r[1])}
    return {
        "place_types": {t: n for t, n in dict(q_types(db_path)).items() if t in PLACE_TYPES},
        "addresses": {a: addr[a] + [bad.get(a)] for a in sorted(used)},
        "borrowed": {a: lent[a] for a in sorted(used) if a in lent},
        "people": kept,
        "counts": {"people_in_cbdb": total, "kept": len(kept), "with_places": sum(1 for p in kept if mapped(p)),
                   "addresses": len(used), "suspect": sum(1 for a in used if a in bad),
                   "borrowed": sum(1 for a in used if a in lent)},
    }


def q_types(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return con.execute("SELECT c_addr_type, c_addr_desc_chn FROM BIOG_ADDR_CODES").fetchall()
    finally:
        con.close()


class CBDB(Source):
    info = SourceInfo(
        id="cbdb",
        title="中国历代人物传记资料库（CBDB）单机版 2025-10-10：人物、籍贯、居住与任官的地点和年份",
        publisher="中国历代人物传记资料库（CBDB）：哈佛大学费正清中国研究中心、台湾中研院历史语言研究所、北京大学中国古代史研究中心",
        homepage="https://cbdb.hsites.harvard.edu/",
        license="CC BY-NC-SA 4.0（2025-10-10 发布时的许可；只作非商业展示，署名并注明版本）；排序用的维基数据为 CC0",
        description="CBDB 2025-10-10 单机版（SQLite）。只取在维基百科上至少有一种语言词条的历史人物（经维基数据的 CBDB 编号对应），"
        "取姓名、生卒、朝代、籍贯和居住地、葬地，以及任官的官名、地点和年份。地点用 CBDB 给的经纬度；离同一上级的其他地方太远的点"
        "标为可疑，不上图。只讲历史：1900 年以后出生或 1949 年以后去世的人不收。年份不详的留空。",
        used_for=["城市档案：和这座城有关的历史人物", "人物行迹线"],
    )

    def fetch(self, force: bool = False) -> None:
        self.download(f"{HF}/resolve/{COMMIT}/latest.7z", ARCHIVE, force=force, expect_binary=True)
        self.download(f"{HF}/raw/{COMMIT}/README.md", CARD, force=force)
        self.download("https://raw.githubusercontent.com/cbdb-project/cbdb_sqlite/master/LICENSE.md", NOTICE, force=force)
        self.download(f"https://query.wikidata.org/sparql?query={quote(SPARQL)}", WIKIDATA, force=force,
                      headers={"Accept": "text/csv", "User-Agent": "jiangshan-atlas-data/0.1 (non-commercial)"})

    def database(self):
        """The SQLite file, unpacked from the release archive on first use (py7zr; the archive is 7z)."""
        db = self.raw_dir / DB
        if not db.exists():
            import py7zr  # noqa: PLC0415
            with py7zr.SevenZipFile(self.raw_dir / ARCHIVE) as z:
                z.extractall(self.raw_dir / "extract")
        return db

    def process(self) -> dict:
        card = (self.raw_dir / CARD).read_text(encoding="utf-8")
        assert "license: cc-by-nc-sa-4.0" in card, "the release's dataset card no longer shows CC BY-NC-SA 4.0"
        out = tidy(self.database(), read_sitelinks(self.raw_dir / WIKIDATA))
        return {
            "vintage": f"CBDB 单机版 {RELEASE}",
            "release": {"date": RELEASE, "sha256": ARCHIVE_SHA256, "commit": COMMIT, "licence": LICENCE,
                        "card": f"{HF}/blob/{COMMIT}/README.md", "notice": "https://github.com/cbdb-project/cbdb_sqlite/blob/master/LICENSE.md"},
            **out,
            "_files": [ARCHIVE, CARD, NOTICE, WIKIDATA],
        }
