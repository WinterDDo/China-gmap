"""tools/build_site.py: the public beta is the prototype in site mode, with every data file the page asks for."""
import re
import sys

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import build_site  # noqa: E402


def test_the_site_holds_the_page_in_site_mode_and_every_file_it_fetches(tmp_path):
    build_site.build(str(tmp_path))
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>\n<html lang=\"zh-CN\" data-site>")
    assert html.count("<title>") == 1 and "设计定稿" not in html.split("</title>")[0]
    asked = set(re.findall(r'"data/([a-z0-9_.]+)"', html))
    missing = {f for f in asked if f != "transport.json"} - set(build_site.DATA)
    assert not missing, f"the page fetches files the site leaves out: {missing}"
    for f in build_site.DATA:
        if f != "transport.json":       # waits for the owner's download (STATUS.md); the page says so when it is missing
            assert (tmp_path / "data" / f).stat().st_size > 0, f
    assert len(list((tmp_path / "data" / "counties").glob("*.json"))) >= 30
    # the beta shows real data only (owner, 2026-11-30): the history views are hidden in site mode
    for sec in ("s-gujin", "s-gov", "s-xiang", "s-share"):
        assert f'html[data-site] [data-sec="{sec}"]' in html
