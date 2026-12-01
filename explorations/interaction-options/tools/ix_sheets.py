# Four comparison sheets: today's problems, then one per direction.
import os, sys
IX = sys.argv[1]
CSS = """@import url("../fonts/fonts.css");
* { box-sizing:border-box; margin:0; padding:0; }
body { width:1600px; background:#efe4ca; color:#2b231d; font:400 16px/1.6 "Noto Sans SC",sans-serif; padding:36px 40px 40px; }
h1 { font:900 40px/1.2 "Noto Serif SC",serif; display:flex; align-items:baseline; gap:16px; } h1 small { font:400 20px "Noto Serif SC",serif; color:#5d4e40; }
.lead { font:400 19px/1.7 "Noto Serif SC",serif; margin:10px 0 18px; color:#2b231d; max-width:1500px; }
.meta { display:flex; gap:14px; margin-bottom:22px; } .meta div { flex:1; background:#f4ecd9; border:1px solid rgba(58,46,38,.18); border-radius:8px; padding:12px 16px; font-size:15px; } .meta b { display:block; font:600 14px "Noto Serif SC",serif; color:#b23a2b; margin-bottom:4px; }
.grid { display:grid; grid-template-columns:760px 760px; gap:18px 20px; }
figure { position:relative; } figure img { display:block; width:100%; border-radius:6px; box-shadow:0 10px 30px -16px rgba(0,0,0,.5); border:1px solid rgba(58,46,38,.2); }
figcaption { display:flex; gap:10px; align-items:baseline; font:600 17px/1.4 "Noto Serif SC",serif; margin-bottom:8px; } figcaption .n { display:inline-grid; place-items:center; width:28px; height:28px; border-radius:50%; background:#b23a2b; color:#fbf1e4; font:700 15px "Noto Sans SC"; flex:none; } figcaption span.t { font:400 14.5px/1.5 "Noto Sans SC",sans-serif; color:#5d4e40; }
.row2 { display:grid; grid-template-columns:760px 260px 1fr; gap:20px; align-items:start; }
.side { background:#f4ecd9; border:1px solid rgba(58,46,38,.18); border-radius:8px; padding:16px 18px; font-size:15px; line-height:1.75; } .side h3 { font:600 17px "Noto Serif SC",serif; margin-bottom:6px; } .side li { margin-left:18px; }
.ring { position:absolute; width:46px; height:46px; border:4px solid #b23a2b; border-radius:50%; transform:translate(-50%,-50%); box-shadow:0 0 0 3px rgba(251,241,228,.8); }
.ringt { position:absolute; transform:translate(-50%,0); background:#b23a2b; color:#fbf1e4; font:600 14px "Noto Sans SC"; padding:4px 10px; border-radius:4px; white-space:nowrap; }
"""
def fig(n, title, text, img, extra=""):
    return f'<figure><figcaption><span class="n">{n}</span><span>{title}<br><span class="t">{text}</span></span></figcaption><div style="position:relative"><img src="{img}">{extra}</div></figure>'
