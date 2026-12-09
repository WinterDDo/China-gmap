#!/usr/bin/env python3
"""World preview (世界版小样): the life of a few world-famous people as points and lines, and nothing else.

Path 丙 of the end-state brainstorm (docs/plans/2026-12-05-endgame-brainstorm.md, parts 4 and 5): before any world map
with countries, try whether "where a person lived, and how old they were there" carries outside China. Rules, from the
owner and the CEO review (section 11):

  * people and places come from Wikidata (CC0): place of birth P19, residence P551, work location P937, place of death
    P20, place of burial P119, with the years written on each statement (start P580, end P582, point in time P585);
  * every stop links back to the statement it comes from; a year that Wikidata does not give stays empty, and a place
    with no year is listed apart and drawn without a line to it (no guessing the order);
  * a place that is a country, not a town, is left out: it has no point to draw;
  * the map draws land and sea only (Natural Earth, public domain): no country borders, no country names.

Three steps, standard library only, so the fetch can run on any computer that reaches Wikidata:

    python3 build_world.py fetch                  ask query.wikidata.org, write sources/world_wikidata.json (raw answer)
    python3 build_world.py land <ne_50m_land.geojson>   write data/world_land.json (thinned coastlines)
    python3 build_world.py build                  sources/world_wikidata.json -> data/world.json
"""
from __future__ import annotations

import json
import math
import os
import sys
import urllib.parse
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "sources", "world_wikidata.json")
OUT = os.path.join(HERE, "data", "world.json")
LAND = os.path.join(HERE, "data", "world_land.json")
ENDPOINT = "https://query.wikidata.org/sparql"
AGENT = "jiangshan-atlas-world-preview/1.0 (non-commercial map prototype; https://www.chinamap.app)"

# Candidates, fetched together; the page shows SHOW, the ones whose dated trail is richest (decided after the fetch).
# Each Q-id is checked against its English label at build time, so a wrong id stops the build instead of drawing
# someone else's life. Nobody whose life crosses China or its neighbours: this page draws no borders and wants no
# argument about coastlines either (CEO review, section 11).
PEOPLE = {
    "Q5582": "Vincent van Gogh",
    "Q254": "Wolfgang Amadeus Mozart",
    "Q937": "Albert Einstein",
    "Q1035": "Charles Darwin",
    "Q255": "Ludwig van Beethoven",
    "Q7186": "Marie Curie",
}
# Fetched 2026-12-07, dated stops on the line: van Gogh 26, Einstein 11, Curie 4, Darwin 4, Mozart 3, Beethoven 2.
# Curie over Darwin on the tie: her four are a real move (Warsaw, Paris, Sancellemoz); Darwin's are only his birth
# and death, and Wikidata gives Shrewsbury as a place of death beside Down House.
SHOW = ["Q5582", "Q937", "Q7186"]

KINDS = {"P19": "born", "P551": "lived", "P937": "worked", "P20": "died", "P119": "buried"}
COUNTRY = ["Q6256", "Q3624078", "Q7275"]     # country, sovereign state, state

STOPS_QUERY = """SELECT ?person ?prop ?st ?place ?en ?zh ?coord ?start ?startP ?end ?endP ?when ?whenP ?isCountry WHERE {
  VALUES ?person { %(people)s }
  VALUES (?prop ?p ?ps) { %(props)s }
  ?person ?p ?st . ?st ?ps ?place .
  ?st wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  OPTIONAL { ?st pqv:P580 [ wikibase:timeValue ?start; wikibase:timePrecision ?startP ] }
  OPTIONAL { ?st pqv:P582 [ wikibase:timeValue ?end; wikibase:timePrecision ?endP ] }
  OPTIONAL { ?st pqv:P585 [ wikibase:timeValue ?when; wikibase:timePrecision ?whenP ] }
  OPTIONAL { ?place wdt:P625 ?coord }
  %(place_labels)s
  BIND(EXISTS { VALUES ?c { %(countries)s } ?place wdt:P31 ?c } AS ?isCountry)
}"""

PEOPLE_QUERY = """SELECT ?person ?en ?zh ?descEn ?descZh ?born ?bornP ?died ?diedP ?enwiki ?zhwiki WHERE {
  VALUES ?person { %(people)s }
  %(person_labels)s
  OPTIONAL { ?person schema:description ?descEn FILTER(LANG(?descEn) = "en") }
  %(person_desc)s
  OPTIONAL { ?person p:P569/psv:P569 [ wikibase:timeValue ?born; wikibase:timePrecision ?bornP ] }
  OPTIONAL { ?person p:P570/psv:P570 [ wikibase:timeValue ?died; wikibase:timePrecision ?diedP ] }
  OPTIONAL { ?enwiki schema:about ?person; schema:isPartOf <https://en.wikipedia.org/> }
  OPTIONAL { ?zhwiki schema:about ?person; schema:isPartOf <https://zh.wikipedia.org/> }
}"""


