const { chromium } = require('playwright');
(async () => { const [url, out, ...names] = process.argv.slice(2); const b = await chromium.launch(); const errs = [];
  for (const n of names) { const phone = n.startsWith('p');
    const ctx = await b.newContext({ viewport: phone ? { width: 375, height: 812 } : { width: 1440, height: 900 }, deviceScaleFactor: phone ? 2 : 1 });
    const p = await ctx.newPage(); p.on('pageerror', e => errs.push(n + ' ' + e)); p.on('requestfailed', r => errs.push(n + ' failed ' + r.url()));
    await p.goto(`${url}/${n}.html`, { waitUntil: 'load' }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(600);
    await p.screenshot({ path: `${out}/${n}.png` }); await ctx.close(); }
  console.log('errors', errs); await b.close(); })();
