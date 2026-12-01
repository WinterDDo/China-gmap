// Clean map pictures (no interface) at four camera positions, plus projected outlines so mockups can draw on them.
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const [url, out] = process.argv.slice(2); const b = await chromium.launch(); const errs = [];
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' })).newPage();
  p.on('pageerror', e => errs.push(String(e).slice(0, 200)));
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(7000);
  await p.addStyleTag({ content: '.lang-note{display:none!important} .ixhide .app > :not(canvas){display:none!important} .ixnofx .app canvas.fxc{visibility:hidden!important}' });
  const geo = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
  const snap = async (name, opts = {}) => {
    await p.evaluate(o => { document.documentElement.classList.add('ixhide'); document.documentElement.classList.toggle('ixnofx', !!o.nofx); }, opts);
    await p.waitForTimeout(opts.wait || 1200);
    await p.screenshot({ path: `${out}/${name}.png` });
    const view = await p.evaluate(() => { const a = window.__ix.APPS()[0], r = a.canvas.getBoundingClientRect(); return { ...a.view, k: r.width / a.cfg.w, x0: r.x, y0: r.y }; });
    const P = ([x, y]) => [view.x0 + (x * view.s + view.ox) * view.k, view.y0 + (y * view.s + view.oy) * view.k];
    const path = rings => rings.map(poly => poly.map(ring => { let d = '', last = null; ring.forEach((pt, i) => { const q = P(pt); if (last && Math.hypot(q[0] - last[0], q[1] - last[1]) < 1.2 && i < ring.length - 1) return; d += (d ? 'L' : 'M') + q[0].toFixed(1) + ' ' + q[1].toFixed(1); last = q; }); return d + 'Z'; }).join('')).join('');
    const provs = {}; for (const pr of geo.provinces) provs[pr.id] = { name: pr.name, d: path(pr.rings), c: P(pr.lc || pr.c) };
    fs.writeFileSync(`${out}/${name}.json`, JSON.stringify({ view, provs, nation: path(geo.nation) }));
    await p.evaluate(() => document.documentElement.classList.remove('ixhide', 'ixnofx'));
  };
  // 1. nation, nothing selected
  await p.evaluate(() => { const ix = window.__ix, a = ix.APPS()[0]; ix.S().city = null; ix.renderPanels(false); const keep = { ...a.home }; ix.layout(a, true); a.view = { ...a.home }; ix.full(a); });
  await snap('nation', { nofx: false, wait: 2000 });
  // 2. Zhejiang filling the map area left of a panel
  await p.evaluate(g => { const ix = window.__ix, a = ix.APPS()[0]; const zj = g; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const poly of zj) for (const ring of poly) for (const [x, y] of ring) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    const area = [0, 48, 1000, 852], s = Math.min(area[2] * .78 / (x1 - x0), area[3] * .78 / (y1 - y0));
    a.view = { s, ox: area[0] + area[2] / 2 - (x0 + x1) / 2 * s, oy: area[1] + area[3] / 2 - (y0 + y1) / 2 * s }; ix.full(a); }, geo.provinces.find(x => x.id === '330000').rings);
  await snap('zhejiang', { nofx: true, wait: 2500 });
  // 3. Hangzhou, the city view
  await p.evaluate(() => window.__ix.selectCity('330100', true)); await p.waitForTimeout(2500);
  await snap('hangzhou', { nofx: true, wait: 1500 });
  // 4. a county: Chun'an (Thousand Island Lake)
  const hit = await p.$('[data-dcounty="330127"]'); console.log('county button', !!hit);
  if (hit) { await hit.click(); await p.waitForTimeout(2500); await snap('chunan', { nofx: true, wait: 1500 }); }
  console.log('errors', errs); await b.close(); })();
