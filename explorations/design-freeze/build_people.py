"""Historical people for the city archive and their life lines, from CBDB (pipeline source `cbdb`, release 2025-10-10).

Input   data/interim/cbdb.json (python -m pipeline fetch cbdb && python -m pipeline process cbdb), and this folder's
        data/geo.json (prefecture shapes in the prototype's Albers frame), data/cities.json, data/cityview.json (counties).
Output  data/people.json
        source   release, licence and credit line (CBDB 2025-10-10, CC BY-NC-SA 4.0; ranking by Wikidata, CC0)
        kinds    the four ways a person is tied to a city: 籍 born or native, 居 lived, 官 held office, 葬 died or buried
        people   {CBDB id: [name, English name, birth, death, dynasty, Wikipedia language editions, Wikidata id,
                            line]}   line = [[city id, kind, first year, last year, place name then, office], ...]
                                     in the order of a life: native place first, then by year, death and burial last;
                                     only entries that fall in one of today's cities. A person with a life story
                                     (stories/) has the story's order instead, and each entry carries a 7th item,
                                     its page: {"l": [[来/在/去, 中文, English, [original words, ...], source]],
                                     "w": [when, in words] for a page without a year, "n": [note] about the place,
                                     "u": 1 when the year is not known at all (shown apart, after the life)}
        cities   {city id: {"n": people tied to the city, "by": {kind: count}, "top": [[CBDB id, kinds], ...]}}
                 the TOP best-known people first (most Wikipedia language editions)
        data/underfoot/<city id>.json, one per city (就在你脚下, loaded when a visitor opens the city's full list): every
                 kept person tied to the city, not only the best-known, in the order of history, never by fame
                 eras     [[中文, English], ...] the ages of history (ERAS_OF below), oldest first
                 rows     [[CBDB id, era index, kinds, year(, 1 when the tie rests only on a place that has a namesake
                          of the same years elsewhere: CBDB may have tied the person to the wrong one)], ...] by era, then year (the person's birth, else their first
                          year in this city, else their CBDB index year), then CBDB id; kinds as in people.json's top
                 people   {CBDB id: as in people.json}, for the rows' names and each life line

Steps   Each CBDB place has a point (longitude, latitude). It is projected with the prototype's Albers and filed under
        the prefecture of today whose shape holds it; points outside China's prefectures are left out, and so are
        places too large or not real enough to stand for one city (provinces, circuits, ministries, fief titles; see
        COARSE). A posting whose place is the subject of the office rather than its seat (a ministry's provincial
        bureau, a provincial examiner; see NOT_WHERE) is not filed under that place. Records found wrong in spot
        checks are listed in KNOWN_WRONG with the reason and left out, not corrected (a point wrong for the place
        itself, whoever went there, in WRONG_POINT). A point CBDB's
        own check marks suspect (far from the other places under the same parent; see pipeline/sources/cbdb.py) is
        used only when one of today's cities or counties with the same name (read in pinyin, so 鄭州 = 郑州) lies
        within 30 km, compared in simplified characters without the rank, today's and the old one (鄭州 = 郑州; the
        county-level city 定州市 = 定州; 登州 is not 邓州, the very mix-up behind the wrong Song 登州 point); otherwise it
        is left out. A stay that only repeats a posting (same city,
        same years) is dropped. Names are shown in simplified characters (OpenCC t2s). In an office CBDB writes the
        place as 某 (知某州軍州事); it is filled in with the posting's own place when that place ends the same way
        (密州: 知密州軍州事).

Stories  stories/<name>.json tells one person's life a page per CBDB record (a place or a posting), in the order of
        the life (see its "about"). Each sentence points at the words of the source it rests on, and they are checked
        here letter for letter against the note CBDB keeps with the record, with another of the person's records, or
        with their tie to another person ("with": that person's CBDB id; often a line from one of the two people's
        entries in 宋人傳記資料索引, cited as the tie): a quote that is not in the note, or shorter than four characters, stops the build. A sentence
        no such note supports may still be told, marked "wild": it shows as 来源可能不实 (source may be untrue) and may
        not carry a number or a year. So does a year the story gives unless one of the page's quotes writes it as a whole number (an
        era year such as 開元十三年, or the person's age that year such as 二十四歲, never 十一歲 read out of 六十一歲), and
        a year later than the one CBDB gives (CBDB's year is read at most as an upper limit; the sentences themselves
        are checked by a person, not here); a page with no year that sits in the life needs a quote saying
        when (a native place may open the life and a grave close it without one); and every record that lands on
        today's map must have exactly one page. The owner chose sourced stories on
        2026-12-03 and then allowed the unsourced ones, marked, the same day (docs/DECISIONS.md).

Eras     A person's age of history comes from CBDB's dynasty for them (DYNASTY_ERA); where CBDB gives none (未详) or
        a name that could be several states (吴, 周), from their year by ERA_YEARS. Neither known: 年代不详, last.

Usage   python3 build_people.py ../../data/interim/cbdb.json data
Data    China Biographical Database (CBDB), release 2025-10-10, CC BY-NC-SA 4.0. The derived file is offered under the
        same licence. Not for commercial use.
"""
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

