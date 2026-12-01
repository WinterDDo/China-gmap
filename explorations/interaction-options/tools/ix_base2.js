// Full-width national map for a first screen: scaled so the painted land fills the width (no edge of the picture shows).
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const [url, out, geoF] = process.argv.slice(2); const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' })).newPage();
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(7000);
  await p.addStyleTag({ content: '.lang-note{display:none!important} .app > :not(canvas){display:none!important}' });
  await p.evaluate(() => { const ix = window.__ix, a = ix.APPS()[0]; ix.S().city = null; ix.renderPanels(false); ix.layout(a, true); const s = 1440 / 6167; a.view = { s, ox: 0, oy: (900 - 4995 * s) / 2 + 40 }; ix.full(a); });
  await p.waitForTimeout(2500); await p.screenshot({ path: `${out}/nationfull.png` });
  const geo = JSON.parse(fs.readFileSync(geoF, 'utf8'));
  const view = await p.evaluate(() => { const a = window.__ix.APPS()[0], r = a.canvas.getBoundingClientRect(); return { ...a.view, k: r.width / a.cfg.w, x0: r.x, y0: r.y }; });
  const P = ([x, y]) => [view.x0 + (x * view.s + view.ox) * view.k, view.y0 + (y * view.s + view.oy) * view.k];
  const path = rings => rings.map(poly => poly.map(ring => { let d = '', last = null; ring.forEach((pt, i) => { const q = P(pt); if (last && Math.hypot(q[0] - last[0], q[1] - last[1]) < 1.2 && i < ring.length - 1) return; d += (d ? 'L' : 'M') + q[0].toFixed(1) + ' ' + q[1].toFixed(1); last = q; }); return d + 'Z'; }).join('')).join('');
  const provs = {}; for (const pr of geo.provinces) provs[pr.id] = { name: pr.name, d: path(pr.rings), c: P(pr.lc || pr.c) };
  fs.writeFileSync(`${out}/nationfull.json`, JSON.stringify({ view, provs }));
  await b.close(); })();
