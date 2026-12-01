# Mock frames for three interaction directions, drawn over real map pictures with real numbers.
# usage: python3 -I ix_mock.py <design-freeze data dir> <ix dir (holds base/)>
import json, os, sys

DATA, IX = sys.argv[1], sys.argv[2]
L = json.load(open(os.path.join(DATA, "cities.json"), encoding="utf-8"))
B = {x["id"]: x for x in L}
CV = json.load(open(os.path.join(DATA, "cityview.json"), encoding="utf-8"))
base = {n: json.load(open(os.path.join(IX, "base", n + ".json"))) for n in ["nation", "nationfull", "zhejiang", "hangzhou"]}
ZJ = "330000"
hz = B["330100"]
zj = sorted([x for x in L if x["prov"] == "33"], key=lambda x: -(x.get("pop") or 0))
N = {m: sum(1 for x in L if x.get(m) is not None) for m in ["pop", "gdp", "pc", "growth"]}
inc_sorted = sorted([x for x in L if x.get("inc")], key=lambda x: -x["inc"])
N["inc"] = len(inc_sorted)
RK = dict(hz["rk"]); RK["inc"] = [x["id"] for x in inc_sorted].index("330100") + 1

def P(view, x, y):
    return (view["x0"] + (x * view["s"] + view["ox"]) * view["k"], view["y0"] + (y * view["s"] + view["oy"]) * view["k"])

def wan(v): return f"{v / 1e4:,.0f}"
pop = wan(hz["pop"]); inc_m = f"{hz['inc'] / 12:,.0f}"; perday = f"{hz['pc'] / 365:,.0f}"
gdp = f"{hz['gdp'] / 1e12:.2f}"; dpop = f"+{(hz['pop'] - hz['pop20']) / 1e4:.0f}"
counties = CV["counties"]["330100"]
whs = [s for s in CV["sites"]["330100"] if s[0] == "whs"]

CSS = """
@import url("../fonts/fonts.css");
:root { --ground:#efe4ca; --leaf:#f4ecd9; --sunk:#e9ddc2; --ink:#2b231d; --ink2:#5d4e40; --ink3:#8a7a68; --rule:rgba(58,46,38,.18);
  --accent:#b23a2b; --accent-ink:#fbf1e4; --river:#305c6c; --qing:#2d5e78; --lv:#5b927f; --zhe:#b07a45; --teng:#d9a43c; --mo:#1c1612;
  --serif:"Noto Serif SC",serif; --sans:"Noto Sans SC",sans-serif; --brush:"Ma Shan Zheng","Noto Serif SC",serif; }
* { box-sizing:border-box; margin:0; padding:0; }
body { width:1440px; height:900px; overflow:hidden; background:var(--ground); color:var(--ink); font:400 14px/1.6 var(--sans); }
body.phone { width:375px; height:812px; }
.stage { position:absolute; inset:0; background-size:cover; background-position:center; }
svg.ov { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; }
.abs { position:absolute; }
.seal { display:inline-grid; place-items:center; background:var(--accent); color:var(--accent-ink); font:400 18px/1 var(--brush); border-radius:4px; }
.crumb { position:absolute; left:20px; top:16px; display:flex; align-items:center; gap:8px; font:500 14px/1 var(--sans); color:var(--ink2);
  background:rgba(244,236,217,.92); border:1px solid var(--rule); border-radius:20px; padding:9px 14px; box-shadow:0 6px 18px -10px rgba(0,0,0,.4); }
.crumb b { color:var(--ink); font-weight:700; } .crumb i { font-style:normal; color:var(--ink3); }
.note { font-size:11.5px; color:var(--ink3); }
.tag { display:none; position:absolute; right:18px; bottom:14px; font:600 13px/1 var(--sans); color:#fff; background:rgba(28,22,18,.78); padding:7px 10px; border-radius:6px; }
"""

def page(name, body, phone=False, bg=None, extra_css=""):
    style = f'style="background-image:url(base/{bg}.png)"' if bg else ""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>{CSS}{extra_css}</style></head>
<body class="{'phone' if phone else ''}"><div class="stage" {style}></div>{body}</body></html>"""
    open(os.path.join(IX, name + ".html"), "w", encoding="utf-8").write(html)

def mask_svg(b, sel, mist="rgba(239,228,202,.70)", stroke="#b23a2b", sw=3, extra=""):
    d = base[b]["provs"][sel]["d"]
    return f"""<svg class="ov" viewBox="0 0 1440 900"><defs><mask id="m"><rect width="1440" height="900" fill="white"/><path d="{d}" fill="black"/></mask>