from build_transport import point_in_rings, prefecture_index, projector

TOP = 30
# CBDB places too large or not real places to stand for a city: provinces and circuits (a posting "in 云南" can be a
# ministry bureau named after Yunnan in the capital, or the provincial exam held in Kunming), ministries, protectorates,
# military governors' and garrison regions, fief titles (天水郡公 is a title, not a home), banners, states
COARSE = {"Sheng", "Lu", "lu", "Region", "Bu", "Duhufu", "Jiedu", "Jiangjun", "Zhen", "Difang", "Qi", "Independent State",
          "Tribal Federation", "Daoxuanweisi", "Fengjun", "fengjun", "fengguo", "Haianhaishui", "", None}
CONFIRM_KM = 30
# 籍: native place, birthplace, second native place, household registration. Left out: 5 祖籍 and 7 本貫, the
# clan's seat (郡望) rather than the person's own home: every Tang 李 would otherwise be "from" 隴西 (today's Dingxi).
KIND = {1: "籍", 8: "籍", 14: "籍", 16: "籍", 2: "居", 3: "居", 4: "居", 6: "居", 12: "居", 15: "居",
        17: "居", 18: "居", 19: "居", 9: "葬", 10: "葬"}
ORDER = {"籍": 0, "居": 1, "官": 1, "葬": 2}
# postings whose recorded place names what the office deals with, not where it sat: the ministries' provincial bureaus
# (刑部雲南司主事 sat in the capital; CBDB files it under 雲南 county, in today's Dali) and the provincial examiners
# (鄉試考官 for Yunnan examined in Kunming, also filed under 雲南 county)
NOT_WHERE = re.compile(r"^[吏戶户禮礼兵刑工]部.{1,4}司|鄉試|乡试")
# CBDB records found wrong in spot checks, left out (not corrected): (CBDB person id, kind, place as CBDB writes it)
KNOWN_WRONG = {
    (30257, "籍", "洛陽"): "曹操：CBDB 记籍贯洛阳；通行说法是沛国谯县（今亳州），2026-12-01 抽查发现",
    (30261, "籍", "洛陽"): "曹丕：CBDB 记籍贯洛阳；生于谯县（今亳州），2026-12-01 抽查发现",
    (32540, "居", "岳陽"): "李白：乾元二年「還憩江夏、岳陽」，CBDB 记在晋州的岳阳县（今山西古县）；原文是遇赦后沿长江回程，"
                         "说的是湖南岳阳。2026-12-03 核对原文发现",
    (94556, "籍", "慶州"): "崔致远：CBDB 原文写「慶州/沙梁部/新羅」，是新罗的庆州（今韩国庆州），却连到了唐代的庆州（今甘肃庆阳）。"
                         "2026-12-03 发现",
    (3767, "居", "密州"): "苏轼：CBDB 记他住密州始于 1974 年，显系 1074 之误（年份超出范围，读成不详）；同期的知密州任官记录"
                        "（1074–1076）照常保留。2026-12-03 发现",
}
# CBDB points found wrong for the place itself (not just for one person), left out for everyone: {addr id: reason}
WRONG_POINT = {
    14688: "唐五代「山陰」（742–959）CBDB 坐标在今新疆阿勒泰（东经 88.3、北纬 47.0）；唯一用到它的是孙逖「山阴县尉」，"
           "史载孙逖任的是越州山阴尉（今绍兴）。2026-12-07 抽查发现",
    15511: "唐五代「鄧州」（619–959）CBDB 坐标在今四川阿坝（东经 104.2、北纬 33.3）；用到它的是唐代邓州刺史和籍贯邓州穰县的"
           "赵宗儒，唐邓州治穰县，在今河南邓州（南阳）。2026-12-07 抽查发现",
    11262: "宋代「濟州」（960–1126）CBDB 坐标在今济南（唐济州的位置）；宋济州治巨野，在今菏泽。2026-12-07 独立复查发现",
    17093: "元代「濟州」（1235–1367）坐标同上，在今济南；元济州治任城，在今济宁。2026-12-07 独立复查发现",
    6188: "明代萬州（1368–1643）属广东琼州府，在今海南万宁；CBDB 的坐标是重庆万州（唐、元的萬州）。2026-12-03 发现",
}
# CBDB places whose point may be right but to which CBDB ties the wrong people, left out for everyone: {addr id: reason}
MISLINKED = {
    16438: "唐五代「杜陵」县（741–959）在今广东阳江，但记在它名下的 13 人（韦庄、韦嗣立、杜淹……）都是京兆杜陵人，在今西安。"
           "2026-12-07 抽查发现",
    4808: "明代山西「山陰」县：记在它名下的人里有浙江山阴（今绍兴）的王鉴之、司马垔、祁熊佳，同期两个山阴分不清，"
          "这个点整个不用。2026-12-07 抽查发现",
    7499: "清代山西「山陰」县：记在它名下的人里有浙江山阴（今绍兴）的蔡元培、汤寿潜、平步青，同上。2026-12-07 抽查发现",
}
SAME_NAME_KM = 100   # a place with a namesake of the same years this far away: CBDB may have tied a person to the wrong one
SUFFIX = re.compile(r"(直隸州|直隸廳|都督府|布政司|府|州|縣|县|軍|军|路|廳|厅|衛|卫|監|监|鎮|镇|城|市|区|區|旗|盟)$")
OLD_RANK = re.compile(r"(府|州|軍|军|監|监|衛|卫|廳|厅)$")   # what may come off under a modern rank (not 城, 镇, 路)


