#!/usr/bin/env node
// 界面自检：把网站在常见手机（含浏览器地址栏和工具栏占掉的高度）和电脑上逐屏打开，自动找这几类小毛病，
// 并截一张总览图给人看：
//
//   被裁掉    按钮或链接有一部分在屏幕外，又没法滚动过去（2026-12-05 首次引导「开始玩」点不到就是这种）
//   被盖住    按钮中心点被别的东西压着，点下去点到的是别人
//   横向溢出  整页能左右滑，说明有东西比屏幕宽
//   页面报错  脚本出错、文件 404
//   太小（提醒）手机上的可点区域小于 28px
//   字被截（提醒）按钮里的字比按钮宽，被藏掉了
//
// 有「被裁掉 / 被盖住 / 横向溢出 / 页面报错」时以非零状态退出；提醒只列出来。出问题的元素在截图上用红框标出。
//
//   node tools/ui_audit.js                    先用 tools/build_site.py 生成网站（约 50 秒），再全部检查
//   node tools/ui_audit.js --site <目录>      检查已经生成好的网站
//   node tools/ui_audit.js --only city,rank  只查名字里带这些词的画面（people、person：古人与我的几页）
//   --out <目录>   输出（默认 shots/ui-audit/，不进仓库）：每屏一张图、report.json、总览图 sheet.png
//
// 手机尺寸是「浏览器真正留给网页的那块」，不是屏幕尺寸：地址栏和底部工具栏都扣掉了。为什么这样、
// 每种尺寸从哪来，见 docs/DECISIONS.md 2026-12-05「界面自检」。

const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), http = require('http'), path = require('path');

