# Data for the interaction handbook page: map pictures, province outlines, three cities' real numbers and sources.
import json, sys, os
from PIL import Image
DATA, BASE, OUT = sys.argv[1:4]
L = json.load(open(os.path.join(DATA, "cities.json"), encoding="utf-8")); B = {x["id"]: x for x in L}
geo = json.load(open(os.path.join(DATA, "geo.json"), encoding="utf-8"))
PV = {p["id"]: p for p in json.load(open(os.path.join(DATA, "provinces.json"), encoding="utf-8"))}
CV = json.load(open(os.path.join(DATA, "cityview.json"), encoding="utf-8"))
for src, dst in [("nationfull", "map.jpg"), ("zhejiang", "zj.jpg")]:
    Image.open(os.path.join(BASE, src + ".png")).convert("RGB").save(os.path.join(OUT, dst), quality=82, optimize=True)
def proj(view):
    return lambda x, y: ((x * view["s"] + view["ox"]) * view["k"] + view["x0"], (y * view["s"] + view["oy"]) * view["k"] + view["y0"])
vn = json.load(open(os.path.join(BASE, "nationfull.json")))["view"]; P = proj(vn)
def path(rings, tol=1.8):
    out, pts = [], []
    for poly in rings:
        for ring in poly:
            d, last = "", None
            for i, (x, y) in enumerate(ring):
                q = P(x, y); pts.append(q)
                if last and abs(q[0] - last[0]) + abs(q[1] - last[1]) < tol and i < len(ring) - 1: continue
                d += ("M" if not d else "L") + f"{q[0]:.0f} {q[1]:.0f}"; last = q
            if d.count("L") >= 2: out.append(d + "Z")
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return "".join(out), [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]
provs = []
for pr in geo["provinces"]:
    code = pr["id"][:2]; d, bb = path(pr["rings"]); c = P(*pr["lc"])
    cs = [x for x in L if x["prov"] == code]
    withpop = sorted([x for x in cs if x.get("pop")], key=lambda x: -x["pop"])
    if not cs: line = "暂无这里的城市数据"
    elif len(cs) == 1: line = f"直辖市 · 常住人口 {cs[0]['pop'] / 1e4:,.0f} 万" if cs[0].get("pop") else "直辖市"
    else:
        line = f"{len(cs)} 座城"
        if withpop: line += f" · 人最多是{withpop[0]['n']}，{withpop[0]['pop'] / 1e4:,.0f} 万"
    provs.append({"id": code, "n": PV[code]["zh"], "d": d, "bb": bb, "c": [round(c[0]), round(c[1])], "line": line})
vz = json.load(open(os.path.join(BASE, "zhejiang.json")))["view"]; Z = proj(vz)
N = {m: sum(1 for x in L if x.get(m) is not None) for m in ["pop", "gdp", "pc", "growth"]}
inc = sorted([x for x in L if x.get("inc")], key=lambda x: -x["inc"]); N["inc"] = len(inc)
cities = []
for cid in ["330100", "320500", "330200"]:
    x = B[cid]; rk = dict(x["rk"]); rk["inc"] = [y["id"] for y in inc].index(cid) + 1
    q = x["src"]["q"]; pos = Z(x["x"], x["y"])
    sites = [{"k": s[0], "n": s[1], "y": s[4], "p": [round(v) for v in Z(s[2], s[3])]} for s in CV["sites"].get(cid, []) if s[0] in ("whs", "uni", "air")][:4]
    dpop = (x["pop"] - x["pop20"]) / 1e4
    cand = [("gdp", f"经济总量全国第 {rk['gdp']}：一年 {x['gdp'] / 1e12:.2f} 万亿"), ("pop", f"常住人口全国第 {rk['pop']}：{x['pop'] / 1e4:,.0f} 万人"),
            ("growth", f"三年人口增量全国第 {rk['growth']}：多了 {dpop:.0f} 万人"), ("inc", f"人均收入全国第 {rk['inc']}：每月 {x['inc'] / 12:,.0f} 元")]
    head = min(cand, key=lambda c: rk[c[0]] / N[c[0]])[1]
    cities.append({"id": cid, "n": x["n"], "p": [round(pos[0]), round(pos[1])], "head": head, "bureau": x["src"]["bureau"], "title": x["src"]["title"],
        "m": [["常住人口", f"{x['pop'] / 1e4:,.0f}", "万人", rk["pop"], N["pop"], q.get("population")],
              ["每人每月可支配收入", f"{x['inc'] / 12:,.0f}", "元", rk["inc"], N["inc"], q.get("income")],
              ["每人每天创造", f"{x['pc'] / 365:,.0f}", "元", rk["pc"], N["pc"], q.get("pc")],
              ["一年经济总量", f"{x['gdp'] / 1e12:.2f}", "万亿", rk["gdp"], N["gdp"], q.get("gdp")]],
        "sites": sites, "counties": len(CV["counties"].get(cid, []))})
json.dump({"provs": provs, "cities": cities}, open(os.path.join(OUT, "data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("ok", os.path.getsize(os.path.join(OUT, "data.json")), [c["head"] for c in cities], [[s["n"] for s in c["sites"]] for c in cities])