# ages of history for the underfoot lists: broad enough that a city's list reads in a few steps, each one a span of
# years (start year, inclusive) for a person CBDB gives no clear dynasty
ERAS_OF = [["先秦", "Before Qin"], ["秦汉", "Qin and Han"], ["魏晋南北朝", "Wei, Jin, Northern and Southern"],
           ["隋唐五代", "Sui, Tang, Five Dynasties"], ["宋辽金", "Song, Liao, Jin"], ["元", "Yuan"], ["明", "Ming"],
           ["清", "Qing"], ["民国", "Republic"], ["年代不详", "Era unknown"]]
ERA_YEARS = [-3000, -221, 220, 581, 960, 1271, 1368, 1644, 1912]
# CBDB's dynasty (simplified) -> index into ERAS_OF; names that could be more than one state (吴, 周) are left to the year
DYNASTY_ERA = {
    **dict.fromkeys(["汉前", "春秋", "战国", "先秦"], 0),
    **dict.fromkeys(["赢秦", "秦", "秦汉", "西汉", "东汉", "新", "汉"], 1),
    **dict.fromkeys(["三国魏", "三国吴", "三国蜀", "西晋", "东晋", "晋", "南北朝", "宋(刘)", "南齐", "南梁", "陈", "北魏", "东魏",
                     "西魏", "北齐", "北周", "后赵", "前秦", "后秦", "前凉", "后凉", "西凉", "北凉", "南凉", "前燕", "后燕",
                     "南燕", "北燕", "西秦", "夏", "成汉", "前赵", "十六国", "东梁"], 2),
    **dict.fromkeys(["隋", "唐", "武周", "五代", "后梁", "后唐", "后晋", "后汉", "后周", "吴(杨)", "南唐", "吴越", "闽国",
                     "南汉", "南平", "前蜀", "后蜀", "楚(马)", "北汉", "十国"], 3),
    **dict.fromkeys(["宋", "北宋", "南宋", "辽", "金", "西夏", "伪齐"], 4),
    "元": 5, "北元": 5, "明": 6, "南明": 6, "清": 7, "中华民国": 8,
}


