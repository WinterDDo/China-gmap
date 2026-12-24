"""Our own visit counts (2026-12-05, docs/plans/2026-12-05-own-analytics.md): the server keeps only what the about page
says, drops anything else whole, and knows every action the pages send."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import city_pages  # noqa: E402

API = ROOT / "explorations/design-freeze/api"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1"
GOOD = {"v": 1, "id": "abc123def4567890", "page": "city", "lang": "en", "ref": "search", "host": "google.com",
        "utm": "", "dev": "m", "steps": ["map", "city"], "secs": 42}


def clean(body, headers=None):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    h = {"user-agent": UA, "origin": "https://www.chinamap.app", "x-vercel-ip-country": "de"}
    h.update(headers or {})
    js = f"const {{clean}} = require({json.dumps(str(API / '_visit.js'))}); process.stdout.write(JSON.stringify(clean({json.dumps(body)}, {json.dumps(h)})));"
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_a_good_record_keeps_only_what_the_about_page_lists():
    row = clean(GOOD)
    assert row == {"id": GOOD["id"], "page": "city", "lang": "en", "ref": "search", "host": "google.com",
                   "dev": "m", "country": "DE", "steps": ["city", "map"], "seq": ["map", "city"], "secs": 42,
                   "items": [], "ret": ""}
    assert clean(json.dumps(GOOD))["id"] == GOOD["id"]                    # sendBeacon sends it as text


@pytest.mark.parametrize("change", [
    {"v": 2}, {"id": "x"}, {"id": "ABC<script>12345"}, {"page": "admin"}, {"ref": "evil"},
    {"steps": ["city", "drop table"]}, {"steps": ["city"] * 20}, {"host": "evil.com/path?q=1"},
])
def test_anything_off_shape_is_dropped_whole(change):
    assert clean({**GOOD, **change}) is None


@pytest.mark.parametrize("headers", [
    {"user-agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"}, {"user-agent": "Mozilla/5.0 HeadlessChrome/120"},
    {"user-agent": ""}, {"origin": "https://china-gmap.github.io"},
])
def test_bots_and_other_sites_are_not_counted(headers):
    assert clean(GOOD, headers) is None


def test_the_site_itself_and_direct_visits_carry_no_host_and_odd_values_are_blank():
    assert clean({**GOOD, "ref": "internal", "host": "chinamap.app"})["host"] == ""
    row = clean({**GOOD, "lang": "fr", "dev": "tv", "utm": "news<letter>"}, {"x-vercel-ip-country": "?"})
    assert (row["lang"], row["dev"], row["country"]) == ("", "", "") and "utm" not in row      # utm_source is not kept
    assert clean({**GOOD, "page": "about"})["lang"] == ""                                     # about holds both languages
    assert clean("x" * 3000) is None


def test_the_server_knows_every_action_and_page_the_pages_send():
    src = (API / "_visit.js").read_text(encoding="utf-8")
    steps = set(re.search(r"const STEPS = \[(.*?)\]", src).group(1).replace('"', "").replace(" ", "").split(","))
    app = (ROOT / "explorations/design-freeze/index.html").read_text(encoding="utf-8")
    # every script and page in tools/site (the world preview's vote, the 古人与我 hub's people.js, the build tools beside
    # them, any added later) and the scripts tools/person_pages.py writes into each person's page
    site = sorted((ROOT / "tools/site").glob("*.js")) + sorted((ROOT / "tools/site").glob("*.html"))
    assert {"people.js", "world.html"} <= {p.name for p in site}
    site = "".join(p.read_text(encoding="utf-8") for p in site + [ROOT / "tools/person_pages.py"])
    assert not re.search(r'jsCount\s*\((?!"\w+"\))', site)     # every call is jsCount("one_word"), so this scan sees it
    app += site
    sent = set(re.findall(r'jsCount\s*\("(\w+)"\)', app + city_pages.VISIT_COUNT)) | {"city", "pk"}
    sent |= set(re.search(r"\((archive\|[\w|]+)\)", city_pages.VISIT_COUNT).group(1).split("|")) - {"duel"}
    assert sent == steps, sent ^ steps
    # the cities a visitor has been to stay in their browser (owner, 2026-12-05): not even a count that one was added
    assert "been" not in steps
    pages = set(re.search(r"const PAGES = \[(.*?)\]", src).group(1).replace('"', "").replace(" ", "").split(","))
    assert {"home", "city", "province", "cities", "about", "world", "other"} == pages


def test_what_was_opened_is_kept_only_as_city_province_and_person_codes_and_a_country_vote():
    items = ["c:330100", "v:33", "p:3767", "n:JP"]
    assert clean({**GOOD, "items": items})["items"] == items
    for bad in (["c:3301"], ["x:330100"], ["p:abc"], ["c:330100 "], [330100], "c:330100", ["c:330100"] * 31, ["n:jp"], ["n:JPN"]):
        assert clean({**GOOD, "items": bad}) is None, bad


def test_the_page_only_sends_items_the_server_will_accept():
    src = (API / "_visit.js").read_text(encoding="utf-8")
    server = re.search(r"const ITEM = /(.*?)/;", src).group(1)
    assert "/" + server + "/.test(t)" in city_pages.VISIT_COUNT    # one odd id must not drop a whole record
    app = (ROOT / "explorations/design-freeze/index.html").read_text(encoding="utf-8")
    assert {"c", "p"} <= set(re.findall(r'jsItem\("(\w)"', app))
    # the about page promises the hometown never reaches our server: opening it is not recorded
    assert '!home && id !== dHome()) jsItem("c", id)' in app and "selectCity(id, true, true)" in app and 'id !== M.home) jsItem("c", id)' in app


def test_on_screen_time_is_a_whole_number_of_seconds_capped_at_an_hour():
    assert clean({**GOOD, "secs": 99999})["secs"] == 3600
    assert clean({**GOOD, "secs": -3})["secs"] is None and clean({**GOOD, "secs": "9"})["secs"] is None
    assert clean({k: v for k, v in GOOD.items() if k != "secs"})["secs"] is None       # pages cached from before: unknown


def test_the_dashboard_answers_groups_only_and_only_to_the_owner():
    src = (API / "stats.js").read_text(encoding="utf-8")
    assert "who(req)" in src and "STATS_KEY" not in src and "authorization" not in src.lower()   # no password any more
    q = src.split("`SELECT")[1].split("GROUP BY")[0]
    assert "SELECT *" not in src and " id" not in q and "count(*)" in q                       # groups, never a row or an id


def test_likely_robots_are_labelled_not_deleted_and_hidden_by_default():
    """12-10: three in four rows were robots no filter caught. The dashboard labels them and leaves them out by default."""
    src = (API / "stats.js").read_text(encoding="utf-8")
    rule = src.split('const BOT = "')[1].split('";')[0]
    for part in ("dev = 'd'", "ref = 'direct'", "page = 'city'", "secs <= 1", "cardinality(seq) = 0"):
        assert part in rule
    assert "DELETE" not in rule and src.count("${BOT} AS bot") == 2           # in both the rows and the items answer
    page = (ROOT / "tools" / "site" / "stats.html").read_text(encoding="utf-8")
    assert 'bot: "false"' in page and 'data-f="bot"' in page                 # hidden by default, one switch to see them


def auth(js):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    env = {"GITHUB_CLIENT_SECRET": "x" * 40, "STATS_KEY": "abcdefgh12", "PATH": "/usr/bin:/bin:/usr/local/bin"}
    pre = f"const A = require({json.dumps(str(API / '_auth.js'))}); const res = {{ h: {{}}, getHeader(k) {{ return this.h[k]; }}, setHeader(k, v) {{ this.h[k] = v; }} }};"
    return json.loads(subprocess.run(["node", "-e", pre + js], capture_output=True, text=True, check=True, env=env).stdout)


def test_only_the_owners_signed_cookie_gets_in():
    out = auth("""
      const cookieOf = (u) => { const r = { ...res, h: {} }; A.issue(r, u); return r.h["Set-Cookie"][0]; };
      const c = cookieOf({ id: A.OWNER_ID, login: "WinterDDo" }), v = c.split(";")[0];
      const other = cookieOf({ id: 1, login: "someone" }).split(";")[0];
      const forged = v.slice(0, -3) + (v.slice(-3) === "AAA" ? "BBB" : "AAA");
      const ask = (cookie) => !!A.who({ headers: { cookie } });
      process.stdout.write(JSON.stringify({ attrs: c, owner: ask(v), other: ask(other), forged: ask(forged), none: ask("") }));""")
    assert out["owner"] and not out["other"] and not out["forged"] and not out["none"]
    for flag in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/api"):
        assert flag in out["attrs"]


def test_sign_in_is_off_until_github_is_set_up():
    out = auth("""process.env.GITHUB_CLIENT_SECRET = ""; process.stdout.write(JSON.stringify({ s: A.secret() }));""")
    assert out["s"] is None


def test_return_visits_are_four_buckets_and_never_from_europe():
    # owner, 2026-12-08: the browser says only how many days since it first came, in four buckets
    for r in ("d1", "d7", "d30", "d30p"):
        assert clean({**GOOD, "ret": r}, {"x-vercel-ip-country": "US"})["ret"] == r
        assert clean({**GOOD, "ret": r}, {"x-vercel-ip-country": "FR"})["ret"] == ""      # the EEA, UK and CH: never kept
        assert clean({**GOOD, "ret": r}, {"x-vercel-ip-country": "GB"})["ret"] == ""
    assert clean({**GOOD, "ret": ""}, {"x-vercel-ip-country": "CN"})["ret"] == ""
    for bad in ("2026-12-08", "d2", 7, ["d1"], "D1"):
        assert clean({**GOOD, "ret": bad}) is None, bad                                    # a date or anything else: dropped whole
    page = city_pages.VISIT_COUNT
    tz = re.search(r"if \(tz && !(/.*?/)\.test\(tz\)\)", page).group(1)
    js = f"const re = {tz}; process.stdout.write(JSON.stringify(['Europe/Berlin','Asia/Nicosia','Africa/Ceuta','Indian/Reunion','America/Martinique','CET','GB','Atlantic/Canary','Asia/Shanghai','America/New_York','Asia/Tokyo'].map(z => re.test(z))))"
    if shutil.which("node"):
        assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == [True] * 8 + [False] * 3
    assert "isNaN(Date.parse(f0))" in page                                                 # a broken stored date starts over
    assert clean({**GOOD, "ret": "d7"}, {"x-vercel-ip-country": "RE"})["ret"] == ""       # EU regions overseas too
    src = (API / "_visit.js").read_text(encoding="utf-8")
    assert set(re.findall(r'"(d1|d7|d30p?)"', page)) == set(re.search(r"const RETS = \[(.*?)\]", src).group(1).replace('"', "").replace(" ", "").split(","))
    app = (ROOT / "explorations/design-freeze/index.html").read_text(encoding="utf-8")
    assert 'localStorage.removeItem("jsatlas-first")' in app                             # 清除本机数据 deletes it too
