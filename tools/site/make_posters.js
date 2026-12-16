#!/usr/bin/env node
// The first-second posters (design freeze 5.35): a still of the map as the site first draws it, shown on the loading screen
// the moment the page arrives, so a first visit sees the painting at once instead of a seal on bare paper for seconds while
// the terrain (2 MB) and the outlines download. Made once from the real site and kept here (Vercel's build has no browser);
// tools/build_site.py copies them to poster/ and the page picks one by language and screen width before anything else.
//
//   python3 tools/build_site.py /tmp/site
//   node tools/site/make_posters.js /tmp/site      -> tools/site/poster-{zh,en}-{phone,desk}.webp
//
// Run it again whenever the map's look or its first view changes, or the poster and the map it fades into will differ.
// Taken with reduced motion (no unrolling, no camera glide), every control hidden, only the map's own canvas showing.
const { chromium, devices } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), http = require('http'), path = require('path'), os = require('os');

const site = path.resolve(process.argv[2] || '');
if (!fs.existsSync(path.join(site, 'index.html'))) { console.error('usage: node tools/site/make_posters.js <built site>'); process.exit(2); }
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.js': 'text/javascript' };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (rel === '/sw.js') { res.writeHead(404).end(); return; }
  const f = path.join(site, rel.endsWith('/') ? rel + 'index.html' : rel);
  fs.readFile(f, (e, b) => { if (e) { res.writeHead(404).end(); return; } res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); res.end(b); });
});
const HIDE = `.m-app > :not(.m-map), .m-map canvas.fade, [data-app=desk] > :not(canvas.map), [data-app=desk] > canvas.fade, .lang-note { visibility: hidden !important; }`;
const FORMS = { phone: { ...devices['iPhone 13'], deviceScaleFactor: 2, sel: '[data-mapp]', q: 76 }, desk: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, sel: '[data-app=desk]', q: 78 } };

server.listen(0, async () => {
  const base = `http://localhost:${server.address().port}`, browser = await chromium.launch();
  for (const lang of ['zh', 'en']) for (const [form, o] of Object.entries(FORMS)) {
    const { sel, q, ...ctxOpts } = o;
    const ctx = await browser.newContext({ ...ctxOpts, reducedMotion: 'reduce', serviceWorkers: 'block' }), page = await ctx.newPage();
    await page.goto(`${base}/?lang=${lang}`, { waitUntil: 'networkidle' });
    await page.waitForFunction(() => !document.querySelector('[data-mloading], [data-dloading]'), null, { timeout: 60000 });
    await page.addStyleTag({ content: HIDE });
    await page.waitForTimeout(1500);                       // the labels' fonts, and the redraw they cause
    const png = path.join(os.tmpdir(), `poster-${lang}-${form}.png`), out = path.join(__dirname, `poster-${lang}-${form}.webp`);
    await page.locator(sel).first().screenshot({ path: png });
    execFileSync('python3', ['-c', `import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], 'WEBP', quality=int(sys.argv[3]), method=6)`, png, out, String(q)]);
    console.log(out, Math.round(fs.statSync(out).size / 1024) + ' KB');
    await ctx.close();
  }
  await browser.close(); server.close();
});
