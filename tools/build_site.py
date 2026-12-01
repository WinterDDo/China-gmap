"""Build the public beta website into web/ (docs/plans/2026-11-30-public-beta.md).

The beta is the design-freeze prototype in its site mode: the same page and the same data, with the page marked so it
shows only the app (the phone app on narrow screens, one desktop screen at a time on wide ones) and never the design
review around it. One code base: the prototype stays the design document, this only packages it.

    python3 tools/build_site.py            -> web/  (not committed; GitHub Actions builds and publishes it)
    python3 tools/build_site.py <out dir>

What goes in: the page and the data files it fetches. What stays out: pride.json (provenance kept in the repository,
not fetched by the page) and plates.json (already folded into cityview.json).

Fonts are served from the site itself, not from Google Fonts, which does not load in mainland China. They are the
same fonts (Ma Shan Zheng, Noto Sans SC, Noto Serif SC; SIL Open Font License) as packaged by Fontsource on npm: each
weight is a hundred small files, one per range of characters, and a browser fetches only the files whose characters
the page shows. The packages are read from FONTS_DIR (a folder holding fontsource-<name>-<version>/package/) when it
is set, else downloaded from the npm registry into tools/.font-cache/.
"""
import io
import os
import re
import shutil
import sys
import tarfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "explorations", "design-freeze")
DATA = ["cities.json", "cityview.json", "dem.json", "dem.png", "flows.json", "geo.json", "lc.png", "lc2.png", "nation.json",
        "people.json", "pool.json", "provinces.json", "search.json", "transport.json"]
# the terrain and land-cover pictures are numbers stored as pixels (height = red * 256 + green): the site serves them as
# lossless WebP, the very same pixels in about two thirds of the bytes (checked pixel for pixel on every build)
WEBP = ["dem.png", "lc.png", "lc2.png"]
try:        # a build machine without Pillow (Vercel's, if its install step fails) ships the PNGs: the same pixels, larger
    import PIL.Image  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False
FONTS = {"ma-shan-zheng": [400], "noto-sans-sc": [300, 400, 500, 700], "noto-serif-sc": [400, 600, 900]}   # what the page asks Google for
FONT_VERSION = "5.3.1"
GOOGLE = re.compile(r'<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>\s*|<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">')
TITLE = "江山图鉴 · 千里江山里的中国城市"
DESCRIPTION = "一张千里江山画风的中国城市地图：338 座城的人口、收入、产业和山水，每个数字都能点回官方原文。公测版。"


def page(src_html, webp_too=None):
    """The prototype's page, marked for site mode, with a proper document head."""
    webp_too = HAVE_PIL if webp_too is None else webp_too
    body = re.sub(r"<title>[^<]*</title>", "", src_html, count=1)
    body = re.sub(r'<meta charset="utf-8">\s*', "", body, count=1)
    body = re.sub(r'<meta name="viewport"[^>]*>\s*', "", body, count=1)
    assert "data-site" in body, "the prototype has no site mode"
    for f in WEBP:
        assert body.count(f'"data/{f}"') == 1, f
        if webp_too:
            body = body.replace(f'"data/{f}"', f'"data/{f[:-4]}.webp"')
    body, n = GOOGLE.subn("", body)
    assert n == 3, f"expected Google Fonts' two preconnects and one stylesheet, found {n}"
    head = ("<!doctype html>\n<html lang=\"zh-CN\" data-site>\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            f"<title>{TITLE}</title>\n<meta name=\"description\" content=\"{DESCRIPTION}\">\n"
            "<link rel=\"stylesheet\" href=\"fonts/fonts.css\">\n")
    return head + body


def webp(src, dst):
    """A lossless WebP of a PNG, refused unless every pixel comes back the same."""
    from PIL import Image
    im = Image.open(src)
    im.save(dst, "WEBP", lossless=True, quality=100, method=6)
    back = Image.open(dst).convert(im.mode)
    assert back.size == im.size and back.tobytes() == im.tobytes(), f"{src}: the WebP is not the same picture"


def font_package(name):
    """The unpacked Fontsource package for one font: FONTS_DIR, or the npm registry by way of tools/.font-cache."""
    folder = f"fontsource-{name}-{FONT_VERSION}"
    for base in [os.environ.get("FONTS_DIR"), os.path.join(ROOT, "tools", ".font-cache")]:
        if base and os.path.isdir(os.path.join(base, folder, "package")):
            return os.path.join(base, folder, "package")
    cache = os.path.join(ROOT, "tools", ".font-cache", folder)
    url = f"https://registry.npmjs.org/@fontsource/{name}/-/{name}-{FONT_VERSION}.tgz"
    print("downloading", url)
    raw = urllib.request.urlopen(url, timeout=120).read()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        t.extractall(cache, filter="data")      # font files and CSS only; the data filter refuses links and paths outside
    return os.path.join(cache, "package")


def fonts(out):
    """fonts/fonts.css and the woff2 files it names, for the weights the page uses."""
    os.makedirs(os.path.join(out, "fonts"), exist_ok=True)
    css, n = [], 0
    for name, weights in FONTS.items():
        pkg = font_package(name)
        for w in weights:
            text = open(os.path.join(pkg, f"{w}.css"), encoding="utf-8").read()
            text = re.sub(r",\s*url\(\./files/[^)]+\.woff\) format\('woff'\)", "", text)     # every browser we serve reads woff2
            for f in re.findall(r"url\(\./files/([^)]+\.woff2)\)", text):
                shutil.copy2(os.path.join(pkg, "files", f), os.path.join(out, "fonts", f))
                n += 1
            css.append(text.replace("url(./files/", "url("))
    open(os.path.join(out, "fonts", "fonts.css"), "w", encoding="utf-8").write(
        "/* Ma Shan Zheng, Noto Sans SC, Noto Serif SC: SIL Open Font License 1.1; files from Fontsource (npm) */\n" + "\n".join(css))
    return n


def build(out, with_fonts=True):
    os.makedirs(os.path.join(out, "data", "counties"), exist_ok=True)     # files are overwritten in place, nothing deleted
    html = open(os.path.join(SRC, "index.html"), encoding="utf-8").read()
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page(html))
    for f in DATA:
        p = os.path.join(SRC, "data", f)
        if f in WEBP and HAVE_PIL:
            webp(p, os.path.join(out, "data", f[:-4] + ".webp"))
        elif os.path.exists(p):           # transport.json waits for the owner's download; the page says so when it is missing
            shutil.copy2(p, os.path.join(out, "data", f))
    for f in sorted(os.listdir(os.path.join(SRC, "data", "counties"))):
        shutil.copy2(os.path.join(SRC, "data", "counties", f), os.path.join(out, "data", "counties", f))
    shutil.copy2(os.path.join(ROOT, "tools", "site", "about.html"), os.path.join(out, "about.html"))   # sources, licences, privacy
    if with_fonts:
        print("font files:", fonts(out))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out) for f in fs)
    print(f"web site in {out}: {size / 1e6:.1f} MB")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "web"))