def sheet(name, body):
    open(os.path.join(IX, name + ".html"), "w", encoding="utf-8").write(f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')

W = 760 / 1440
sheet("s0", f"""<h1>现在的样子 <small>2026-12-01 在公测版上录的</small></h1>
<p class="lead">你说的四件事我都复现了，还多找到一件。下面四张是现在网站真实的样子。</p>
<div class="grid">
{fig(1, "打开网站：画还没铺开，蓝线先出来了", "开场 1.6 秒：画卷从右往左展开，但「人从哪来」的蓝线在空白纸上先画好了；顶上的数字在跳。就是你截到的那一帧。", "now/open.png")}
{fig(2, "点空地：没有反应", "在内蒙古、西藏、青海的空地上点，右边还是上海，什么都没变。现在只有点到城才有反应，没有「省」这一层。", "now/click.png", f'<span class="ring" style="left:{560 * W:.0f}px;top:{260 * W:.0f}px"></span><span class="ringt" style="left:{560 * W:.0f}px;top:{260 * W + 30:.0f}px">点这里</span>')}
{fig(3, "放大到头：地形糊了，也没有下一级", "滚轮放大到最大，山水变成一片模糊的色块，城市牌子变灰；不会出现区县。区县只在点开一座城以后才画。", "now/zoom.png")}
{fig(4, "手机：两个弹窗叠在一起", "「你从哪儿来？」和语言提示同时出现，盖住了「先随便逛逛」。桌面上则根本没有「你从哪儿来」。", "now/phone.png") .replace('<img src="now/phone.png">', '<img src="now/phone.png" style="width:300px">')}
</div>
<div class="side" style="margin-top:22px"><h3>不管选哪套，这三条都会做到</h3><ul>
<li><b>点哪都有反应，一层层往下拆</b>：点到城 → 这座城；点到空地 → 它所在的省；点到海 → 回全国。顶上一直有一条「全国 › 浙江 › 杭州」，点哪一级就退回哪一级。</li>
<li><b>放大就是往下走</b>：滚轮放大，全国 → 省 → 城 → 区县一级级出来；放大后的山水要换更细的画，不能糊。</li>
<li><b>不突然冒东西</b>：先把画铺开，再问「你从哪儿来」；人口流向的线只在你点「人从哪来」时一笔一笔画出来；同一时间只出一个弹窗。</li></ul></div>""")

opts = [
 ("s1", "方案一「册页」", "像翻一本精装地图册", "保留现在的样子，把它做精：首屏先问你从哪儿来；省和城都用同一种「册页」，大字、印章、数字带排名刻度；宝藏点像收藏的印。",
  [("感觉", "安静、讲究、像博物馆的图录"), ("适合", "想认真看数字、看出处的人"), ("改动", "最小：在现在的基础上补省一级、改版面")],
  [("打开网站", "画铺开后，中间问「你从哪儿来」；也可以直接点地图上的省", "out/m1a.png"),
   ("点浙江任意一处", "其它省退进云雾，浙江描朱边；右边是「浙江」这一页：省里 11 座城排一排，下面是隔壁省", "out/m1b.png"),
   ("点杭州", "顶上是杭州的形状小景；四个数字各带「全国第几」的刻度；下面是宝藏点和 13 个区县", "out/m1c.png")], "out/p1.png"),
 ("s2", "方案二「沙盘」", "像玩一局策略游戏", "地图是沙盘：省是领地，选中的省亮金边、其它省蒙上战争迷雾；城是一张角色卡，排名做成能力条，世界遗产是要集齐的宝藏，同量级的城是「对手」。",
  [("感觉", "热闹、有成就感，游戏味最重"), ("适合", "第一次来、想玩一玩、爱分享的人"), ("改动", "最大：整套界面换成深色游戏面板")],
  [("打开网站", "各省染上领地色，中间是「选择你的出生地」，像开局选阵营", "out/m2a.png"),
   ("点浙江任意一处", "浙江亮金边、插上「浙」字旗，别的省进迷雾；左下是省内 11 城，像兵力条", "out/m2b.png"),
   ("点杭州", "角色卡：经济全国第 9 的金徽章，五条能力条，宝藏格子（还有 9 处没点亮），对手和领地", "out/m2c.png")], "out/p2.png"),
 ("s3", "方案三「游记」", "像看一幅长卷", "界面减到最少，画就是主角：首屏是整幅江山加一行竖写的问句；选中的省，字直接写在画的留白里，像题跋；城市的信息是一张贴在城边的小笺，翻页看更多。",
  [("感觉", "沉浸、有电影感，最「千里江山」"), ("适合", "随便逛、看风景、拍图发朋友圈的人"), ("改动", "中等：去掉大面板，信息改成画上的字和小笺")],
  [("打开网站", "满屏是画，没有按钮栏；左边竖写「你从哪儿来」，下面一条横线写城名", "out/m3a.png"),
   ("点浙江任意一处", "别的省淡成雾，浙江留在画上；右边留白处写「浙江」和两行题跋", "out/m3b.png"),
   ("点杭州", "一张小笺贴在杭州旁边，三个数字；翻页看宝藏、区县、比一比；底下是相似的城", "out/m3c.png")], "out/p3.png"),
]
for name, title, sub, lead, meta, frames, phone in opts:
    m = "".join(f"<div><b>{k}</b>{v}</div>" for k, v in meta)
    f = "".join(fig(i + 1, t, d, img) for i, (t, d, img) in enumerate(frames[:2]))
    t3, d3, i3 = frames[2]
    sheet(name, f"""<h1>{title} <small>{sub}</small></h1><p class="lead">{lead}</p><div class="meta">{m}</div>
<div class="grid">{f}</div>
<div class="row2" style="margin-top:18px">{fig(3, t3, d3, i3)}{fig(4, "手机上", "同一座城", phone)}
<div class="side"><h3>都是真数据</h3>人口、收入、排名出自杭州市和浙江各市 2023 年统计公报；世界遗产出自联合国教科文组织名录。画面是在现在的地图上做的样稿，点不动。</div></div>""")
print("ok")