# Wikidata now keeps many names only under "mul" (shared by all Latin-script languages: Marie Curie has no "en"
# label) and many Chinese names only under plain "zh" (van Gogh has no "zh-hans"). Ask for each language in order
# of preference and keep the first one there. A plain "zh" name may be in traditional characters; build() turns
# every Chinese name into simplified ones.
LABELS = {"en": ("en", "mul"), "zh": ("zh-hans", "zh-cn", "zh")}


def labels(var, keys=("en", "zh"), pred="rdfs:label", out=None):
    parts = []
    for key in keys:
        langs, name = LABELS[key], (out or {}).get(key, key)
        names = [f"?{name}{i}" for i in range(len(langs))]
        parts += [f'OPTIONAL {{ ?{var} {pred} {n} FILTER(LANG({n}) = "{lang}") }}' for n, lang in zip(names, langs)]
        parts.append(f"BIND(COALESCE({', '.join(names)}) AS ?{name})")
    return "\n  ".join(parts)


def queries():
    people = " ".join("wd:" + q for q in PEOPLE)
    props = " ".join(f'("{p}" p:{p} ps:{p})' for p in KINDS)
    countries = " ".join("wd:" + q for q in COUNTRY)
    return {"stops": STOPS_QUERY % {"people": people, "props": props, "countries": countries,
                                    "place_labels": labels("place")},
            "people": PEOPLE_QUERY % {"people": people, "person_labels": labels("person"),
                                      "person_desc": labels("person", ("zh",), "schema:description", {"zh": "descZh"})}}


