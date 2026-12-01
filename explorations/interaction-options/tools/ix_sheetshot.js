const { chromium } = require('playwright');
(async () => { const [url, out, ...names] = process.argv.slice(2); const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 })).newPage();
  for (const n of names) { await p.goto(`${url}/${n}.html`, { waitUntil: 'load' }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500); await p.screenshot({ path: `${out}/${n}.png`, fullPage: true }); }
  await b.close(); })();
