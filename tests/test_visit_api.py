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
        "utm": "", "dev": "m", "steps": ["map", "city"]}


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
                   "dev": "m", "country": "DE", "steps": ["city", "map"]}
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
    sent = set(re.findall(r'jsCount\("(\w+)"\)', app + city_pages.VISIT_COUNT)) | {"city", "pk"}
    sent |= set(re.search(r"\((archive\|[\w|]+)\)", city_pages.VISIT_COUNT).group(1).split("|")) - {"duel"}
    assert sent == steps, sent ^ steps
    pages = set(re.search(r"const PAGES = \[(.*?)\]", src).group(1).replace('"', "").replace(" ", "").split(","))
    assert {"home", "city", "province", "cities", "about", "other"} == pages


def test_the_dashboard_answers_sums_only_and_needs_a_key():
    src = (API / "stats.js").read_text(encoding="utf-8")
    assert "'city' = ANY(steps)" in src and "ARRAY['city','map']" not in src    # opened a city means a city
    assert "timingSafeEqual" in src and "STATS_KEY" in src and "key.length < 8" in src
    assert "SELECT *" not in src and " id" not in src.split("const DEEP")[1]     # no row, no id leaves