def era_of(dynasty, years):
    """The age of history: from CBDB's dynasty when it names one clearly, else from the first known year."""
    if dynasty in DYNASTY_ERA:
        return DYNASTY_ERA[dynasty]
    y = next((y for y in years if y is not None), None)
    if y is None:
        return len(ERAS_OF) - 1
    return max(i for i, start in enumerate(ERA_YEARS) if y >= start)


def namesakes(addresses, used=None):
    """Places that share their name with another place of overlapping years more than SAME_NAME_KM away (Ming 德化 in
    Jiujiang and in Quanzhou; Song 福州 and Liao 福州). The fear is a person of the well-known place tied to the obscure
    one (Jingzhao 杜陵 people tied to a 杜陵 county in Guangdong), so with `used` ({addr: records tied to it}) only the
    place with fewer records than its namesake is in doubt; with equal use, both."""
    named = defaultdict(list)
    for a, (name, fy, ly, admin, lon, lat, _s) in addresses.items():
        if lon is not None and fy is not None and ly is not None and admin not in COARSE \
                and int(a) not in WRONG_POINT and int(a) not in MISLINKED:      # a namesake already left out is no doubt
            named[name].append((a, fy, ly, lon, lat))
    out = set()
    for rows in named.values():
        for i, (a, fy, ly, lon, lat) in enumerate(rows):
            for b, gy, my, lon2, lat2 in rows[i + 1:]:
                d = math.hypot((lon - lon2) * 111 * math.cos(math.radians(lat)), (lat - lat2) * 111)
                if fy <= my and gy <= ly and d > SAME_NAME_KM:
                    ua, ub = (used or {}).get(a, 0), (used or {}).get(b, 0)
                    out |= {a} if used is not None and ua < ub else {b} if used is not None and ub < ua else {a, b}
    return out


def plausible(dynasty, y):
    """A birth or death year centuries before the person's own dynasty began is a slip (王廷榦 of the Ming, born in
    the year 1 by CBDB): it becomes unknown, not guessed."""
    era = DYNASTY_ERA.get(dynasty)
    return None if y is not None and era is not None and y < ERA_YEARS[era] - 300 else y


def in_life(p, y):
    """A record's year, or None when it falls outside the person's life (a posting 66 years after death): not guessed."""
    if y is None or (p["birth"] is not None and y < p["birth"]) or (p["death"] is not None and y > p["death"]):
        return None
    return y


def underfoot(people, ties, index_year, data_dir, doubt=frozenset()):
    """data/underfoot/<city id>.json: everyone tied to the city, by era and year, never by fame (see the docstring)."""
    folder = os.path.join(data_dir, "underfoot")
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):                    # a city that has lost all its people loses its file
        if f.endswith(".json"):
            os.remove(os.path.join(folder, f))
    sizes = []
    for cid, tied in ties.items():
        rows = []
        for pid, kinds in tied.items():
            p = people[pid]
            here = [e[2] if e[2] is not None else e[3] for e in p[7] if e[0] == cid]
            year = p[2] if p[2] is not None else min((y for y in here if y is not None), default=index_year.get(pid))
            rows.append([pid, era_of(p[4], [p[2], p[3], year]), "".join(sorted(kinds, key=ORDER.get)), year]
                        + ([1] if (pid, cid) in doubt else []))
        rows.sort(key=lambda r: (r[1], r[3] is None, r[3] or 0, r[0]))
        # a life story's pages stay in people.json (the page reads them from there); here only the line itself
        out = {"eras": ERAS_OF, "rows": rows, "people": {r[0]: people[r[0]][:7] + [[e[:6] + ([{"u": 1}] if len(e) > 6 and e[6].get("u") else [])
                                                                               for e in people[r[0]][7]]]
                                                         for r in rows}}
        path = os.path.join(folder, f"{cid}.json")
        json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        sizes.append(os.path.getsize(path))
    return sizes


