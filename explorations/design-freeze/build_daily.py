"""今日古人 (5.27, made a browse card 2026-12-09): the small file the first screen needs to show one figure a day without
loading the whole people file (1.3 MB).

Input   data/people.json (build_people.py), data/cities.json
Output  data/daily.json
        rule   the pool rule in words
        pool   [[CBDB id, 中文名, English name, dynasty, birth, death, [city id, ...] the dated stops of the life in order
                 (one city may come back), [city id, place name then] where born or null], ...]
               the order the days take them in: the 30 best known first (shuffled with a fixed seed), then the rest

Pool    Tang to Qing; a Wikipedia in 12 or more languages; 3 or more different cities with a year; and a dynasty with
        at least 4 such people, so the puzzle's three other names can always come from the same dynasty.
        The page picks day n's figure as pool[(n - 1) % len]; the puzzle in 猜城 takes the one half a pool further on,
        so the card never gives the puzzle away.

    python3 build_daily.py
"""
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DYN = ["唐", "宋", "元", "明", "清"]
MIN_LANGS, MIN_CITIES, MIN_PER_DYN, FAMOUS_FIRST, SEED = 12, 3, 4, 30, 20261201


def stops(line, known):
    """The page's lifeStops: consecutive entries in one city are one stop; undated ones ("u") are kept apart."""
    out = []
    for e in line:
        u = bool(len(e) > 6 and e[6] and e[6].get("u"))
        if out and out[-1][0] == e[0] and out[-1][1] == u:
            continue
        out.append((e[0], u))
    return [cid for cid, u in out if cid in known and not u]


def build(people, cities):
    known = {c["id"] for c in cities}
    names = {c["id"]: c["n"] for c in cities}
    ok = []
    for pid, p in people["people"].items():
        if p[4] not in DYN or (p[5] or 0) < MIN_LANGS:
            continue
        st = stops(p[7], known)
        if len(set(st)) < MIN_CITIES:
            continue
        born = next(([e[0], e[4] if e[4] and e[4] != names[e[0]] else None] for e in p[7] if e[1] == "籍" and e[0] in known), None)
        ok.append([pid, p[0], re.sub(r"\s*\(\d+\)$", "", p[1] or ""), p[4], p[2], p[3], st, born, p[5]])
    per = {}
    for r in ok:
        per[r[3]] = per.get(r[3], 0) + 1
    ok = [r for r in ok if per[r[3]] >= MIN_PER_DYN]
    ok.sort(key=lambda r: (-r[8], int(r[0])))
    rnd = random.Random(SEED)
    head, tail = ok[:FAMOUS_FIRST], ok[FAMOUS_FIRST:]
    rnd.shuffle(head)
    rnd.shuffle(tail)
    return {"source": people["source"]["credit"],
            "rule": f"CBDB 唐至清；维基百科 {MIN_LANGS} 种语言以上；{MIN_CITIES} 座以上带年份的城；同朝代至少 {MIN_PER_DYN} 人；前 {FAMOUS_FIRST} 天是最有名的 {FAMOUS_FIRST} 位",
            "pool": [r[:8] for r in head + tail]}


def main():
    people = json.load(open(os.path.join(HERE, "data", "people.json"), encoding="utf-8"))
    cities = json.load(open(os.path.join(HERE, "data", "cities.json"), encoding="utf-8"))
    out = build(people, cities)
    with open(os.path.join(HERE, "data", "daily.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"data/daily.json: {len(out['pool'])} figures", file=sys.stderr)


if __name__ == "__main__":
    main()
