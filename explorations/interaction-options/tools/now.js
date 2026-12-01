// The website as it is today, frame by frame: desktop first open, a click on empty land, zoom to the limit, a city; phone first screen.
const { chromium, devices } = require('playwright');
(async () => { const [url, out] = process.argv.slice(2); const b = await chromium.launch(); const errs = [];
  let ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' }), p = await ctx.newPage();
  p.on('pageerror', e => errs.push(String(e).slice(0, 200)));
  await p.goto(url, { waitUntil: 'domcontentloaded' });
  const t0 = Date.now(); let n = 0;
  while (Date.now() - t0 < 5000) { await p.screenshot({ path: `${out}/d-open-${String(n).padStart(2, '0')}-${Date.now() - t0}ms.png` }); n++; await p.waitForTimeout(250); }
  await p.waitForTimeout(3000); await p.evaluate(() => { const x = document.querySelector('.lang-note'); if (x) x.remove(); });
  await p.screenshot({ path: `${out}/d-settled.png` });
  const info = await p.evaluate(() => { const a = window.__jsatlas; return a ? Object.keys(a).slice(0, 40) : null; }); console.log('hook', info);
  // click empty land: Inner Mongolia desert, away from cities (screen coords on the settled 1440 map)
  for (const [x, y, nm] of [[560, 260, 'nmg'], [300, 420, 'xizang'], [470, 470, 'qinghai']]) { await p.mouse.click(x, y); await p.waitForTimeout(1500); await p.screenshot({ path: `${out}/d-click-${nm}.png` }); }
  // zoom to the limit around Hefei-ish
  await p.mouse.move(700, 500); for (let i = 0; i < 25; i++) { await p.mouse.wheel(0, -400); await p.waitForTimeout(120); }
  await p.waitForTimeout(1500); await p.screenshot({ path: `${out}/d-zoom-max.png` });
  await ctx.close();
  ctx = await b.newContext({ ...devices['iPhone 13 Mini'], locale: 'zh-CN', timezoneId: 'Asia/Shanghai' }); p = await ctx.newPage();
  await p.goto(url, { waitUntil: 'load' }); await p.waitForTimeout(6000); await p.screenshot({ path: `${out}/p-first.png` });
  console.log('errors', errs); await b.close(); })();