STORIES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stories")
# era names with their first and last year, for checking a year a story reads out of its source
ERAS = {"開元": (713, 741), "天寶": (742, 756), "至德": (756, 758), "乾元": (758, 760), "上元": (760, 761), "寶應": (762, 763)}
STEPS = {"来", "在", "去"}          # why he came, what he did here, why he left
# what an unsourced ("wild") sentence may not say: a number, a length of time, an order or a year. Digits; a numeral
# before a unit of time or a count (三十多年, 两年后, 三个月, 百日, 一次), an ordinal (第一), 元年 and era years (元祐年间);
# in English, number words. A name with a numeral in it (三苏) is a name, not a count, and is not caught.
CN_NUMERAL = "〇零一二三四五六七八九十百千万萬两兩廿卅"
UNCHECKABLE = re.compile(
    rf"\d|[{CN_NUMERAL}]+[余餘多]?[个個]?[年歲岁载載月日天旬次回趟]|第[{CN_NUMERAL}]|元年|年间|年間"
    r"|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|hundred|"
    r"thousand|first|second|third|twice|dozens?|decades?)\b", re.I)


def cn_number(n):
    d = "〇一二三四五六七八九"
    if n < 10:
        return d[n]
    tens, ones = divmod(n, 10)
    return (d[tens] if tens > 1 else "") + "十" + (d[ones] if ones else "")


def year_words(y, birth):
    """The ways a source may write the year y: 開元十三年, 天寶三載, 寶應元年; or the age that year, 二十四歲, 年二十."""
    out = set()
    for era, (first, last) in ERAS.items():
        if first <= y <= last:
            n = "元" if y == first else cn_number(y - first + 1)
            out |= {f"{era}{n}年", f"{era}{n}載"}
    if birth and y >= birth:
        age = cn_number(y - birth + 1)
        out |= {f"{age}歲", f"年{age}"}
    return out


NUMERALS = "〇一二三四五六七八九十"
MIN_QUOTE = 4                       # a quote this short could be found almost anywhere; it proves nothing


def writes_year(words, frags):
    """Whether one of the quotes writes the year in one of these ways, as a whole number: 十一歲 is not read out of
    六十一歲, nor 年二十 out of 年二十五."""
    return any(re.search(f"(?<![{NUMERALS}]){re.escape(w)}(?![{NUMERALS}])", f) for w in words for f in frags)


def source_line(note, ref):
    """Where the words come from, for the reader: the book CBDB names, then the chapter the story points at."""
    book = (note[0] or "").split(":")[0]
    if not ref:
        return f"《{book}》" if book else ""
    return ref if not book or ref.startswith("《") or book in ref else f"《{book}》{ref}"


