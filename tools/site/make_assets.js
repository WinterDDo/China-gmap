#!/usr/bin/env node
// The share picture and the PNG icons, made once from the real site and kept here (Vercel's build has no browser).
//
//   python3 tools/build_site.py /tmp/site            (with fonts)
//   node tools/site/make_assets.js /tmp/site         -> tools/site/og.png, favicon-48.png, apple-touch-icon.png, icon-*.png
//
// favicon.svg is the seal: 图 over 鉴, glyph outlines of Ma Shan Zheng (SIL OFL 1.1) on cinnabar. og.png is the national
// map in site mode (1440 × 900, controls hidden, the whole country and the South China Sea inset, nothing drawn over the
// map) beside the name and the address, 1200 × 630; Pillow then reduces it to 128 colours so it stays under 300 KB
// (python3 with Pillow on the path).
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), http = require('http'), path = require('path');

const site = path.resolve(process.argv[2] || '');
const here = __dirname;
if (!fs.existsSync(path.join(site, 'index.html'))) { console.error('usage: node tools/site/make_assets.js <built site>'); process.exit(2); }
const TYPES = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const f = rel === '/favicon.svg' ? path.join(here, 'favicon.svg') : path.join(site, rel.endsWith('/') ? rel + 'index.html' : rel);
  fs.readFile(f, (e, b) => { if (e) { res.writeHead(404).end(); return; } res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); res.end(b); });
});

server.listen(0, async () => {
  const base = `http://localhost:${server.address().port}`, browser = await chromium.launch();
  // icons: the seal at 48 px (rounded, transparent corners) and 180 px (square: iOS rounds it itself)
  const ic = await browser.newPage({ viewport: { width: 200, height: 200 } });
  await ic.goto(base + '/about.html');
  await ic.setContent(`<body style="margin:0;background:transparent"><img id="i" src="${base}/favicon.svg" width="48" height="48" style="display:block"></body>`);
  await ic.waitForFunction(() => document.getElementById('i').complete);
  await ic.locator('#i').screenshot({ path: path.join(here, 'favicon-48.png'), omitBackground: true });
  await ic.setContent(`<body style="margin:0"><div id="i" style="width:180px;height:180px;background:#b23a2b"><img src="${base}/favicon.svg" width="180" height="180" style="display:block"></div></body>`);
  await ic.waitForFunction(() => document.querySelector('img').complete);
  await ic.locator('#i').screenshot({ path: path.join(here, 'apple-touch-icon.png') });
  // the home-screen icons a phone asks the web app manifest for (2026-12-05): 192 and 512 px, square; "maskable" keeps
  // the seal's glyphs inside the middle 70 %, so a phone that cuts the icon into a circle or a squircle cuts only red
  for (const [f, px, k] of [['icon-192.png', 192, 1], ['icon-512.png', 512, 1], ['icon-maskable-512.png', 512, .72]]) {
    await ic.setViewportSize({ width: px, height: px });
    await ic.setContent(`<body style="margin:0"><div id="i" style="width:${px}px;height:${px}px;background:#b23a2b;display:grid;place-items:center"><img src="${base}/favicon.svg" width="${Math.round(px * k)}" height="${Math.round(px * k)}" style="display:block"></div></body>`);
    await ic.waitForFunction(() => document.querySelector('img').complete);
    await ic.locator('#i').screenshot({ path: path.join(here, f) });
  }

  // the whole country with the South China Sea inset, as a first-time visitor sees it once the first screen is dismissed;
  // the controls are hidden, nothing is drawn over the map (a share card must not cut or cover any part of it)
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' });
  await ctx.addInitScript(() => { try { localStorage.setItem('jsatlas-ob16', '1'); } catch (e) { } });
  const page = await ctx.newPage();
  await page.goto(base + '/', { waitUntil: 'load' });
  await page.addStyleTag({ content: '.site-on .topbar, .site-on .lensdock, .site-on .mapctl, .site-on .zoomlv, .site-on .colophon, .lang-note { visibility: hidden !important; }' });
  await page.waitForTimeout(9000);
  const shot = await page.screenshot({ clip: { x: 180, y: 60, width: 1260, height: 840 } });
  await ctx.close();

  const og = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await og.goto(base + '/about.html');
  await og.setContent(`<!doctype html><html><head><link rel="stylesheet" href="${base}/fonts/fonts.css"><style>
    body { margin: 0; width: 1200px; height: 630px; overflow: hidden; display: grid; grid-template-columns: 300px 900px; align-items: center; background: #efe4ca; }
    .side { display: grid; justify-items: center; gap: 14px; text-align: center; }
    .seal { width: 104px; height: 104px; display: grid; place-items: center; background: #b23a2b; color: #fbf1e4; border-radius: 18px; transform: rotate(-3deg); }
    .seal span { writing-mode: vertical-rl; font: 400 44px/1 "Ma Shan Zheng"; letter-spacing: -.04em; }
    h1 { margin: 6px 0 0; font: 400 62px/1 "Ma Shan Zheng"; color: #2b231d; }
    h2 { margin: 0; font: 600 28px/1.1 "Noto Serif SC"; color: #5d4e40; }
    p { margin: 8px 0 0; padding: 10px 18px; border-radius: 22px; background: #fbf6ea; font: 700 26px/1 "Noto Sans SC"; color: #b23a2b; }
    img { width: 900px; height: 600px; display: block; }
  </style></head><body><div class="side"><div class="seal"><span>图鉴</span></div><h1>江山图鉴</h1><h2>Jiangshan Atlas</h2><p>chinamap.app</p></div>
    <img src="data:image/png;base64,${shot.toString('base64')}" alt=""></body></html>`);
  await og.evaluate(() => document.fonts.ready);
  await og.waitForTimeout(800);
  const out = path.join(here, 'og.png');
  await og.screenshot({ path: out });
  await browser.close(); server.close();
  execFileSync('python3', ['-c', 'import sys; from PIL import Image; im = Image.open(sys.argv[1]).convert("RGB"); im.quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(sys.argv[1], optimize=True)', out]);
  for (const f of ['og.png', 'favicon-48.png', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png']) console.log(f, fs.statSync(path.join(here, f)).size, 'bytes');
});