def ask(sparql):
    req = urllib.request.Request(ENDPOINT, data=urllib.parse.urlencode({"query": sparql}).encode(),
                                 headers={"Accept": "application/sparql-results+json", "User-Agent": AGENT,
                                          "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def fetch():
    qs = queries()
    raw = {"endpoint": ENDPOINT, "fetched": date.today().isoformat(), "licence": "Wikidata, CC0 1.0",
           "queries": qs, "answers": {k: ask(v) for k, v in qs.items()}}
    os.makedirs(os.path.dirname(RAW), exist_ok=True)
    with open(RAW, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=1)
    print(f"wrote {RAW}: {sum(len(a['results']['bindings']) for a in raw['answers'].values())} rows")


# ------------------------------------------------------------------ build

def qid(uri):
    return uri.rsplit("/", 1)[-1]


def year(b, key):
    """The year of a time value, only when Wikidata gives it to the year or finer (precision 9 or more)."""
    if key not in b or int(b.get(key + "P", {}).get("value", 0)) < 9:
        return None
    v = b[key]["value"]
    sign = -1 if v.startswith("-") else 1
    return sign * int(v.lstrip("+-").split("-")[0])


def point(wkt):
    """'Point(4.8 52.3)' -> [lon, lat], rounded to about 100 m."""
    lon, lat = wkt[wkt.index("(") + 1:wkt.index(")")].split()
    return [round(float(lon), 3), round(float(lat), 3)]


ORDER = {"born": 0, "lived": 1, "worked": 1, "died": 2, "buried": 3}


def build_person(q, rows, info):
    """One person's stops. Dated stops in time order make the line; undated ones are kept apart."""
    stops = {}
    for b in rows:
        place = qid(b["place"]["value"])
        if b.get("isCountry", {}).get("value") == "true" or "coord" not in b:
            continue                                   # a country, or no coordinates: nothing to draw
        kind = KINDS[b["prop"]["value"]]
        st = qid(b["st"]["value"]).replace("-", "$", 1)   # statement id as Wikidata writes it in its own links
        key = (kind, place, st)
        s = stops.setdefault(key, {"kind": kind, "place": place, "en": b.get("en", {}).get("value") or None,
                                   "zh": b.get("zh", {}).get("value") or None, "at": point(b["coord"]["value"]),
                                   "from": None, "to": None, "src": f"https://www.wikidata.org/wiki/{q}#{st}"})
        s["from"] = s["from"] or year(b, "start") or year(b, "when")
        s["to"] = s["to"] or year(b, "end")
    born, died = info.get("born"), info.get("died")
    for s in stops.values():                          # the person's own birth and death years date those two stops
        if s["kind"] == "born" and s["from"] is None:
            s["from"] = born
        if s["kind"] == "died" and s["from"] is None:
            s["from"] = died
    dated = sorted((s for s in stops.values() if s["from"] is not None and s["kind"] != "buried"),
                   key=lambda s: (s["from"], ORDER[s["kind"]], s["to"] or s["from"]))
    burial = [s for s in stops.values() if s["kind"] == "buried"]
    undated = sorted((s for s in stops.values() if s["from"] is None and s["kind"] != "buried"),
                     key=lambda s: (ORDER[s["kind"]], s["en"] or ""))
    for s in dated:
        s["age"] = s["from"] - born if born is not None and s["kind"] != "born" else None
    return dated, undated, burial


def build(raw_path=RAW, out_path=OUT, show=None):
    raw = json.load(open(raw_path, encoding="utf-8"))
    show = show or SHOW
    from opencc import OpenCC  # opencc-python-reimplemented, as build_people.py
    simp = OpenCC("t2s").convert
    for b in raw["answers"]["people"]["results"]["bindings"] + raw["answers"]["stops"]["results"]["bindings"]:
        for k in ("zh", "descZh"):
            if k in b:
                b[k]["value"] = simp(b[k]["value"])
    info = {}
    for b in raw["answers"]["people"]["results"]["bindings"]:
        q = qid(b["person"]["value"])
        v = info.setdefault(q, {})
        for k in ("en", "zh", "descEn", "descZh", "enwiki", "zhwiki"):
            if k in b and not v.get(k):
                v[k] = b[k]["value"]
        for k in ("born", "died"):
            y = year(b, k)
            if y is not None:
                v.setdefault(k, y)
    rows = {}
    for b in raw["answers"]["stops"]["results"]["bindings"]:
        rows.setdefault(qid(b["person"]["value"]), []).append(b)
    people, report = [], []
    for q in show:
        v = info.get(q, {})
        if v.get("en") != PEOPLE[q]:
            raise SystemExit(f"{q} is {v.get('en')!r} on Wikidata, not {PEOPLE[q]!r}: check the id")
        dated, undated, burial = build_person(q, rows.get(q, []), v)
        report.append(f"{PEOPLE[q]}: {len(dated)} dated stops, {len(undated)} without a year, {len(burial)} burial")
        people.append({"id": q, "en": v["en"], "zh": v.get("zh"), "descEn": v.get("descEn"), "descZh": v.get("descZh"),
                       "born": v.get("born"), "died": v.get("died"), "src": f"https://www.wikidata.org/wiki/{q}",
                       "enwiki": v.get("enwiki"), "zhwiki": v.get("zhwiki"),
                       "stops": dated, "undated": undated, "burial": burial})
    out = {"about": "World preview: places from Wikidata statements (CC0), fetched " + raw["fetched"] +
                    "; every stop links to its statement. Years Wikidata does not give are left empty.",
           "fetched": raw["fetched"], "people": people}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("\n".join(report))
    return out


# ------------------------------------------------------------------ land

def thin(ring, tol):
    """Douglas-Peucker on a closed ring, in degrees."""
    if len(ring) < 8:
        return ring
    keep = [False] * len(ring)
    keep[0] = keep[-1] = True
    stack = [(0, len(ring) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = ring[a], ring[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-12
        best, at = 0.0, -1
        for i in range(a + 1, b):
            x, y = ring[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n if (dx or dy) else math.hypot(x - x1, y - y1)
            if d > best:
                best, at = d, i
        if best > tol and at > 0:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(ring, keep) if k]


def land(src, out_path=LAND, tol=0.03):
    g = json.load(open(src, encoding="utf-8"))
    rings = []
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            r = thin(poly[0], tol)                       # outer ring only: lakes are not drawn
            if len(r) >= 4:
                rings.append([v for x, y in r for v in (round(x, 2), round(y, 2))])
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"about": "Land, Natural Earth 1:50m (public domain), thinned. Coastlines only: no borders.",
                   "rings": rings}, f, separators=(",", ":"))
    print(f"wrote {out_path}: {len(rings)} rings, {os.path.getsize(out_path) // 1024} KB")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "fetch":
        fetch()
    elif cmd == "land" and len(sys.argv) > 2:
        land(sys.argv[2])
    elif cmd == "build":
        build()
    else:
        sys.exit(__doc__)