const ROOT = path.resolve(__dirname, '..');
const PHONE = { isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
const VIEWS = [
  { key: 'se-safari', label: 'iPhone SE · Safari 工具栏展开', viewport: { width: 375, height: 553 }, ...PHONE },
  { key: 'android', label: '安卓小屏 · Chrome', viewport: { width: 360, height: 640 }, ...PHONE },
  { key: 'i15-safari', label: 'iPhone 15 · Safari 工具栏展开', viewport: { width: 393, height: 659 }, ...PHONE },
  { key: 'max-chrome', label: 'iPhone 大屏 · Chrome（12-05 截图那台）', viewport: { width: 420, height: 713 }, ...PHONE },
  { key: 'i15-full', label: 'iPhone 15 · 工具栏收起', viewport: { width: 393, height: 760 }, ...PHONE },
  { key: 'laptop', label: '笔记本 1280×720', viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 },
  { key: 'desk', label: '桌面 1440×900', viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
];
const EN_VIEWS = ['se-safari', 'desk'];      // English is longer: checked on the narrowest phone and on a desktop

// Each state is a fresh visitor (new browser profile) opening one address, then maybe a few taps.
const toSites = async p => { const s = p.locator('.m-app .cv-sites').first(); if (!(await s.count())) throw new Error('城市页上没有「城里有什么」'); await s.scrollIntoViewIfNeeded(); await p.waitForTimeout(300); };
const toEnd = async p => { await p.evaluate(() => { const sc = document.querySelector('.m-app .m-sheet .m-sc'); if (sc) sc.scrollTop = sc.scrollHeight; }); await p.waitForTimeout(300); };
const figure = n => async p => { await p.click('[data-mgfseg="f"]'); await p.waitForSelector('.m-app .gf-opt', { timeout: 10000 }); for (let i = 0; i < n; i++) { const o = p.locator('.m-app .gf-opt:not([disabled])').first(); if (!(await o.count())) break; await o.click(); await p.waitForTimeout(300); } };
const toEndView = async p => { await p.evaluate(() => { const v = document.querySelector('.m-app [data-mview]'); if (v) v.scrollTop = v.scrollHeight; }); await p.waitForTimeout(300); };
// the world preview (path 丙) is its own page: open it, then go to the vote at the bottom
const toBottom = async p => { await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(300); };
const WORLD_STATES = [
  { key: 'world', label: '世界小样', path: l => `world.html?lang=${l}` },
  { key: 'world-vote', label: '世界小样 · 投票', path: l => `world.html?lang=${l}`, act: toBottom },
];
const PHONE_STATES = [
  { key: 'first-visit', label: '第一次打开', hash: '' },
  { key: 'map', label: '地图', hash: '#m/map' },
  { key: 'city-peek', label: '城市（半屏）', hash: '#m/map/330100' },
  { key: 'city-full', label: '城市（全屏）', hash: '#m/map/653200/full' },
  { key: 'city-sites', label: '城里有什么（和田）', hash: '#m/map/653200/full', act: toSites },
  { key: 'city-sites-big', label: '城里有什么（北京）', hash: '#m/map/110000/full', act: toSites },
  { key: 'city-end', label: '城市页拉到底', hash: '#m/map/110000/full', act: toEnd },
  // 5.37: the first screen asks nothing, so the coach notes (引导 1/3…) are no longer shown to a visitor; their three states went
  { key: 'underfoot', label: '就在你脚下（杭州）', hash: '#m/map/330100/full', act: async p => { await p.waitForSelector('[data-muf="open"]', { timeout: 8000 }); await p.click('[data-muf="open"]'); await p.waitForTimeout(400); } },
  { key: 'search', label: '搜索', hash: '#m/map/v-search' },
  { key: 'rank', label: '榜单', hash: '#m/map/v-rank' },
  { key: 'guess', label: '猜城', hash: '#m/guess' },
  { key: 'figure', label: '今日古人', hash: '#m/guess', act: figure(0) },
  { key: 'figure-done', label: '今日古人（猜完）', hash: '#m/guess', act: async p => { await figure(3)(p); await toEndView(p); } },
  { key: 'pk', label: 'PK', hash: '#m/pk' },
  { key: 'album', label: '打卡', hash: '#m/album' },
  { key: 'me', label: '我的', hash: '#m/me' },
  ...WORLD_STATES,
];
// 古人与我 (tools/person_pages.py): plain pages, opened by their own address on the phone and the desk alike
const PAGE_STATES = [
  { key: 'people-hub', label: '古人与我', path: l => `${l}/people/` },
  { key: 'people-been', label: '古人与我 · 我去过的城', path: l => `${l}/people/#been`, act: async p => { for (let i = 0; i < 3; i++) { await p.click('[data-add]'); await p.waitForTimeout(200); } } },
  { key: 'people-sit', label: '古人与我 · 人生处境', path: l => `${l}/people/#sit-exile` },
  { key: 'person', label: '一位古人（苏轼）', path: l => `${l}/person/3767/` },
  // the plain city pages (tools/city_pages.py): where search visitors land; 韶关 has no numbers, people and the nearby stack
  { key: 'city-page', label: '城市单页（韶关）', path: l => `${l}/city/440200/` },
  { key: 'city-page-stamped', label: '城市单页 · 盖印后', path: l => `${l}/city/440200/`, act: async p => { await p.click('[data-stamp-btn]'); await p.waitForTimeout(900); } },
];
PHONE_STATES.push(...PAGE_STATES);
const DESK_STATES = [
  { key: 'first-visit', label: '第一次打开', hash: '' },
  { key: 'guess', label: '猜城', hash: '#s-guess' },
  { key: 'figure-done', label: '今日古人（猜完）', hash: '#s-guess', act: async p => { await p.click('[data-gfseg="f"]'); await p.waitForSelector('[data-gs] .gf-opt', { timeout: 10000 }); for (let i = 0; i < 3; i++) { const o = p.locator('[data-gs] .gf-opt:not([disabled])').first(); if (!(await o.count())) break; await o.click(); await p.waitForTimeout(300); } } },
  { key: 'city', label: '选中一座城', hash: '', act: async p => { await p.locator('[data-ob16="skip"]:visible').click({ timeout: 1500 }).catch(() => {}); await p.waitForTimeout(800); await p.evaluate(() => window.__jsatlas && window.__jsatlas.go('city', '653200')); await p.waitForTimeout(1200); } },
  ...WORLD_STATES,
  { key: 'underfoot', label: '就在你脚下（杭州）', hash: '', act: async p => { await p.locator('[data-ob16="skip"]:visible').click({ timeout: 1500 }).catch(() => {}); await p.waitForTimeout(800); await p.evaluate(() => window.__jsatlas && window.__jsatlas.go('city', '330100')); await p.waitForSelector('[data-uf="open"]', { timeout: 8000 }); await p.click('[data-uf="open"]'); await p.waitForTimeout(500); } },
  ...PAGE_STATES,
];

function parseArgs(argv) {
  const o = { site: null, out: 'shots/ui-audit', only: null, wait: 1800 };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--site') o.site = argv[++i]; else if (a === '--out') o.out = argv[++i];
    else if (a === '--only') o.only = argv[++i].split(','); else if (a === '--wait') o.wait = Number(argv[++i]);
    else throw new Error(`不认识的选项：${a}`);
  }
  return o;
}

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ico': 'image/x-icon' };
function serve(dir) {
  const base = path.resolve(dir);
  const s = http.createServer((q, r) => {
    const rel = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = path.join(base, rel.endsWith('/') ? rel + 'index.html' : rel);
    if (!f.startsWith(base)) { r.writeHead(403).end(); return; }
    fs.readFile(f, (e, b) => { if (e) { r.writeHead(404).end(); return; } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(b); });
  });
  return new Promise(res => s.listen(0, '127.0.0.1', () => res(s)));
}

// Runs inside the page. Returns the problems it finds and marks each offending element with a red outline for the screenshot.
function inspect() {
  const vw = innerWidth, vh = innerHeight, out = [];
  const pageScrolls = !document.querySelector('[data-mapp], .device.desk') && document.documentElement.scrollHeight > vh + 1;
  const shown = e => { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false; const cs = getComputedStyle(e); return cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05; };
  const scrollable = e => { for (let a = e.parentElement; a && a !== document.documentElement; a = a.parentElement) { const cs = getComputedStyle(a);
    if ((/(auto|scroll)/.test(cs.overflowY) && a.scrollHeight > a.clientHeight + 1) || (/(auto|scroll)/.test(cs.overflowX) && a.scrollWidth > a.clientWidth + 1)) return a; } return null; };
  const name = e => (e.getAttribute('aria-label') || e.textContent || e.getAttribute('placeholder') || e.tagName).replace(/\s+/g, ' ').trim().slice(0, 30);
  const desc = e => e ? (e.className && typeof e.className === 'string' ? `${e.tagName.toLowerCase()}.${e.className.split(' ')[0]}` : e.tagName.toLowerCase()) + (e.textContent ? `「${e.textContent.replace(/\s+/g, ' ').trim().slice(0, 16)}」` : '') : '无';
  const mark = e => { e.style.outline = '3px solid #ff0040'; e.style.outlineOffset = '-1px'; };
  // An open layer on top (a coach note, a dialog) is the only thing the visitor can use: check that layer, not what is under it.
  const layers = [...document.querySelectorAll('[data-mcoach] .tip, [data-mmodal]:not([hidden]), [data-mpop] .m-pop, .modal:not([hidden]), .ob16')].filter(shown);
  const app = [...document.querySelectorAll('[data-mapp], .device.desk')].find(shown);
  const scopes = layers.length ? layers : [app || document.body];
  const SEL = 'button, a[href], input, select, textarea, [role="button"], [data-m], [data-mtab], [data-cvgo]';
  const seen = new Set();
  for (const sc of scopes) for (const e of [sc, ...sc.querySelectorAll(SEL)]) {
    if (!e.matches(SEL) || seen.has(e) || !shown(e) || e.closest('[aria-hidden="true"]')) continue; seen.add(e);
    const r = e.getBoundingClientRect(), scroller = scrollable(e);
    const off = r.left < -1 || r.top < -1 || r.right > vw + 1 || r.bottom > vh + 1;
    // a plain page (古人与我) scrolls as a whole: below or above the fold is not cut off, unless it sits in a fixed layer
    const pinnedUp = () => { for (let a = e; a; a = a.parentElement) if (getComputedStyle(a).position === 'fixed') return true; return false; };
    if (off && !scroller && pageScrolls && r.left >= -1 && r.right <= vw + 1 && !pinnedUp()) continue;
    if (off && !scroller) {
      if (r.right <= 0 || r.left >= vw || r.bottom <= 0 || r.top >= vh) { if (layers.length) { out.push({ level: 'fail', kind: '被裁掉', what: name(e), detail: '整个在屏幕外' }); } continue; }
      out.push({ level: 'fail', kind: '被裁掉', what: name(e), detail: `露出 ${Math.round(Math.min(r.right, vw) - Math.max(r.left, 0))}×${Math.round(Math.min(r.bottom, vh) - Math.max(r.top, 0))}，本来 ${Math.round(r.width)}×${Math.round(r.height)}` }); mark(e); continue;
    }
    // clipped by a box that hides its overflow and cannot scroll
    let cut = null; for (let a = e.parentElement; a && a !== document.body && !cut; a = a.parentElement) { if (a === scroller) break; const cs = getComputedStyle(a);
      if (cs.overflow !== 'visible' && !/(auto|scroll)/.test(cs.overflow)) { const b = a.getBoundingClientRect(); if (r.left < b.left - 2 || r.right > b.right + 2 || r.top < b.top - 2 || r.bottom > b.bottom + 2) cut = a; } }
    if (cut) { out.push({ level: 'fail', kind: '被裁掉', what: name(e), detail: `超出外框 ${desc(cut)}` }); mark(e); continue; }
    // Covered: sample the centre and four points near the corners. Wholly under an opaque page or sheet is ordinary
    // layering (the map's buttons under a full-screen list) and is skipped, unless the element is on the open layer;
    // partly covered means the visitor sees it but a tap lands on something else, and that is a fault.
    const pts = [[.5, .5], [.15, .2], [.85, .2], [.15, .8], [.85, .8]].map(([fx, fy]) => [r.left + r.width * fx, r.top + r.height * fy]).filter(([x, y]) => x > 0 && x < vw && y > 0 && y < vh);
    const sb = scroller && scroller.getBoundingClientRect();
    const own = pts.filter(([x, y]) => !sb || (y > sb.top + 3 && y < sb.bottom - 3 && x > sb.left && x < sb.right)).map(([x, y]) => { const h = document.elementFromPoint(x, y); return { h, ok: !!h && (e.contains(h) || h.contains(e)) }; });
    if (own.length) {
      const bad = own.filter(x => !x.ok), centre = own[0];
      if (bad.length && (bad.length < own.length || layers.length)) {
        // a sticky bar inside the same scroller (the sheet's action buttons) covers rows on purpose: scroll and they show
        const pinned = h => { for (let a = h; a && a !== scroller; a = a.parentElement) if (/sticky|fixed/.test(getComputedStyle(a).position)) return true; return false; };
        const sticky = (!!scroller && bad.every(x => x.h && scroller.contains(x.h) && pinned(x.h))) || (pageScrolls && bad.every(x => x.h && pinned(x.h)));   // a plain page's sticky bars, likewise
        if (!sticky && !centre.ok) { out.push({ level: 'fail', kind: '被盖住', what: name(e), detail: `点中间会点到 ${desc(centre.h)}` }); mark(e); continue; }
        if (!sticky) out.push({ level: 'warn', kind: '边角被压', what: name(e), detail: `被 ${desc(bad[0].h)} 压住一角` });
      }
    }
    const tr = (e.closest('label') || e).getBoundingClientRect();   // an input inside its label: the label is what the finger hits
    if (vw < 900 && Math.min(tr.width, tr.height) < 28 && !scroller) out.push({ level: 'warn', kind: '太小', what: name(e), detail: `${Math.round(tr.width)}×${Math.round(tr.height)}` });
    if (e.tagName === 'BUTTON' && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible' && getComputedStyle(e).textOverflow !== 'ellipsis')
      out.push({ level: 'warn', kind: '字被截', what: name(e), detail: `字宽 ${e.scrollWidth}，按钮宽 ${e.clientWidth}` });
  }
  const sw = document.documentElement.scrollWidth; if (sw > vw + 1) out.push({ level: 'fail', kind: '横向溢出', what: '整页', detail: `页面宽 ${sw}，屏幕宽 ${vw}` });
  return out;
}

async function sheet(browser, rows, file) {
  const img = f => path.basename(f);   // 12-09: pictures by file name, not inlined (150 inlined screens crashed the page)
  const html = `<!doctype html><meta charset="utf-8"><style>
    body{margin:0;padding:20px;background:#e9e4d8;font:13px/1.4 sans-serif;color:#2b231d}
    h2{margin:18px 0 6px;font-size:16px} .row{display:flex;gap:12px;align-items:flex-start;overflow:hidden}
    figure{margin:0} figcaption{font-size:12px;margin-bottom:4px;max-width:220px} img{display:block;border:1px solid #b7ab92;width:200px}
    figure.bad figcaption{color:#c0002f;font-weight:700} figure.bad img{outline:3px solid #ff0040}
  </style>${rows.map(r => `<h2>${r.label}</h2><div class="row">${r.cells.map(c => `<figure class="${c.fails ? 'bad' : ''}"><figcaption>${c.view}${c.fails ? ` · ${c.fails} 处问题` : ''}</figcaption><img src="${img(c.file)}"></figure>`).join('')}</div>`).join('')}`;
  const page = await browser.newPage({ viewport: { width: 1600, height: 800 } });
  const htm = path.join(path.dirname(file), 'sheet.html'); fs.writeFileSync(htm, html);
  await page.goto('file://' + htm, { waitUntil: 'load' }); await page.screenshot({ path: file, fullPage: true }); await page.close();
}

(async () => {
  const o = parseArgs(process.argv.slice(2));
  let site = o.site;
  if (!site) {
    site = path.join(ROOT, 'shots', 'site');
    console.log('生成网站 …'); execFileSync('python3', [path.join(ROOT, 'tools', 'build_site.py'), site], { stdio: ['ignore', 'ignore', 'inherit'] });
  }
  const out = path.resolve(ROOT, o.out); fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const server = await serve(site), base = `http://127.0.0.1:${server.address().port}/`;
  const browser = await chromium.launch();
  const jobs = [];
  for (const v of VIEWS) for (const lang of ['zh', 'en']) {
    if (lang === 'en' && !EN_VIEWS.includes(v.key)) continue;
    for (const s of (v.isMobile ? PHONE_STATES : DESK_STATES)) if (!o.only || o.only.some(w => s.key.includes(w))) jobs.push({ v, lang, s });
  }
  const results = [];
  const run = async ({ v, lang, s }) => {
    const { key, label, ...opts } = v;
    const ctx = await browser.newContext({ ...opts, locale: lang === 'zh' ? 'zh-CN' : 'en-US', timezoneId: lang === 'zh' ? 'Asia/Shanghai' : 'America/New_York' });
    const page = await ctx.newPage(), errs = [];
    page.on('pageerror', e => errs.push(e.message));
    // transport.json waits for the owner's OpenStreetMap download (STATUS.md); the page says so when it is missing
    page.on('response', r => { if (r.status() >= 400 && !/\/api\/|\/data\/transport\.json$/.test(r.url())) errs.push(`${r.status()} ${r.url().replace(base, '/')}`); });
    let problems = [];
    try {
      await page.goto(s.path ? base + s.path(lang) : base + `?lang=${lang}` + s.hash, { waitUntil: 'networkidle', timeout: 30000 });
      await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(o.wait);
      if (s.act) await s.act(page);
      await page.waitForTimeout(400);
      problems = await page.evaluate(inspect);
    } catch (e) { problems.push({ level: 'fail', kind: '没打开', what: s.label, detail: e.message.split('\n')[0] }); }
    for (const m of errs) problems.push({ level: 'fail', kind: '页面报错', what: s.label, detail: m });
    const file = path.join(out, `${s.key}--${key}--${lang}.png`);
    await page.screenshot({ path: file }).catch(() => {});
    await ctx.close();
    results.push({ state: s.key, stateLabel: s.label, view: key, viewLabel: label, lang, file, problems });
  };
  const queue = [...jobs]; await Promise.all(Array.from({ length: 4 }, async () => { while (queue.length) await run(queue.shift()); }));

  const order = (a, b) => jobs.findIndex(j => j.s.key === a.state && j.v.key === a.view && j.lang === a.lang) - jobs.findIndex(j => j.s.key === b.state && j.v.key === b.view && j.lang === b.lang);
  results.sort(order);
  const rows = []; for (const r of results) { const k = `${r.state} · ${r.lang}`; let row = rows.find(x => x.k === k); if (!row) rows.push(row = { k, label: `${r.stateLabel}${r.lang === 'en' ? ' · EN' : ''}`, cells: [] });
    row.cells.push({ view: r.viewLabel, file: r.file, fails: r.problems.filter(p => p.level === 'fail').length }); }
  fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(results.map(({ file, ...r }) => ({ ...r, file: path.relative(ROOT, file) })), null, 1));
  await sheet(browser, rows, path.join(out, 'sheet.png'));
  await browser.close(); server.close();

  let fails = 0, warns = 0;
  for (const r of results) for (const p of r.problems) {
    if (p.level === 'fail') { fails++; console.log(`✗ ${r.stateLabel} · ${r.viewLabel} · ${r.lang}：${p.kind}「${p.what}」${p.detail}`); } else warns++;
  }
  const warnKinds = {}; for (const r of results) for (const p of r.problems) if (p.level === 'warn') warnKinds[`${p.kind}「${p.what}」`] = (warnKinds[`${p.kind}「${p.what}」`] || 0) + 1;
  for (const [k, n] of Object.entries(warnKinds)) console.log(`· 提醒 ${k} × ${n} 屏`);
  console.log(`\n${results.length} 屏，${fails} 处问题，${warns} 条提醒。总览图：${path.relative(ROOT, path.join(out, 'sheet.png'))}`);
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
