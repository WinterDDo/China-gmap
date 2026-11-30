"""Build the public beta website into web/ (docs/plans/2026-11-30-public-beta.md).

The beta is the design-freeze prototype in its site mode: the same page and the same data, with the page marked so it
shows only the app (the phone app on narrow screens, one desktop screen at a time on wide ones) and never the design
review around it. One code base: the prototype stays the design document, this only packages it.

    python3 tools/build_site.py            -> web/  (not committed; GitHub Actions builds and publishes it)
    python3 tools/build_site.py <out dir>

What goes in: the page and the data files it fetches. What stays out: pride.json (provenance kept in the repository,
not fetched by the page) and plates.json (already folded into cityview.json).
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "explorations", "design-freeze")
DATA = ["cities.json", "cityview.json", "dem.json", "dem.png", "flows.json", "geo.json", "lc.png", "lc2.png", "nation.json",
        "pool.json", "provinces.json", "search.json", "transport.json"]
TITLE = "江山图鉴 · 千里江山里的中国城市"
DESCRIPTION = "一张千里江山画风的中国城市地图：338 座城的人口、收入、产业和山水，每个数字都能点回官方原文。公测版。"


def page(src_html):
    """The prototype's page, marked for site mode, with a proper document head."""
    body = re.sub(r"<title>[^<]*</title>", "", src_html, count=1)
    body = re.sub(r'<meta charset="utf-8">\s*', "", body, count=1)
    body = re.sub(r'<meta name="viewport"[^>]*>\s*', "", body, count=1)
    assert "data-site" in body, "the prototype has no site mode"
    head = ("<!doctype html>\n<html lang=\"zh-CN\" data-site>\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            f"<title>{TITLE}</title>\n<meta name=\"description\" content=\"{DESCRIPTION}\">\n")
    return head + body


def build(out):
    os.makedirs(os.path.join(out, "data", "counties"), exist_ok=True)     # files are overwritten in place, nothing deleted
    html = open(os.path.join(SRC, "index.html"), encoding="utf-8").read()
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page(html))
    for f in DATA:
        p = os.path.join(SRC, "data", f)
        if os.path.exists(p):           # transport.json waits for the owner's download; the page says so when it is missing
            shutil.copy2(p, os.path.join(out, "data", f))
    for f in sorted(os.listdir(os.path.join(SRC, "data", "counties"))):
        shutil.copy2(os.path.join(SRC, "data", "counties", f), os.path.join(out, "data", "counties", f))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs)
    print(f"web site in {out}: {size / 1e6:.1f} MB")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "web"))