def story_line(p, story, expected, simp):
    """The life line of a person with a story: one entry per page, in the story's order, each carrying its page.
    expected = {(addr, type, first year): (city id, kind, place name)} for every record that lands on the map."""
    who = f"{story.get('name')}（{p['id']}）"
    notes = {}
    for t, a, fy, _ly, note in p["places"]:
        assert (a, t, fy) not in notes, f"{who}：记录 {(a, t, fy)} 重复，故事分不清是哪一条"
        notes[(a, t, fy)] = note
    for office, a, fy, _ly, note in p.get("posts", []):
        if note:
            assert (a, "官", fy, office) not in notes, f"{who}：任官记录 {(a, office, fy)} 重复，故事分不清是哪一条"
            notes[(a, "官", fy, office)] = note
    ties = defaultdict(list)                        # the notes of the person's ties to others, by the other person
    for other, oname, _tie, _fy, note in p.get("assoc", []):
        ties[other].append((oname, note))
    twice = set()                                   # records without a point that share a key: a quote could hit the wrong one
    for t, a, fy, _ly, _name, note in p.get("elsewhere", []):
        if (a, t, fy) in notes and notes[(a, t, fy)] != note:
            twice.add((a, t, fy))
        notes.setdefault((a, t, fy), note)
    last = {(a, t, fy): ly for t, a, fy, ly, _ in p["places"]}
    last.update({(a, "官", fy, office): ly for office, a, fy, ly, *_ in p.get("posts", [])})
    line, seen, prev, closed = [], set(), None, False
    for undated, page in [(False, pg) for pg in story["pages"]] + [(True, pg) for pg in story.get("undated", [])]:
        rec = tuple(page["rec"])
        where = f"{who} {rec}"
        assert rec in expected, f"{where}：这条记录不在地图上（没有坐标、没归到今天的城市，或列在 KNOWN_WRONG）"
        assert rec not in seen, f"{where}：一条记录只能有一页"
        seen.add(rec)
        cid, kind, name, office = expected[rec]
        said = []                                       # (words, record) the page quotes
        out = []
        for ln in page["lines"]:
            assert ln["k"] in STEPS and ln["zh"].strip() and ln["en"].strip(), f"{where}：每句要有 来/在/去、中文和英文"
            if ln.get("wild"):
                assert not any(ln.get(k) for k in ("q", "ref", "rec", "with")), f"{where}：标了来源可能不实，就不再引原文"
                assert not UNCHECKABLE.search(ln["zh"] + ln["en"]), f"{where}：来源可能不实的句子不写年份和数字：{ln['zh']}"
                out.append([ln["k"], ln["zh"], ln["en"], [], None])
                continue
            assert ln.get("q"), f"{where}：没有引文的句子要标 wild（来源可能不实）：{ln['zh']}"
            frags = ln["q"] if isinstance(ln["q"], list) else [ln["q"]]
            for f in frags:
                assert len(f) >= MIN_QUOTE, f"{where}：引文「{f}」太短，证明不了什么"
            if ln.get("with"):
                hits = [(oname, note) for oname, note in ties.get(ln["with"], [])
                        if all(f in note[2] for f in frags + ([ln["ref"]] if ln.get("ref") else []))]
                assert hits, f"{where}：「{'……'.join(frags)}」不在 CBDB 记的他和 {ln['with']} 的交往原文里"
                oname, note = hits[0]
                # CBDB files the note on the tie (often on both people), not on one entry: name the tie, not the entry
                cite = "·".join(filter(None, [source_line(note, ln.get("ref")),
                                              f"{p.get('name') or story.get('name')}與{oname or ln['with']}"]))
            else:
                src = tuple(ln.get("rec") or rec)
                note = notes.get(src)
                assert note, f"{where}：引的记录 {src} 没有原文"
                assert src not in twice, f"{where}：记录 {src} 有两条，分不清引的是哪一条"
                for f in frags + ([ln["ref"]] if ln.get("ref") else []):
                    assert f and f in note[2], f"{where}：「{f}」不在 CBDB 的原文里"
                cite = source_line(note, ln.get("ref"))
            said += frags
            out.append([ln["k"], ln["zh"], ln["en"], frags, cite])
        when = page.get("when")
        if when:
            src = tuple(when.get("rec") or rec)
            assert notes.get(src) and when["q"] in notes[src][2], f"{where}：时间的依据「{when['q']}」不在 CBDB 的原文里"
            assert len(when["q"]) >= MIN_QUOTE, f"{where}：时间的依据「{when['q']}」太短"
            said.append(when["q"])
        y = page.get("year")
        if y is not None:
            words = year_words(y, p["birth"])
            assert writes_year(words, said), f"{where}：{y} 年在本页引文里找不到（应写作 {sorted(words)} 之一）"
            assert rec[2] is None or y <= rec[2], f"{where}：CBDB 记的是 {rec[2]} 年，故事只能把它当上限，不能改晚到 {y} 年"
        y = y if y is not None else rec[2]
        if undated:
            assert y is None, f"{where}：有年份的记录要排进一生，不放在年份不详里"
        elif y is None and not (when and when.get("zh") and when.get("en")):
            # a native place needs no date to open a life, nor a grave to close it; anything else needs a when
            assert kind in ("籍", "葬"), f"{where}：没有年份的一页要写明什么时候（when）"
            assert kind == "葬" or prev is None, f"{where}：没有年份的籍贯只能排在一生的开头"
            closed = closed or kind == "葬"
        else:
            assert not closed, f"{where}：葬地之后不能再排别的一站"
            if y is not None:
                assert prev is None or y >= prev, f"{where}：{y} 年排在 {prev} 年之后，顺序不对"
                prev = y
        pg = {"l": out}
        if when and when.get("zh"):
            pg["w"] = [when["zh"], when["en"]]
        if page.get("note"):
            pg["n"] = [page["note"]["zh"], page["note"]["en"]]
        if undated:
            pg["u"] = 1
        line.append([cid, kind, y, last[rec], simp(name), simp(office) if office else None, pg])
    missing = set(expected) - seen
    assert not missing, f"{who}：这些记录在地图上却没有页：{sorted(missing, key=str)}"
    return line


