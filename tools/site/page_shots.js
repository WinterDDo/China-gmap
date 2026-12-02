#!/usr/bin/env node
// Screenshots of the plain pages (tools/city_pages.py) from a built site: phone 375 × 812 at 2x and desktop 1440 × 900,
// Chinese and English, full page. Fails when a page reports an error or asks for a file the site does not have.
//
//   node tools/site/page_shots.js <built site> <out dir> [path …]      default path: zh/city/330100/ and en/city/330100/
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');

const [site, out, ...paths] = process.argv.slice(2);
if (!site || !out) { console.error('usage: node tools/site/page_shots.js <built site> <out dir> [path …]'); process.exit(2); }
const want = paths.length ? paths : ['zh/city/330100/', 'en/city/330100/'];
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const f = path.join(path.resolve(site), rel.endsWith('/') ? rel + 'index.html' : rel);
  fs.readFile(f, (e, b) => { if (e) { res.writeHead(404).end(); return; } res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); res.end(b); });
});
server.listen(0, async () => {
  const base = `http://localhost:${server.address().port}/`, browser = await chromium.launch(); let bad = 0;
  fs.mkdirSync(out, { recursive: true });
  for (const [label, opts] of [['375', { viewport: { width: 375, height: 812 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }],
                               ['1440', { viewport: { width: 1440, height: 900 } }]]) {
    const ctx = await browser.newContext(opts);
    for (const p of want) {
      const page = await ctx.newPage(), errs = [];
      page.on('pageerror', e => errs.push(e.message));
      page.on('response', r => { if (r.status() >= 400) errs.push(r.status() + ' ' + r.url()); });
      await page.goto(base + p, { waitUntil: 'networkidle' });
      await page.evaluate(() => document.fonts.ready);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      const name = p.replace(/\/$/, '').replace(/\//g, '-') + `-${label}.png`;
      await page.screenshot({ path: path.join(out, name), fullPage: true });
      console.log(name, errs.length ? 'ERRORS ' + errs.join('; ') : 'ok', wide ? 'HORIZONTAL SCROLL' : '');
      if (errs.length || wide) bad++;
      await page.close();
    }
    await ctx.close();
  }
  await browser.close(); server.close(); process.exit(bad ? 1 : 0);
});
