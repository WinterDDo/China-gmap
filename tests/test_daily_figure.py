"""今日古人 (5.27; a browse card since 2026-12-09): the page's own code (cut out of index.html) runs against the real
data/daily.json, so the day boundary, the card and the puzzle are checked here, not in a copy of them."""
import json
import re
import shutil
import subprocess

import pytest

from conftest import ROOT

DF = ROOT / "explorations" / "design-freeze"
PAGE = (DF / "index.html").read_text(encoding="utf-8")


def cut(start, end):
    i = PAGE.index(start)
    return PAGE[i:PAGE.index(end, i)]


def one_line(prefix):
    return next(l for l in PAGE.splitlines() if l.startswith(prefix))


JS = "\n".join([one_line("function rng("), one_line("const bjNow"), one_line("function dailySeed()"),
                cut("/* ---------- 5.27 · 今日古人", "const gqLab")])

RUN = r"""
const fs = require("fs"), dir = process.argv[1];
const CITIES = JSON.parse(fs.readFileSync(dir + "/data/cities.json", "utf8")), BYID = new Map(CITIES.map(c => [c.id, c]));
const EN = () => false, ZH = (a, b) => a, snd = () => {}, dayResSave = () => {};
%s
const out = [], real = Date.now;
const d = JSON.parse(fs.readFileSync(dir + "/data/daily.json", "utf8")); GF.daily = { ...d, by: new Map(d.pool.map(r => [r[0], r])) };
for (const t of JSON.parse(process.argv[2])) { Date.now = () => t; GF.n = 0; gfToday();
  out.push({ t, n: gfDay(), seed: dailySeed(), ans: GF.ans, opts: GF.opts, dyn: GF.opts.map(id => gfRow(id)[3]), card: gfCardRow()[0],
             stops: gfCities(gfRow(GF.ans)).length, pool: d.pool.length }); }
process.stdout.write(JSON.stringify(out));
"""


def days(instants, tz="Asia/Shanghai"):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    r = subprocess.run(["node", "-e", RUN % JS, str(DF), json.dumps(instants)], capture_output=True, text=True,
                       env={"TZ": tz, "PATH": __import__("os").environ["PATH"]})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DAY = 86400000
T0 = 1796486400000            # 2026-12-05T16:00:00Z = 2026-12-06 00:00 in Beijing
BETA = 1796054400000          # 2026-11-30T16:00:00Z = 2026-12-01 00:00 in Beijing


def test_everyone_on_earth_gets_the_same_puzzle_at_the_same_moment():
    ts = [T0 + 3600000 * h for h in range(0, 24, 5)]
    a, b = days(ts, "Asia/Shanghai"), days(ts, "America/Los_Angeles")
    assert [(x["ans"], x["opts"], x["seed"]) for x in a] == [(x["ans"], x["opts"], x["seed"]) for x in b]


def test_the_day_turns_at_beijing_midnight():
    before, after = days([T0 - 60000, T0 + 60000])
    assert after["n"] == before["n"] + 1 and after["seed"] != before["seed"]


def test_puzzle_numbers_count_from_the_public_beta():
    eve, first, sixth = days([BETA - 60000, BETA + 60000, T0 - 60000])
    assert (eve["n"], first["n"], sixth["n"]) == (0, 1, 5)


def test_a_figure_does_not_come_back_until_the_pool_is_used_up_and_the_choices_are_fair():
    run = days([T0 + DAY * k for k in range(120)])
    pool = run[0]["pool"]
    assert pool >= 60, "fewer than two months of figures"
    for key in ("ans", "card"):
        seen = [d[key] for d in run[:pool]]
        assert len(seen) == len(set(seen))
    for d in run:
        assert d["card"] != d["ans"], f"day {d['n']}: the map's card gives the puzzle away"
        assert len(set(d["opts"])) == 4 and d["ans"] in d["opts"]
        assert len(set(d["dyn"])) == 1, f"a choice from another dynasty gives day {d['n']} away: {d['dyn']}"
        assert d["stops"] >= 3


def test_the_daily_file_is_what_build_daily_makes_from_the_people_file():
    import sys
    sys.path.insert(0, str(DF))
    import build_daily
    people = json.loads((DF / "data" / "people.json").read_text(encoding="utf-8"))
    cities = json.loads((DF / "data" / "cities.json").read_text(encoding="utf-8"))
    assert json.loads((DF / "data" / "daily.json").read_text(encoding="utf-8")) == build_daily.build(people, cities), \
        "people.json changed: run python3 explorations/design-freeze/build_daily.py"
