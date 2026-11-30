"""5A 级旅游景区, as the Ministry of Culture and Tourism lists them: sources/a5_mct.tsv

Until 2026-11-30 the 5A mark on a card came from Wikidata, which knows about 230 of the 358 areas and names them its
own way (鸣沙山 for 鸣沙山月牙泉景区). The ministry keeps the list itself, on a public page of its site:

    https://www.mct.gov.cn/tourism/#/list   (旅游景区 › 5A级旅游景区: 景区名称, 地区, A级, 评定年份; 358 rows)

It was read in a browser on 2026-11-30, page by page as anyone reads it (18 pages of 20), into a plain table of
page <tab> name <tab> province <tab> grade <tab> year of rating. The areas a notice put up for comment (公示) are not
on it until the ministry confirms them, so the list is the confirmed set as of that day.

A row names its area with the prefecture in front (伊春市林海奇石景区), which is how it is filed under a city: the
name begins with the full name of exactly one prefecture of its province, or with its short name and 州/地区/市
(延边州…). A municipality's rows are the municipality's. Rows that name two prefectures or a county-level city
are filed by hand in FILE, each with its reason; the rest file nowhere (神农架林区 and Hainan's counties are not
among the 338 cities, nor is 兵团's 阿拉尔市; 青海湖 and 沂蒙山 lie across two prefectures and the list does not say
which) and reach a card only through a reader's pair in sources/a5_pairs.tsv (沂蒙山 to 临沂, where its point is;
青海湖 to none, so the lake loses Wikidata's 5A mark).

On a card an area is named as the list names it, less the prefecture and county in front (林海奇石景区), unless the
place it is paired with already carries an official name from another list (a World Heritage entry, a protected
site named from the State Council's lists): one place, one line, the stronger name. build_pride.py does the pairing.

Usage   python3 build_a5.py <the table read off the page> data
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "a5_mct.tsv")
PAIRS = os.path.join(HERE, "sources", "a5_pairs.tsv")
TOTAL = 358     # rows on the page on 2026-11-30 (共 358 条)
FILE = {  # rows the prefix rule cannot file, and where the row's own words put them
    "黄河壶口瀑布旅游区(陕西省延安市·山西省临汾市)": ["延安", "临汾"],     # the row names both
    "福建土楼（永定•南靖）旅游景区": ["龙岩", "漳州"],                   # 永定区 is 龙岩's, 南靖县 漳州's
    "腾冲市和顺古镇景区": ["保山"],                                      # 腾冲市 is a county-level city of 保山
    "兵团十师185团白沙湖景区（阿勒泰地区）": ["阿勒泰"],                   # the row names 阿勒泰地区 itself
}
# what a name is stripped of to compare it with another: brackets, joiners, and the generic word for a scenic area
SUFFIX = re.compile(r"(风景名胜旅游区|风景名胜区|风景旅游区|旅游风景区|生态旅游区|文化旅游区|文化生态旅游区|旅游景区|风景区|旅游区|景区|游览区|旅游度假区|文物景区|公园)$")


def core(name):
    """林海奇石景区 -> 林海奇石; 苏州园林（拙政园－留园－虎丘） -> 苏州园林; 天坛公园 -> 天坛"""
    s = re.sub(r"[（(][^（）()]*[）)]", "", name)
    s = re.sub(r"[\s•·・－—\-–、，,“”\"]", "", s)
    return SUFFIX.sub("", s)


def build(raw, out_dir):
    cities = json.load(open(os.path.join(out_dir, "cities.json"), encoding="utf-8"))
    names = json.load(open(os.path.join(HERE, "..", "..", "pipeline", "reference", "names.json"), encoding="utf-8"))
    provs = {v["zh_full"]: k[:2] for k, v in names.items() if v.get("level") == "province"}
    by_prov = defaultdict(list)
    for c in cities:
        by_prov[c["prov"]].append(c)
    rows = [line.rstrip("\n").split("\t") for line in open(raw, encoding="utf-8") if line.strip()]
    assert len(rows) == TOTAL and len({r[1] for r in rows}) == TOTAL, (len(rows), "rows; the page said 358")
    assert all(r[3] == "5A" for r in rows)
    out, filed = [], Counter()
    for _, name, prov, _, year in rows:
        if name in FILE:
            got = FILE[name]
        else:
            pcs = by_prov.get(provs.get(prov), [])
            body = name[len(prov):] if name.startswith(prov) else name     # 湖北省武汉市东湖景区
            heads = lambda c: [c["full"], c["n"] + "州", c["n"] + "地区", c["n"] + "市"]
            hit = {c["n"] for c in pcs if any(body.startswith(h) for h in heads(c))}
            got = [pcs[0]["n"]] if len(pcs) == 1 else sorted(hit) if len(hit) == 1 else []
        filed[bool(got)] += 1
        out.append("\t".join([name, prov, year, "、".join(got)]))
    head = ["# 5A 级旅游景区，按文化和旅游部官网名录原文（https://www.mct.gov.cn/tourism/#/list ，2026-11-30 在浏览器里逐页读，共 358 条）。build_a5.py 生成，不要手改。",
            "# 景区名称 <tab> 地区 <tab> 评定年份 <tab> 归到的地级市（按名称开头的市名；两座城用「、」；归不了的留空）"]
    open(SRC, "w", encoding="utf-8").write("\n".join(head + out) + "\n")
    print(f"rows: {len(out)}; filed under a city: {filed[True]}; nowhere: {filed[False]}")


def listed():
    """sources/a5_mct.tsv as rows: name, province, year, [cities]"""
    rows = []
    for line in open(SRC, encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            r = line.rstrip("\n").split("\t")
            rows.append([r[0], r[1], r[2], [c for c in r[3].split("、") if c]])
    return rows


def shown(name, city, counties=()):
    """The row's name less what files it: 九江市庐山市庐山风景名胜区 -> 庐山风景名胜区, 宁德市（白水洋•鸳鸯溪）旅游景区 ->
    白水洋•鸳鸯溪旅游景区, 黄河壶口瀑布旅游区(陕西省延安市·山西省临汾市) -> 黄河壶口瀑布旅游区."""
    s = re.sub(r"^[一-鿿]{2,8}?(省|自治区)", "", name) if re.match(r"^[一-鿿]{2,8}?(省|自治区)[一-鿿]{2,}(市|州)", name) else name
    for h in sorted([city["full"], city["n"] + "州", city["n"] + "地区", city["n"] + "市"], key=len, reverse=True):
        if s.startswith(h) and len(s) > len(h) + 1:
            s = s[len(h):]
            break
    # a county in front, also under the name it had when the row was written (黔西县, 黔西市 since 2021)
    heads = {h for k in counties for c in [re.sub(r"(自治县|县|区|市|旗)$", "", k)] if len(c) >= 2 for h in (k, c + "县", c + "市", c + "区")}
    for k in sorted(heads, key=len, reverse=True):
        if s.startswith(k) and len(s) > len(k) + 1:
            s = s[len(k):]
            break
    s = re.sub(r"^兵团[^团]{1,8}团(?=[\u4e00-\u9fff]{2})", "", s)        # 兵团十师185团白沙湖景区: the 兵团 regiment that runs it
    s = re.sub(r"[(（][^()（）]*(省|市|地区|州)[^()（）]*[)）]$", "", s)    # the places a row names in brackets at its end
    m = re.fullmatch(r"（([^（）]+)）(.+)", s)                            # a name that is all brackets once the city is gone
    return m.group(1) + m.group(2) if m else s


def read_pairs():
    """sources/a5_pairs.tsv: (listed name, city) -> [(point, the point's name)]; a point is a Wikidata id or UNESCO:<name>"""
    pairs = defaultdict(list)
    if not os.path.exists(PAIRS):
        return pairs
    for line in open(PAIRS, encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            name, city, point, label, why = line.rstrip("\n").split("\t")
            assert why, f"a5_pairs.tsv: {name} has no reason"
            pairs[(name, city)].append((point, label))
    return pairs


def attach(found, own, cities, counties):
    """Put the list's 5A mark on the places it names, in place.

    found: {city id: {Wikidata id: entry}} from build_pride.py; own: {city id: [World Heritage entries]}.
    An entry that a listed area pairs with gets "a5" among its kinds and the listed row in "a5src"; one that is a 5A
    area only by Wikidata loses the mark (and goes, if that was all it was). A listed area that pairs with nothing on
    the map comes back as an entry without a pin, so the card can still name it: {city id: [entries]}.

    Pairs: by a reader (sources/a5_pairs.tsv), else automatically within the city when the names agree once the
    generic words are gone (天坛公园 and 天坛), or, for a place Wikidata itself calls a 5A area, when one name holds the
    other (鸣沙山 in 鸣沙山月牙泉景区) and no other listed area of the city fits."""
    rows, pairs = listed(), read_pairs()
    by_name = {c["n"]: cid for cid, c in cities.items()}
    entries = lambda cid: [("UNESCO:" + e["name"], e) for e in own.get(cid, [])] + list(found.get(cid, {}).items())
    taken = set()       # places a reader paired: no automatic pair may take them for another area
    for (name, city), pts in pairs.items():
        assert any(r[0] == name for r in rows), f"a5_pairs.tsv: {name} is not on the list"
        cid = by_name[city]
        for point, label in pts:
            e = dict(entries(cid)).get(point)
            assert e is not None and label in (e["name"], e.get("label")), f"a5_pairs.tsv: {city} has no {point} called {label}"
            taken.add((cid, point))
    want = []           # (city id, listed name, the card's name, record, [places])
    for name, prov, year, filed in rows:
        record = f"文化和旅游部 5A级旅游景区名录｜{year}评定｜{name}"
        for city in sorted(set(filed) | {c for (n, c) in pairs if n == name}):
            cid = by_name[city]
            look = shown(name, cities[cid], counties.get(cid, ()))
            got = [k for k, _ in pairs.get((name, city), [])]
            if not got:
                c = core(look)
                same = [k for k, e in entries(cid) if len(c) >= 2 and c in (core(e["name"]), core(e.get("label", "")))]
                held = [k for k, e in found.get(cid, {}).items() if "a5" in e["kinds"] and len(c) >= 2
                        and any(len(x) >= 2 and (x in c or c in x) for x in (core(e["name"]), core(e.get("label", ""))))]
                got = [k for k in (same or held) if (cid, k) not in taken]
            want.append((cid, name, look, record, got))
    # one place, one listed area: a place two areas both reach automatically is a reader's question, not a guess
    claims = Counter((cid, k) for cid, _, _, _, got in want for k in got)
    twice = sorted(f"{cities[cid]['n']} {k}" for (cid, k), n in claims.items() if n > 1)
    assert not twice, f"places two listed areas pair with (settle in a5_pairs.tsv): {twice}"
    hits, unpinned = {}, defaultdict(list)
    for cid, name, look, record, got in want:
        for k in got:
            hits[(cid, k)] = (record, look)
        if not got:
            unpinned[cid].append({"name": look, "en": "", "kinds": ["a5"], "links": 0, "x": None, "y": None,
                                  "q": "MCT:" + name, "mct": True, "named5": True, "a5src": [record]})
    lost = 0
    for cid in set(found) | set(own):
        for k, e in entries(cid):
            if (cid, k) in hits:
                record, look = hits[(cid, k)]
                if "a5" not in e["kinds"]:
                    e["kinds"].append("a5")
                e["a5src"] = [record]
                if "whs" not in e["kinds"] and not e.get("src"):
                    e["label"], e["name"], e["named5"] = e.get("label", e["name"]), look, True
            elif "a5" in e["kinds"]:
                e["kinds"].remove("a5")
                lost += 1
        for k in [k for k, e in found.get(cid, {}).items() if not e["kinds"]]:
            del found[cid][k]
    print(f"5A: {len(rows)} listed; paired with a place on the map: {len(hits)}; named without a pin: {sum(map(len, unpinned.values()))}; "
          f"Wikidata 5A marks with no row filed in their city, dropped: {lost}; rows on no card: {[r[0] for r in rows if not r[3] and not any(n == r[0] for n, _ in pairs)]}")
    return unpinned


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
