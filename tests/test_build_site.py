"""tools/build_site.py: the public beta is the prototype in site mode, with every data file the page asks for."""
import re
import sys

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import build_site  # noqa: E402


def test_the_site_holds_the_page_in_site_mode_and_every_file_it_fetches(tmp_path):
    build_site.build(str(tmp_path), with_fonts=False)      # fonts come from the network or a local copy; see the next test
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>\n<html lang=\"zh-CN\" data-site>")
    assert "fonts.googleapis.com" not in html and 'href="fonts/fonts.css"' in html     # Google Fonts does not load in mainland China
    assert html.count("<title>") == 1 and "设计定稿" not in html.split("</title>")[0]
    asked = set(re.findall(r'"data/([a-z0-9_.]+)"', html))
    assert {f for f in asked if f.endswith(".png")} == set(), "the terrain pictures are served as WebP"
    asked = {f[:-5] + ".png" if f.endswith(".webp") else f for f in asked}
    missing = {f for f in asked if f != "transport.json"} - set(build_site.DATA)
    assert not missing, f"the page fetches files the site leaves out: {missing}"
    for f in build_site.DATA:
        if f != "transport.json":       # waits for the owner's download (STATUS.md); the page says so when it is missing
            served = f[:-4] + ".webp" if f in build_site.WEBP else f
            assert (tmp_path / "data" / served).stat().st_size > 0, served
    assert len(list((tmp_path / "data" / "counties").glob("*.json"))) >= 30
    # an about page with every source and licence, linked from the app
    about = (tmp_path / "about.html").read_text(encoding="utf-8")
    assert 'href="about.html"' in html and "fonts.googleapis" not in about
    for source in ["统计公报", "第七次全国人口普查", "全国重点文物保护单位", "5A", "非物质文化遗产", "地理标志", "世界遗产", "DataV.GeoAtlas",
                   "Terrain Tiles", "ESA WorldCover", "CC BY 4.0", "Natural Earth", "Wikidata", "Open Font License", "浏览器",
                   # CBDB's licence conditions (CC BY-NC-SA 4.0): the release, the licence link, what was changed, no endorsement
                   "CBDB", "2025-10-10", "creativecommons.org/licenses/by-nc-sa/4.0", "我们做了改动", "非商业", "没有隶属或认可关系"]:
        assert source in about, source
    # the beta shows real data only (owner, 2026-11-30): the history views are hidden in site mode
    for sec in ("s-gujin", "s-gov", "s-xiang", "s-share"):
        assert f'html[data-site] [data-sec="{sec}"]' in html
    # no way to download the data as a table (owner, 2026-12-01: "不能给下载数据这个按键，这个其实挺敏感的")
    assert not re.search(r"text/csv|\.csv\b|CSV|下载表格|下载数据\"|Download data", html)


def test_fonts_are_served_from_the_site_when_a_local_copy_is_at_hand(tmp_path):
    import os
    import pytest
    if not any(os.path.isdir(os.path.join(b, f"fontsource-noto-sans-sc-{build_site.FONT_VERSION}"))
               for b in [os.environ.get("FONTS_DIR") or "", str(ROOT / "tools" / ".font-cache")]):
        pytest.skip("no local copy of the font packages (set FONTS_DIR); the build downloads them")
    n = build_site.fonts(str(tmp_path))
    css = (tmp_path / "fonts" / "fonts.css").read_text(encoding="utf-8")
    named = set(re.findall(r"url\(([^)]+)\)", css))
    assert n == len(named) > 700 and all((tmp_path / "fonts" / f).exists() for f in named)
    assert ".woff)" not in css and "./files/" not in css
    assert {"Ma Shan Zheng", "Noto Sans SC", "Noto Serif SC"} <= set(re.findall(r"font-family: '([^']+)'", css))