def load_stories():
    out = {}
    for f in sorted(os.listdir(STORIES)) if os.path.isdir(STORIES) else []:
        if f.endswith(".json"):
            st = json.load(open(os.path.join(STORIES, f), encoding="utf-8"))
            out[st["person"]] = st
    return out


def to_simplified():
    from opencc import OpenCC  # opencc-python-reimplemented
    cc = OpenCC("t2s")
    return cc.convert


def stem(name, simp):
    """The name in simplified characters without its rank (府, 州, 县, …): 鄭州 → 郑, 登州 → 登. A second, old rank comes
    off only under today's 市/区/县/旗 (定州市 → 定州 → 定); 庆城县 stays 庆城 and 江城区 stays 江城."""
    s = simp(name)
    t = SUFFIX.sub("", s) or s
    if t != s and s[-1] in "市区县旗":
        t = OLD_RANK.sub("", t) or t
    return t


class Filer:
    """Which of today's cities a CBDB point falls in."""

    def __init__(self, data_dir, simp):
        self.simp = simp
        geo = json.load(open(os.path.join(data_dir, "geo.json"), encoding="utf-8"))
        self.cities = {c["id"]: c for c in json.load(open(os.path.join(data_dir, "cities.json"), encoding="utf-8"))}
        self.index = prefecture_index(geo, set(self.cities))
        self.proj = projector(geo["frame"])
        cv = json.load(open(os.path.join(data_dir, "cityview.json"), encoding="utf-8"))
        self.places = defaultdict(list)            # today's name, without its rank -> map points
        for c in self.cities.values():
            self.places[stem(c["n"], simp)].append((c["x"], c["y"]))
        for rows in cv["counties"].values():
            for r in rows:
                self.places[stem(r[1], simp)].append((r[3], r[4]))

    def city(self, lon, lat):
        x, y = self.proj(lon, lat)
        for cid, (x0, y0, x1, y1), rings in self.index:
            if x0 <= x <= x1 and y0 <= y <= y1 and point_in_rings(x, y, rings):
                return cid
        return None

    def confirmed(self, name, lon, lat):
        x, y = self.proj(lon, lat)
        return any(math.hypot(x - px, y - py) <= CONFIRM_KM for px, py in self.places.get(stem(name, self.simp), ()))


def office_at(office, place):
    """CBDB writes the place of an office as 某: 知某州軍州事 at 密州 is 知密州軍州事. Filled in only when the place ends the
    same way (州, 府, 軍, 縣, 監), so 知某府軍府事 at a place named 開封 stays as it is."""
    m = re.search(r"某([州府軍縣監])", office)
    return office.replace(m.group(0), place, 1) if m and place.endswith(m.group(1)) else office


def tidy_line(line):
    """One entry per (city, kind, years, office); a stay that only repeats a posting (same city, same years) goes;
    then the order of a life."""
    posted = {(e[0], e[2], e[3]) for e in line if e[1] == "官"}
    seen, uniq = set(), []
    for e in line:
        key = (e[0], e[1], e[2], e[3], e[5])
        if key not in seen and not (e[1] == "居" and (e[0], e[2], e[3]) in posted):
            seen.add(key)
            uniq.append(e)
    when = lambda e: e[2] if e[2] is not None else e[3]  # noqa: E731
    uniq.sort(key=lambda e: (ORDER[e[1]], when(e) is None, when(e) or 0))
    return uniq