<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter></defs>
<rect width="1440" height="900" fill="{mist}" mask="url(#m)"/>
<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw * 3}" opacity=".35" filter="url(#glow)"/>
<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>{extra}</svg>"""

def city_list(metric="pop", n=11, bar="var(--accent)"):
    rows = []
    mx = max(x.get(metric) or 0 for x in zj)
    for i, x in enumerate(zj[:n]):
        v = x.get(metric)
        w = 0 if not v else v / mx * 100
        val = wan(v) + " 万" if v else "缺"
        rows.append(f'<div class="row"><span class="no">{i + 1}</span><span class="nm">{x["n"]}</span><span class="bar"><i style="width:{w:.0f}%;background:{bar}"></i></span><span class="v">{val}</span></div>')
    return "".join(rows)

# ---------------------------------------------------------------- 方案一 册页
c1 = """
.top1 { position:absolute; left:0; right:0; top:0; height:52px; display:flex; align-items:center; gap:14px; padding:0 22px; }
.logo { display:flex; align-items:center; gap:10px; font:400 26px/1 var(--brush); }
.hero1 { position:absolute; left:50%; top:50%; transform:translate(-50%,-52%); width:560px; text-align:center; padding:40px 44px 30px;
  background:radial-gradient(ellipse at center, rgba(244,236,217,.97) 55%, rgba(244,236,217,.0) 75%); }
.hero1 .seal { width:64px; height:64px; font-size:26px; line-height:1.05; text-align:center; }
.hero1 h1 { font:400 64px/1.25 var(--brush); margin:18px 0 6px; letter-spacing:.04em; }
.hero1 p { font:400 17px/1.6 var(--serif); color:var(--ink2); }
.search { margin:22px auto 10px; width:440px; height:52px; border-radius:26px; border:1.5px solid rgba(58,46,38,.35); background:#fbf6ea; display:flex; align-items:center; gap:10px; padding:0 20px; font-size:16px; color:var(--ink3); box-shadow:inset 0 2px 6px rgba(0,0,0,.06); }
.chips { display:flex; gap:8px; justify-content:center; flex-wrap:wrap; margin-top:8px; }
.chip { font-size:13.5px; padding:6px 12px; border-radius:16px; border:1px solid var(--rule); background:rgba(251,246,234,.9); color:var(--ink2); }
.skip { margin-top:16px; font-size:14px; color:var(--river); }
.panel1 { position:absolute; right:18px; top:16px; bottom:16px; width:404px; background:var(--leaf); border:1px solid var(--rule); border-radius:6px;
  box-shadow:0 20px 50px -28px rgba(0,0,0,.55), inset 0 0 0 6px rgba(244,236,217,1), inset 0 0 0 7px rgba(178,58,43,.25); padding:26px 26px 20px; overflow:hidden; }
.ph { display:flex; gap:14px; align-items:flex-start; }
.ph .seal { width:58px; height:58px; font-size:30px; }
.ph h2 { font:900 34px/1.1 var(--serif); letter-spacing:.06em; } .ph .sub { font-size:13px; color:var(--ink2); margin-top:6px; }
.tabs { display:flex; gap:4px; margin:20px 0 10px; border-bottom:1px solid var(--rule); }
.tabs span { padding:7px 12px; font-size:14px; color:var(--ink3); } .tabs span.on { color:var(--accent); border-bottom:2px solid var(--accent); font-weight:600; }
.row { display:grid; grid-template-columns:22px 52px 1fr 64px; align-items:center; gap:8px; height:31px; font-size:14px; }
.row .no { font:600 13px/1 var(--serif); color:var(--ink3); text-align:center; } .row .nm { font-weight:500; }
.row .bar { height:9px; background:rgba(58,46,38,.07); border-radius:5px; overflow:hidden; } .row .bar i { display:block; height:100%; border-radius:5px; opacity:.85; }
.row .v { text-align:right; font-variant-numeric:tabular-nums; color:var(--ink2); font-size:13px; }
.row.sel { background:rgba(178,58,43,.07); border-radius:4px; }
.hint { position:absolute; left:26px; right:26px; bottom:18px; border-top:1px dashed var(--rule); padding-top:10px; }
.label1 { position:absolute; transform:translate(-50%,-50%); font:400 46px/1 var(--brush); color:rgba(178,58,43,.9); text-shadow:0 0 12px #f4ecd9, 0 0 4px #f4ecd9; letter-spacing:.2em; }
.city1 .banner { height:132px; margin:-26px -26px 0; background-size:1440px 900px; position:relative; border-bottom:1px solid var(--rule); }
.city1 .banner::after { content:""; position:absolute; inset:0; background:linear-gradient(180deg, rgba(244,236,217,0) 40%, rgba(244,236,217,1)); }
.city1 .ph { margin-top:-44px; position:relative; z-index:2; }
.big5 { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:18px; }
.stat { background:#fbf6ea; border:1px solid var(--rule); border-radius:6px; padding:10px 12px 9px; }
.stat .k { font-size:12px; color:var(--ink3); } .stat .v { font:700 24px/1.25 var(--serif); font-variant-numeric:tabular-nums; } .stat .v small { font:500 12px var(--sans); color:var(--ink2); margin-left:3px; }
.stat .rk { display:flex; align-items:center; gap:6px; font-size:11.5px; color:var(--ink2); margin-top:3px; }
.stat .rk .t { flex:1; height:4px; background:rgba(58,46,38,.08); border-radius:2px; position:relative; } .stat .rk .t i { position:absolute; top:-3px; width:2px; height:10px; background:var(--accent); }
.stat.wide { grid-column:1 / 3; }
.h3 { font:600 14px/1 var(--serif); margin:16px 0 8px; display:flex; justify-content:space-between; align-items:baseline; } .h3 span { font:400 11.5px var(--sans); color:var(--ink3); }
.stamps { display:flex; gap:8px; flex-wrap:wrap; }
.stp { display:flex; align-items:center; gap:7px; padding:6px 10px 6px 6px; border:1px solid var(--rule); border-radius:6px; background:#fbf6ea; font-size:13px; }
.stp .seal { width:24px; height:24px; font-size:12px; }
.acts { position:absolute; left:26px; right:26px; bottom:62px; display:flex; gap:8px; } .acts span { flex:1; text-align:center; padding:10px 0; border-radius:6px; border:1px solid var(--rule); background:#fbf6ea; font-weight:500; } .acts span:first-child { background:var(--accent); color:var(--accent-ink); border-color:var(--accent); }
"""
nat = base["nation"]
page("m1a", f"""
<div class="top1"><span class="logo"><span class="seal" style="width:36px;height:36px;font-size:15px">图<br>鉴</span>江山图鉴</span></div>
<div class="hero1"><span class="seal">图<br>鉴</span><h1>你从哪儿来？</h1><p>选你的家乡，地图会一路飞过去：先到省，再到城，再到县</p>
<div class="search">⌕ 城市、县名或拼音，比如 淳安</div>
<div class="chips"><span class="chip">北京</span><span class="chip">上海</span><span class="chip">成都</span><span class="chip">杭州</span><span class="chip">西安</span><span class="chip">广州</span></div>
<div class="skip">或者，点地图上任何一个省 →</div></div>
<div class="tag">方案一 · 首屏</div>""", bg="nationfull", extra_css=c1)

zb = base["zhejiang"]; zc = zb["provs"][ZJ]["c"]
page("m1b", mask_svg("zhejiang", ZJ) + f"""
<div class="label1" style="left:{zc[0] + 10:.0f}px;top:{zc[1] + 250:.0f}px">浙江</div>
<div class="crumb"><i>全国</i>›<b>浙江</b><span class="note" style="margin-left:6px">滚轮再放大 → 城市</span></div>
<div class="panel1"><div class="ph"><span class="seal">浙</span><div><h2>浙江</h2><div class="sub">11 座城 · 点一座城，地图飞过去</div></div></div>
<div class="tabs"><span class="on">人口</span><span>收入</span><span>经济</span><span>人口增减</span></div>
{city_list("pop").replace('<span class="nm">杭州', '<span class="nm" style="color:var(--accent)">杭州')}
<div class="h3" style="margin-top:22px">去隔壁 <span>点一下，镜头平移过去</span></div><div class="stamps"><span class="chip">上海</span><span class="chip">江苏</span><span class="chip">安徽</span><span class="chip">江西</span><span class="chip">福建</span></div>
<div class="hint note">每个数字来自该市 2023 年统计公报，点数字看原句。全省总数要用浙江省统计局的公报，接入前不加总。</div></div>
<div class="tag">方案一 · 点地图上任意一处 → 选中所在的省</div>""", bg="zhejiang", extra_css=c1)

hb = base["hangzhou"]; hp = P(hb["view"], hz["x"], hz["y"])
OUT = (510, 470)   # middle of the Hangzhou outline on the hangzhou picture
def rkbar(m): return f'<div class="rk">全国第 {RK[m]} / {N[m]}<span class="t"><i style="left:{(1 - (RK[m] - 1) / N[m]) * 100:.0f}%"></i></span></div>'
page("m1c", f"""
<div class="crumb"><i>全国</i>›<i>浙江</i>›<b>杭州</b><span class="note" style="margin-left:6px">再放大 → 区县</span></div>
<div class="panel1 city1"><div class="banner" style="background-image:url(base/hangzhou.png);background-size:1152px 720px;background-position:{-(OUT[0] * .8 - 202):.0f}px {-(OUT[1] * .8 - 60):.0f}px"></div>
<div class="ph"><span class="seal">杭</span><div><h2>杭州</h2><div class="sub">浙江 · 地级市 · 下辖 13 个区县</div></div></div>
<div class="big5">
<div class="stat"><div class="k">常住人口</div><div class="v">{pop}<small>万人</small></div>{rkbar('pop')}</div>
<div class="stat"><div class="k">每人每月可支配</div><div class="v">{inc_m}<small>元</small></div>{rkbar('inc')}</div>
<div class="stat"><div class="k">每人每天创造</div><div class="v">{perday}<small>元</small></div>{rkbar('pc')}</div>
<div class="stat"><div class="k">三年人口增减</div><div class="v">{dpop}<small>万人</small></div>{rkbar('growth')}</div>
</div>
<div class="h3">宝藏点 <span>世界遗产 · 来自联合国教科文组织名录</span></div>
<div class="stamps">{''.join(f'<span class="stp"><span class="seal">遗</span>{s[1]} · {s[4]}</span>' for s in whs)}<span class="stp"><span class="seal" style="background:var(--qing)">学</span>浙江大学</span></div>
<div class="h3">下辖区县 <span>点一下飞过去</span></div>
<div class="stamps">{''.join(f'<span class="chip">{c[1]}</span>' for c in counties[:9])}<span class="chip">…共 13 个</span></div>
<div class="acts"><span>⚔ 比一比</span><span>☆ 收藏</span><span>↗ 分享这一页</span></div>
<div class="hint note">数字出自《杭州市2023年国民经济和社会发展统计公报》（杭州市统计局），点数字看原句</div></div>
<div class="tag">方案一 · 城市：册页式，上方是这座城的地图小景</div>""", bg="hangzhou", extra_css=c1)

# ---------------------------------------------------------------- 方案二 沙盘
PAL = ["#2d5e78", "#5b927f", "#b07a45", "#d9a43c", "#8a5a7a", "#6b7f3a"]
def territory(b, sel=None, alpha=.40, fog=False):
    out = []
    for i, (pid, pr) in enumerate(sorted(base[b]["provs"].items())):
        col = PAL[i % len(PAL)]
        if pid == sel:
            continue
        if fog:
            out.append(f'<path d="{pr["d"]}" fill="#1c1612" fill-opacity=".42" stroke="#2b1d16" stroke-opacity=".7" stroke-width="1.4"/>')
        else:
            out.append(f'<path d="{pr["d"]}" fill="{col}" fill-opacity="{alpha}" stroke="#2b1d16" stroke-opacity=".6" stroke-width="1.6"/>')
    if sel:
        d = base[b]["provs"][sel]["d"]
        out.append(f'<path d="{d}" fill="#d9a43c" fill-opacity=".22" stroke="#f2c14e" stroke-width="10" stroke-opacity=".35" filter="url(#g2)"/><path d="{d}" fill="none" stroke="#f2c14e" stroke-width="3.2"/><path d="{d}" fill="none" stroke="#2b1d16" stroke-width="1"/>')
    return f'<svg class="ov" viewBox="0 0 1440 900"><defs><filter id="g2"><feGaussianBlur stdDeviation="5"/></filter></defs>{"".join(out)}</svg>'
c2 = """
.res { position:absolute; left:0; right:0; top:0; height:50px; background:linear-gradient(180deg,#2b1d16,#3a281d); border-bottom:2px solid #b8893e; display:flex; align-items:center; gap:22px; padding:0 18px; color:#f6e7c4; font:600 15px/1 var(--serif); box-shadow:0 8px 20px -10px rgba(0,0,0,.6); }
.res .logo { font:400 24px/1 var(--brush); color:#f2c14e; margin-right:10px; } .res .it { display:flex; align-items:center; gap:7px; } .res .ic { width:22px; height:22px; border-radius:50%; display:grid; place-items:center; font-size:12px; background:#f2c14e; color:#2b1d16; }
.res .dim { color:#bfa77c; font-weight:400; font-size:12px; }
.pick { position:absolute; left:50%; top:52%; transform:translate(-50%,-50%); width:620px; background:linear-gradient(180deg,#3a281d,#2b1d16); color:#f6e7c4; border:2px solid #b8893e; border-radius:10px; padding:26px 30px 24px; box-shadow:0 30px 70px -20px rgba(0,0,0,.75), inset 0 0 0 4px #2b1d16, inset 0 0 0 5px rgba(242,193,78,.4); text-align:center; }
.pick h1 { font:900 34px/1.2 var(--serif); color:#f2c14e; letter-spacing:.08em; } .pick p { color:#d9c49a; margin-top:6px; }
.pick .search { margin:18px auto 14px; height:48px; border-radius:8px; background:#1c1410; border:1px solid #6b5333; color:#9c8a6a; display:flex; align-items:center; padding:0 16px; font-size:15px; }
.provs { display:grid; grid-template-columns:repeat(6,1fr); gap:8px; } .pv { background:#1c1410; border:1px solid #6b5333; border-radius:6px; padding:8px 0 7px; font:600 15px/1.2 var(--serif); } .pv small { display:block; font:400 11px var(--sans); color:#9c8a6a; margin-top:3px; }
.pv.on { border-color:#f2c14e; box-shadow:0 0 0 2px rgba(242,193,78,.35); color:#f2c14e; }
.flag { position:absolute; transform:translate(-50%,-100%); text-align:center; }
.flag .pole { width:3px; height:64px; background:#2b1d16; margin:0 auto; }
.flag .cloth { position:absolute; left:50%; top:0; margin-left:2px; background:linear-gradient(180deg,#b23a2b,#8e2c20); color:#fbf1e4; font:400 30px/1 var(--brush); padding:8px 12px 18px; clip-path:polygon(0 0,100% 0,100% 100%,50% 82%,0 100%); box-shadow:0 6px 12px rgba(0,0,0,.35); }
.intel { position:absolute; left:18px; bottom:18px; width:430px; background:linear-gradient(180deg,#3a281d,#2b1d16); color:#f6e7c4; border:2px solid #b8893e; border-radius:8px; padding:16px 18px; box-shadow:0 24px 50px -20px rgba(0,0,0,.7); }
.intel h3 { font:700 18px/1 var(--serif); color:#f2c14e; display:flex; justify-content:space-between; } .intel h3 span { font:400 12px var(--sans); color:#bfa77c; }
.units { display:grid; grid-template-columns:1fr 1fr; gap:6px 14px; margin-top:12px; }
.unit { display:grid; grid-template-columns:44px 1fr 46px; align-items:center; gap:6px; font-size:13px; } .unit .hp { height:8px; background:#1c1410; border:1px solid #6b5333; border-radius:4px; overflow:hidden; } .unit .hp i { display:block; height:100%; background:linear-gradient(90deg,#5b927f,#a8d08d); }
.unit .n { color:#d9c49a; text-align:right; font-variant-numeric:tabular-nums; } .unit.top .hp i { background:linear-gradient(90deg,#d9a43c,#f2c14e); }
.card2 { position:absolute; right:18px; top:66px; bottom:18px; width:400px; background:linear-gradient(180deg,#3a281d,#241811); color:#f6e7c4; border:2px solid #b8893e; border-radius:12px; overflow:hidden; box-shadow:0 30px 70px -20px rgba(0,0,0,.75); }
.card2 .art { height:150px; background:radial-gradient(ellipse at 70% 20%, rgba(242,193,78,.25), rgba(0,0,0,0) 60%), linear-gradient(160deg,#4a3324,#1c1410); background-size:cover; position:relative; border-bottom:2px solid #b8893e; }
.card2 .art::after { content:""; position:absolute; inset:0; background:linear-gradient(180deg,rgba(36,24,17,0) 45%,rgba(36,24,17,.95)); }
.card2 .nm { position:absolute; left:18px; bottom:12px; z-index:2; } .card2 .nm b { font:400 44px/1 var(--brush); color:#f2c14e; } .card2 .nm span { display:block; font-size:12.5px; color:#d9c49a; margin-top:4px; }
.card2 .badge { position:absolute; right:14px; top:14px; z-index:2; width:62px; height:62px; border-radius:50%; background:radial-gradient(circle at 35% 30%,#ffe08a,#c9922e 60%,#7a5216); color:#2b1d16; display:grid; place-items:center; text-align:center; font:900 11px/1.1 var(--serif); box-shadow:0 4px 12px rgba(0,0,0,.5); border:2px solid #fff3c4; }
.card2 .badge b { display:block; font-size:22px; }
.radar { display:flex; gap:12px; padding:12px 16px 0; align-items:center; }
.bars { flex:1; display:grid; gap:7px; } .bars .b em { display:block; font-style:normal; font:700 13px/1.2 var(--serif); color:#f6e7c4; } .bars .b { display:grid; grid-template-columns:96px 1fr 40px; gap:6px; align-items:center; font-size:12.5px; color:#d9c49a; }
.bars .b .t { height:8px; background:#1c1410; border:1px solid #6b5333; border-radius:4px; overflow:hidden; } .bars .b .t i { display:block; height:100%; background:linear-gradient(90deg,#d9a43c,#f2c14e); } .bars .b .r { text-align:right; color:#f2c14e; font-weight:700; }
.skills { padding:12px 16px 0; } .skills h4 { font:700 14px/1 var(--serif); color:#f2c14e; margin-bottom:8px; display:flex; justify-content:space-between; } .skills h4 span { font:400 11px var(--sans); color:#bfa77c; }
.slots { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; } .slot { aspect-ratio:1; border:1.5px solid #b8893e; border-radius:8px; background:#1c1410; display:grid; place-items:center; text-align:center; font-size:11.5px; line-height:1.25; padding:4px; color:#f6e7c4; }
.slot .g { font:400 22px/1 var(--brush); color:#f2c14e; display:block; margin-bottom:3px; } .slot.empty { border-style:dashed; color:#7d6a4a; }
.mount { position:absolute; left:0; right:0; bottom:0; height:90px; background:url(base/hangzhou.png) {OUTPOS}; background-size:1152px 720px; opacity:.35; filter:sepia(.6) contrast(1.1); -webkit-mask-image:linear-gradient(90deg, transparent, #000 30%, #000 70%, transparent); }
.rivals { padding:12px 16px 0; display:flex; gap:8px; } .rv { flex:1; text-align:center; padding:8px 0; border:1.5px solid #8e2c20; border-radius:6px; background:#2b1410; font:700 14px/1.1 var(--serif); } .rv small { display:block; font:700 10px var(--sans); color:#f2c14e; margin-top:3px; letter-spacing:.1em; }
.cfoot { position:absolute; left:16px; right:16px; bottom:12px; font-size:11px; color:#9c8a6a; }
"""
c2 = c2.replace("{OUTPOS}", f"{-(OUT[0] * .8 - 200):.0f}px {-(OUT[1] * .8 - 45):.0f}px")
page("m2a", territory("nationfull") + f"""
<div class="res"><span class="logo">江山图鉴</span><span class="it"><span class="ic">人</span>14.10 亿<span class="dim">常住人口</span></span><span class="it"><span class="ic">钱</span>3,268 元<span class="dim">每月可支配</span></span><span class="it"><span class="ic">产</span>245 元<span class="dim">每人每天创造</span></span></div>
<div class="pick"><h1>选择你的出生地</h1><p>你的家乡会成为你的「主城」：它的排名、邻居和对手都从这里展开</p>
<div class="search">⌕ 输入城市或县名…</div>
<div class="provs"><span class="pv">北京<small>1 城</small></span><span class="pv">广东<small>21 城</small></span><span class="pv">四川<small>21 城</small></span><span class="pv on">浙江<small>11 城</small></span><span class="pv">河南<small>17 城</small></span><span class="pv">更多…<small>34 省区市</small></span></div></div>
<div class="tag">方案二 · 首屏：像策略游戏选阵营</div>""", bg="nationfull", extra_css=c2)

top = zj[0]
units = "".join(f'<div class="unit{" top" if i == 0 else ""}"><span>{x["n"]}</span><span class="hp"><i style="width:{(x.get("pop") or 0) / top["pop"] * 100:.0f}%"></i></span><span class="n">{wan(x["pop"]) if x.get("pop") else "缺"}万</span></div>' for i, x in enumerate(zj[:11]))
page("m2b", territory("zhejiang", ZJ, fog=True) + f"""
<div class="res"><span class="logo">江山图鉴</span><span class="it" style="color:#f2c14e">全国 › 浙江</span><span class="dim">放大继续 → 城市</span></div>
<div class="flag" style="left:{zc[0]:.0f}px;top:{zc[1] + 10:.0f}px"><div class="pole"></div><div class="cloth">浙</div></div>
<div class="intel"><h3>浙江 · 省内 11 城 <span>按常住人口 · 2023</span></h3><div class="units">{units}</div>
<div class="note" style="color:#9c8a6a;margin-top:10px">条越长人越多。数字出自各市 2023 年统计公报</div></div>
<div class="tag">方案二 · 选省：疆域染色，城像兵力条</div>""", bg="zhejiang", extra_css=c2)

def pct(m): return (1 - (RK[m] - 1) / N[m]) * 100
VAL = {"pop": pop + "万", "inc": inc_m + "元/月", "pc": perday + "元/天", "gdp": gdp + "万亿", "growth": dpop + "万"}
bars = "".join(f'<div class="b"><span>{lab}<em>{VAL[m]}</em></span><span class="t"><i style="width:{pct(m):.0f}%"></i></span><span class="r">#{RK[m]}</span></div>' for lab, m in [("人口", "pop"), ("收入", "inc"), ("人均产出", "pc"), ("经济总量", "gdp"), ("人口增长", "growth")])
rivals = "".join(f'<span class="rv">{B[i]["n"]}<small>VS</small></span>' for i in hz["peers"][:4] if i in B)
page("m2c", f"""
<div class="res"><span class="logo">江山图鉴</span><span class="it" style="color:#f2c14e">全国 › 浙江 › 杭州</span><span class="dim">放大继续 → 区县</span></div>
<div class="card2"><div class="art"><div class="mount"></div>
<div class="badge"><div>经济<b>#{RK['gdp']}</b>全国</div></div><div class="nm"><b>杭州</b><span>浙江 · 地级市 · {pop} 万人 · 13 个区县</span></div></div>
<div class="radar"><div class="bars">{bars}</div></div>
<div class="skills"><h4>宝藏 <span>集齐解锁这座城的印</span></h4><div class="slots">
<div class="slot"><span class="g">遗</span>杭州西湖</div><div class="slot"><span class="g">遗</span>良渚古城</div><div class="slot"><span class="g">学</span>浙江大学</div><div class="slot empty">还有 9 处<br>等你点亮</div></div></div>
<div class="skills"><h4>对手 <span>同量级的城，点一下开打</span></h4></div><div class="rivals">{rivals}</div>
<div class="skills"><h4>领地 <span>13 个区县</span></h4><div style="display:flex;flex-wrap:wrap;gap:6px">{''.join(f'<span style="border:1px solid #6b5333;border-radius:4px;padding:3px 8px;font-size:12px;color:#d9c49a">{c[1]}</span>' for c in counties)}</div></div>
<div class="cfoot">条是全国排位：越满越靠前（{N['pop']} 座有数的城里比）。原句和出处点数字查看</div></div>
<div class="tag">方案二 · 城市：角色卡，排名做成能力条</div>""", bg="hangzhou", extra_css=c2)

# ---------------------------------------------------------------- 方案三 游记
c3 = """
.mist { position:absolute; inset:0; background:radial-gradient(ellipse 60% 70% at 62% 50%, rgba(244,236,217,0) 0%, rgba(244,236,217,.55) 55%, rgba(244,236,217,.95) 85%); }
.title3 { position:absolute; left:120px; top:120px; writing-mode:vertical-rl; font:400 92px/1.15 var(--brush); color:var(--ink); letter-spacing:.12em; }
.ask3 { position:absolute; left:270px; top:150px; writing-mode:vertical-rl; font:400 20px/2 var(--serif); color:var(--ink2); height:420px; }
.line3 { position:absolute; left:120px; bottom:150px; width:420px; }
.line3 .in { font:400 22px/1 var(--serif); color:var(--ink3); padding-bottom:12px; border-bottom:2px solid var(--ink); }
.line3 .hint { margin-top:12px; font-size:14px; color:var(--ink2); }
.seal3 { position:absolute; left:206px; top:560px; width:54px; height:54px; font-size:22px; line-height:1.05; text-align:center; transform:rotate(-4deg); }
.thin { position:absolute; left:18px; top:14px; background:rgba(244,236,217,.9); padding:8px 12px; border-radius:4px; font:400 14px/1 var(--serif); color:var(--ink2); letter-spacing:.1em; }
.thin b { color:var(--accent); font-weight:600; }
.big3 { position:absolute; font:400 120px/1 var(--brush); color:var(--ink); letter-spacing:.15em; text-shadow:0 0 30px #efe4ca; }
.tiba { position:absolute; writing-mode:vertical-rl; font:400 17px/2.1 var(--serif); color:var(--ink); }
.tiba .s { color:var(--accent); font-weight:600; } .tiba small { font-size:12px; color:var(--ink3); display:block; }
.jian { position:absolute; width:300px; background:#fbf6ea; border:1px solid rgba(58,46,38,.28); box-shadow:0 18px 40px -18px rgba(0,0,0,.5); padding:18px 18px 14px; border-radius:2px; }
.jian::before { content:""; position:absolute; inset:5px; border:1px solid rgba(178,58,43,.25); pointer-events:none; }
.jian h2 { font:400 40px/1 var(--brush); display:flex; align-items:center; gap:10px; } .jian h2 .seal { width:30px; height:30px; font-size:14px; }
.jian .l { display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px dotted var(--rule); padding:7px 0; font-size:13.5px; color:var(--ink2); }
.jian .l b { font:700 20px/1 var(--serif); color:var(--ink); } .jian .l b small { font:400 11px var(--sans); color:var(--ink3); margin-left:2px; }
.jian .pg { display:flex; justify-content:space-between; margin-top:10px; font-size:12.5px; color:var(--river); }
.strip { position:absolute; left:50%; bottom:18px; transform:translateX(-50%); display:flex; gap:10px; align-items:center; }
.strip span { background:rgba(251,246,234,.92); border:1px solid var(--rule); border-radius:18px; padding:7px 14px; font:500 14px var(--serif); }
.strip i { font-style:normal; font-size:12.5px; color:var(--ink2); background:rgba(244,236,217,.92); padding:6px 10px; border-radius:4px; }
"""
page("m3a", f"""<div class="mist"></div>
<div class="title3">你从哪儿来</div>
<div class="ask3">千里江山，三百三十八座城。说出你的家乡，从那里看起。</div>
<span class="seal seal3">图<br>鉴</span>
<div class="line3"><div class="in">写下城名或县名……</div><div class="hint">不注册，不定位。也可以直接拖动地图，随便走走。</div></div>
<div class="tag">方案三 · 首屏：整幅画就是封面，没有按钮栏</div>""", bg="nationfull", extra_css=c3)

page("m3b", mask_svg("zhejiang", ZJ, mist="rgba(239,228,202,.78)", stroke="#2b231d", sw=1.6) + f"""
<div class="thin">全国 · <b>浙江</b></div>
<div class="big3" style="left:1040px;top:150px">浙江</div>
<div class="tiba" style="left:1250px;top:330px;height:420px">十一座城。<br>人最多是<span class="s">杭州</span>，一千二百五十二万。<br>人最少是<span class="s">舟山</span>，一百一十七万。<small>据各市二〇二三年统计公报</small></div>
<div class="tag">方案三 · 选省：字直接写在地图留白处，像画上的题跋</div>""", bg="zhejiang", extra_css=c3)

jx, jy = hp[0] + 120, hp[1] - 260
nb = [B[i]["n"] for i in hz["peers"][:4] if i in B]
page("m3c", f"""
<svg class="ov" viewBox="0 0 1440 900"><path d="M{hp[0]:.0f} {hp[1]:.0f} C {hp[0] + 40:.0f} {hp[1] - 90:.0f}, {jx - 30:.0f} {jy + 160:.0f}, {jx:.0f} {jy + 140:.0f}" fill="none" stroke="#b23a2b" stroke-width="1.6" stroke-dasharray="1 0"/><circle cx="{hp[0]:.0f}" cy="{hp[1]:.0f}" r="6" fill="#b23a2b"/></svg>
<div class="thin">全国 · 浙江 · <b>杭州</b></div>
<div class="jian" style="left:{jx:.0f}px;top:{jy:.0f}px"><h2><span class="seal">杭</span>杭州</h2>
<div class="l">常住人口<b>{pop}<small>万</small></b></div><div class="l">每人每月可支配<b>{inc_m}<small>元</small></b></div><div class="l">经济总量<b>{gdp}<small>万亿</small></b></div>
<div class="pg"><span>一 / 四　人</span><span>翻页 › 宝藏 · 区县 · 比一比</span></div></div>
<div class="strip"><i>相似的城</i>{''.join(f'<span>{n}</span>' for n in nb)}</div>
<div class="tag">方案三 · 城市：一张小笺贴在城旁边，地图始终是主角</div>""", bg="hangzhou", extra_css=c3)

# ---------------------------------------------------------------- phone frames (city), one per direction
ph_bg = f"background-image:url(base/hangzhou.png);background-size:1440px 900px;background-position:{-(hp[0] - 187):.0f}px {-(hp[1] - 230):.0f}px"
pc = """
.mapbg { position:absolute; left:0; right:0; top:0; height:470px; }
.sheet { position:absolute; left:0; right:0; bottom:0; top:390px; border-radius:18px 18px 0 0; padding:20px 18px; }
.grab { width:40px; height:4px; border-radius:2px; background:rgba(58,46,38,.25); margin:-10px auto 12px; }
.pc-crumb { position:absolute; left:12px; top:12px; font:500 13px/1 var(--sans); background:rgba(244,236,217,.94); border:1px solid var(--rule); border-radius:16px; padding:8px 12px; }
"""
page("p1", f"""<div class="mapbg" style="{ph_bg}"></div><div class="pc-crumb">全国 › 浙江 › <b>杭州</b></div>
<div class="sheet" style="background:var(--leaf);box-shadow:0 -10px 30px -12px rgba(0,0,0,.4)"><div class="grab"></div>
<div class="ph" style="display:flex;gap:12px"><span class="seal" style="width:48px;height:48px;font-size:24px">杭</span><div><h2 style="font:900 28px/1.1 var(--serif)">杭州</h2><div style="font-size:12.5px;color:var(--ink2)">浙江 · 地级市 · 13 个区县</div></div></div>
<div class="big5" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px">
<div class="stat"><div class="k">常住人口</div><div class="v" style="font-size:21px">{pop}<small>万</small></div>{rkbar('pop')}</div>
<div class="stat"><div class="k">每人每月可支配</div><div class="v" style="font-size:21px">{inc_m}<small>元</small></div>{rkbar('inc')}</div></div>
<div class="h3">宝藏点 <span>世界遗产</span></div><div class="stamps">{''.join(f'<span class="stp"><span class="seal">遗</span>{s[1]}</span>' for s in whs)}</div></div>
<div class="tag" style="right:10px;bottom:10px">方案一 · 手机</div>""", phone=True, extra_css=c1 + pc)

page("p2", f"""<div class="mapbg" style="{ph_bg}"></div><div class="pc-crumb" style="background:#2b1d16;color:#f2c14e;border-color:#b8893e">全国 › 浙江 › 杭州</div>
<div class="card2" style="left:0;right:0;top:380px;bottom:0;width:auto;border-radius:16px 16px 0 0"><div class="art" style="height:96px">
<div class="badge" style="width:54px;height:54px"><div>经济<b style="font-size:18px">#{RK['gdp']}</b></div></div><div class="nm"><b style="font-size:36px">杭州</b><span>{pop} 万人 · 13 个区县</span></div></div>
<div class="radar"><div class="bars">{bars}</div></div>
<div class="skills"><h4>宝藏 <span>集齐解锁城印</span></h4><div class="slots"><div class="slot"><span class="g">遗</span>杭州西湖</div><div class="slot"><span class="g">遗</span>良渚古城</div><div class="slot"><span class="g">学</span>浙江大学</div><div class="slot empty">+9</div></div></div></div>
<div class="tag" style="right:10px;bottom:10px">方案二 · 手机</div>""", phone=True, extra_css=c2 + pc)

page("p3", f"""<div class="mapbg" style="{ph_bg};height:812px"></div>
<div class="thin" style="left:14px;top:14px">全国 · 浙江 · <b>杭州</b></div>
<div class="jian" style="left:20px;right:20px;width:auto;bottom:24px"><h2><span class="seal">杭</span>杭州</h2>
<div class="l">常住人口<b>{pop}<small>万</small></b></div><div class="l">每人每月可支配<b>{inc_m}<small>元</small></b></div><div class="l">经济总量<b>{gdp}<small>万亿</small></b></div>
<div class="pg"><span>一 / 四　人</span><span>左右滑 › 宝藏 · 区县 · 比一比</span></div></div>
<div class="tag" style="right:10px;top:10px;bottom:auto">方案三 · 手机</div>""", phone=True, extra_css=c3 + pc)
print("ok", RK, N)
