/* 古人与我 (tools/person_pages.py writes the page; this is its script). Three panels: that year, my cities, situations.
   "My cities" live in this browser only (localStorage BEEN_KEY, owner's decision of 2026-12-05); nothing is sent. */
(function () {
  var d = document, D = JSON.parse(d.getElementById("hub-data").textContent), P = D.people, C = D.cities, NS = "http://www.w3.org/2000/svg";
  var $ = function (s, r) { return (r || d).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || d).querySelectorAll(s)); };
  var up = location.pathname.replace(/[^/]*\/[^/]*\/[^/]*$/, ""), lang = EN ? "en" : "zh";
  function href(id) { return up + lang + "/person/" + id + "/"; }
  function yw(y) { return y > 0 ? String(y) : EN ? (-y) + " BC" : "前" + (-y); }
  function el(tag, attrs, parent) { var e = d.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  /* ---------- tabs: one panel at a time; the address says which ---------- */
  function show(tab, sit) {
    $$("[data-panel]").forEach(function (p) { p.hidden = p.dataset.panel !== tab; });
    $$("[data-tab]").forEach(function (a) { a.setAttribute("aria-selected", a.dataset.tab === tab ? "true" : "false"); });
    if (tab === "sit") pickSit(sit || pickSit.cur || $("[data-sit]").dataset.sit);
  }
  function fromHash() { var h = location.hash.slice(1); if (/^sit-/.test(h)) { show("sit", h.slice(4)); setTimeout(function () { $("#sit").scrollIntoView(); }, 0); } else show(h === "been" || h === "sit" ? h : "year"); }
  $$("[data-tab]").forEach(function (a) { a.addEventListener("click", function (e) { e.preventDefault(); history.replaceState(null, "", "#" + a.dataset.tab); show(a.dataset.tab); }); });

  /* ---------- that year ---------- */
  var slider = $("[data-slider]"), yrB = $("[data-yr]"), yrSub = $("[data-yr-sub]"), alive = $("[data-alive]"), dots = $("[data-dots]");
  function whereIn(p, y) {        // [city, how]: "at" a record covering the year, "last" the last record before it
    var st = p[6], at = null, last = null;
    for (var i = 0; i < st.length; i++) { var s = st[i]; if (s[1] == null) continue; var e = s[2] == null ? s[1] : s[2];
      if (s[1] <= y && y <= e) at = s; if (s[1] <= y && (!last || s[1] >= last[1])) last = s; }
    return at ? [at[0], "at", at[1]] : last ? [last[0], "last", last[1]] : null; }
  function year(y) {
    y = Math.round(+y); slider.value = y; yrB.textContent = EN ? (y > 0 ? y + " AD" : -y + " BC") : (y > 0 ? "公元 " + y + " 年" : "公元前 " + (-y) + " 年");
    var rows = [], pts = [];
    P.forEach(function (p) { if (p[2] == null || p[3] == null || y < p[2] || y > p[3]) return; var w = whereIn(p, y), age = y - p[2] - (p[2] < 0 && y > 0 ? 1 : 0);
      rows.push("<li><a href=\"" + href(p[0]) + "\"><b>" + esc(p[1]) + "</b><span>" + (EN ? "about " + age : "约 " + age + " 岁") + (p[4] ? " · " + esc(p[4]) : "") + "</span><em>" +
        (w ? (w[1] === "at" ? (EN ? "in " : "在") + esc(C[w[0]][0]) : (EN ? "last recorded in " + esc(C[w[0]][0]) + " (" + yw(w[2]) + ")" : "上次记在" + esc(C[w[0]][0]) + "（" + yw(w[2]) + "）")) : (EN ? "not yet in the records" : "史料还没记下行踪")) + "</em></a></li>");
      if (w) pts.push([w[0], p[1], w[1]]); });
    yrSub.textContent = rows.length ? (EN ? rows.length + " of them alive" : "这 100 位里有 " + rows.length + " 位在世") : (EN ? "None of the hundred alive this year" : "这 100 位里，这一年没有人在世");
    alive.innerHTML = rows.join("");
    while (dots.firstChild) dots.removeChild(dots.firstChild);
    var boxes = [];             // a name is written only where it does not cover another (best known first)
    pts.forEach(function (q) { var c = C[q[0]]; if (!c) return;
      el("circle", { cx: c[1], cy: c[2], r: 60, "class": "pd" + (q[2] === "at" ? "" : " last") }, dots);
      var w = q[1].length * (EN ? 70 : 130), x = c[1] + 60, y = c[2] + 45;
      if (boxes.some(function (b) { return x < b[0] + b[2] && b[0] < x + w && Math.abs(y - b[1]) < 150; })) return;
      boxes.push([x, y, w]); var t = el("text", { x: x, y: y, "class": "pl" }, dots); t.textContent = q[1]; });
    try { history.replaceState(null, "", "?y=" + y + location.hash); } catch (e) { }
  }
  slider.addEventListener("input", function () { year(slider.value); });
  $$("[data-era]").forEach(function (b) { b.addEventListener("click", function () { year(b.dataset.era); }); });

  /* ---------- my cities ---------- */
  var q = $("[data-q]"), sugg = $("[data-sugg]"), mine = $("[data-mine]"), match = $("[data-match]"), myDots = $("[data-mydots]"), route = $("[data-route]");
  var QUICK = ["110000", "310000", "330100", "610100", "510100", "320100", "440100", "420100"], best = null;
  function get() { try { var a = JSON.parse(localStorage.getItem(BEEN_KEY) || "[]"); return Array.isArray(a) ? a.filter(function (x) { return C[x]; }) : []; } catch (e) { return []; } }
  function set(a) { try { localStorage.setItem(BEEN_KEY, JSON.stringify(a)); } catch (e) { } }
  function toggle(id) { var b = get(), i = b.indexOf(id); if (i >= 0) b.splice(i, 1); else b.push(id); set(b); drawMine(); }
  function drawMine() {
    var b = get();
    var quick = QUICK.filter(function (id) { return b.indexOf(id) < 0; });     // the big cities stay one tap away
    mine.innerHTML = b.map(function (id) { return "<button type=\"button\" class=\"chip on\" data-rm=\"" + id + "\" aria-label=\"" + esc(C[id][0]) + (EN ? ", remove" : "，去掉") + "\">" + esc(C[id][0]) + " <i aria-hidden=\"true\">×</i></button>"; }).join("") +
      (quick.length ? "<span class=\"hint\">" + (b.length ? (EN ? "More:" : "还有：") : (EN ? "Or tap one:" : "或者直接点：")) + "</span>" + quick.map(function (id) { return "<button type=\"button\" class=\"chip\" data-add=\"" + id + "\">" + esc(C[id][0]) + "</button>"; }).join("") : "");
    while (myDots.firstChild) myDots.removeChild(myDots.firstChild);
    b.forEach(function (id) { var c = C[id]; el("circle", { cx: c[1], cy: c[2], r: 46, "class": "my" }, myDots); });
    var res = P.map(function (p) { var cs = {}; p[6].forEach(function (s) { cs[s[0]] = 1; }); p[7].forEach(function (x) { cs[x] = 1; });
      return [p, b.filter(function (id) { return cs[id]; })]; }).filter(function (r) { return r[1].length; });
    res.sort(function (a, z) { return z[1].length - a[1].length; });        // ties keep the fame order
    best = res[0] || null;
    match.innerHTML = res.slice(0, 6).map(function (r) { return "<li><a href=\"" + href(r[0][0]) + "\"><b>" + esc(r[0][1]) + "</b><span>" + (EN ? r[1].length + (r[1].length > 1 ? " cities" : " city") + " in common" : "共 " + r[1].length + " 座") +
      "</span><em>" + r[1].map(function (id) { return esc(C[id][0]); }).join(EN ? ", " : "、") + "</em></a></li>"; }).join("") ||
      (b.length ? "<li class=\"none\">" + (EN ? "None of the hundred is recorded in these cities yet." : "这 100 位的记载里，还没有到过这几座城的。") + "</li>" : "");
    while (route.firstChild) route.removeChild(route.firstChild);
    if (best) { var st = best[0][6].filter(function (s) { return C[s[0]]; }), dd = "";
      st.forEach(function (s, i) { var c = C[s[0]]; dd += (i ? "L" : "M") + c[1] + "," + c[2]; });
      el("path", { d: dd, "class": "rl halo" }, route); el("path", { d: dd, "class": "rl" }, route); }
    $("[data-share-row]").hidden = !best; $("[data-shared]").textContent = "";
  }
  function shareLine() { return EN ? "Of the cities I have been to, " + best[0][1] + " went to " + best[1].length + ": " + best[1].map(function (id) { return C[id][0]; }).join(", ") + ". And you?"
    : "我去过的城里，有 " + best[1].length + " 座" + best[0][1] + "也到过：" + best[1].map(function (id) { return C[id][0]; }).join("、") + "。你呢？"; }
  $("[data-share]").addEventListener("click", function () { if (!best) return; var t = shareLine(), u = location.origin + location.pathname + "#been", out = $("[data-shared]");
    window.jsCount && window.jsCount("share");
    if (navigator.share) { navigator.share({ text: t, url: u }).catch(function () { }); return; }
    try { navigator.clipboard.writeText(t + " " + u).then(function () { out.textContent = EN ? "Copied" : "已复制"; }); } catch (e) { out.textContent = t + " " + u; } });
  function suggest() {
    var s = q.value.trim().toLowerCase(); if (!s) { sugg.innerHTML = ""; return; }
    var hits = Object.keys(C).filter(function (id) { var c = C[id]; return c[3].indexOf(s) === 0 || c[0].toLowerCase().indexOf(s) === 0 || c[4].toLowerCase().indexOf(s) === 0; }).slice(0, 8);
    sugg.innerHTML = hits.map(function (id) { return "<li><button type=\"button\" data-add=\"" + id + "\">" + esc(C[id][0]) + "</button></li>"; }).join("") || "<li class=\"none\">" + (EN ? "No such city" : "没找到这座城") + "</li>";
  }
  q.addEventListener("input", suggest);
  q.addEventListener("keydown", function (e) { if (e.key === "Enter") { var b = $("[data-add]", sugg); if (b) b.click(); } });
  d.addEventListener("click", function (e) { var a = e.target.closest && e.target.closest("[data-add],[data-rm]"); if (!a) return;
    var id = a.dataset.add || a.dataset.rm; if (a.dataset.add && get().indexOf(id) >= 0) { q.value = ""; sugg.innerHTML = ""; return; }
    toggle(id); if (a.dataset.add) { q.value = ""; sugg.innerHTML = ""; } });   // nothing is sent: the cities stay in this browser (owner, 2026-12-05)

  /* ---------- situations ---------- */
  function pickSit(k) { pickSit.cur = k; $$("[data-sit]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.sit === k ? "true" : "false"); });
    $$("[data-sitlist]").forEach(function (l) { l.hidden = l.dataset.sitlist !== k; }); }
  $$("[data-sit]").forEach(function (b) { b.addEventListener("click", function () { history.replaceState(null, "", "#sit-" + b.dataset.sit); pickSit(b.dataset.sit); }); });

  var y0 = +(new URLSearchParams(location.search).get("y") || slider.value);
  year(isFinite(y0) ? Math.max(+slider.min, Math.min(+slider.max, y0)) : slider.value);
  drawMine(); fromHash(); window.addEventListener("hashchange", fromHash);
})();