def build(interim_path, data_dir):
    src = json.load(open(interim_path, encoding="utf-8"))
    cb = src["data"]
    simp = to_simplified()
    filer = Filer(data_dir, simp)
    stats = Counter()
    where = {}
    for a, row in cb["addresses"].items():
        name, _fy, _ly, admin, lon, lat, suspect = row
        if int(a) in WRONG_POINT or int(a) in MISLINKED:
            stats["point known wrong, left out"] += 1
            continue
        if admin in COARSE:
            stats["too coarse for a city"] += 1
            continue
        if suspect:
            if not filer.confirmed(name, lon, lat):
                stats["suspect left out"] += 1
                continue
            stats["suspect confirmed by a place of today"] += 1
        where[a] = filer.city(lon, lat)
        stats["outside today's cities" if where[a] is None else "filed"] += 1

    people, ties = {}, defaultdict(dict)
    used = Counter(str(r[1]) for p in cb["people"] for r in p["places"] + p["posts"])
    risky = namesakes(cb["addresses"], used)
    unsure, sure = set(), set()                     # (person, city) resting on a place with a namesake, or not
    stories = load_stories()
    for p in cb["people"]:
        dyn = simp(p["dynasty"] or "")
        if plausible(dyn, p["birth"]) != p["birth"] or plausible(dyn, p["death"]) != p["death"]:
            stats["birth or death year centuries before the dynasty, made unknown"] += 1
            p = {**p, "birth": plausible(dyn, p["birth"]), "death": plausible(dyn, p["death"]),
                 "index_year": plausible(dyn, p.get("index_year"))}
        line, expected = [], {}
        for t, a, fy, ly, *_ in p["places"]:
            k, cid = KIND.get(t), where.get(str(a))
            if (p["id"], k, cb["addresses"][str(a)][0]) in KNOWN_WRONG:
                stats["known wrong, left out"] += 1
                continue
            if k and cid:
                (unsure if str(a) in risky else sure).add((p["id"], cid))
                line.append([cid, k, in_life(p, fy), in_life(p, ly), simp(cb["addresses"][str(a)][0]), None])
                expected[(a, t, fy)] = (cid, k, cb["addresses"][str(a)][0], None)
        for office, a, fy, ly, *_ in p["posts"]:
            if NOT_WHERE.search(office):
                stats["posting named after its subject, not its seat"] += 1
                continue
            cid = where.get(str(a))
            if cid:
                (unsure if str(a) in risky else sure).add((p["id"], cid))
                name = cb["addresses"][str(a)][0]
                line.append([cid, "官", in_life(p, fy), in_life(p, ly), simp(name), simp(office_at(office, name))])
                expected[(a, "官", fy, office)] = (cid, "官", name, office_at(office, name))
        if not line:
            continue
        if p["id"] in stories:
            uniq = story_line(p, stories.pop(p["id"]), expected, simp)
            stats["life story pages"] += len(uniq)
        else:
            uniq = tidy_line(line)
        people[p["id"]] = [simp(p["name"]), p["name_en"], p["birth"], p["death"], simp(p["dynasty"] or "") or None,
                           p["sitelinks"], p["wikidata"], uniq]
        for e in uniq:
            ties[e[0]].setdefault(p["id"], set()).add(e[1])

    assert not stories, f"有故事的人不在 CBDB 的结果里：{sorted(stories)}"
    cities = {}
    for cid, tied in ties.items():
        ranked = sorted(tied, key=lambda pid: (-people[pid][5], pid))
        by = Counter(k for ks in tied.values() for k in ks)
        cities[cid] = {"n": len(tied), "by": dict(by), "top": [[pid, "".join(sorted(tied[pid], key=ORDER.get))] for pid in ranked[:TOP]]}
    shown = {pid for c in cities.values() for pid, _ in c["top"]}
    doubt = unsure - sure
    sizes = underfoot(people, ties, {p["id"]: plausible(simp(p["dynasty"] or ""), p.get("index_year")) for p in cb["people"]},
                      data_dir, doubt)
    print(f"underfoot: {len(doubt)} ties rest only on a place with a namesake; {len(sizes)} cities, largest {max(sizes) / 1e6:.2f} MB, all {sum(sizes) / 1e6:.1f} MB")
    out = {
        "source": {"name": "中国历代人物传记资料库（CBDB）", "release": cb["release"]["date"], "licence": cb["release"]["licence"],
                   "credit": f"中国历代人物传记资料库（CBDB），{cb['release']['date']} 版，CC BY-NC-SA 4.0；本站据其整理，非商业使用",
                   "ranking": "按维基百科的语言版本数排序（维基数据，CC0）", "homepage": "https://cbdb.hsites.harvard.edu/"},
        "kinds": {"籍": "籍贯、出生", "居": "住过", "官": "做过官", "葬": "去世、安葬"},
        "people": {pid: people[pid] for pid in sorted(shown, key=lambda q: (-people[q][5], q))},
        "cities": dict(sorted(cities.items())),
    }
    path = os.path.join(data_dir, "people.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(dict(stats), f"people with a city: {len(people)}, shown: {len(shown)}, cities: {len(cities)}, {os.path.getsize(path) / 1e6:.2f} MB")
    return out


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
