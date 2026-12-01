const { chromium, devices } = require('playwright');
(async () => { const [url, out] = process.argv.slice(2); const b = await chromium.launch(); const errs = [];
  for (const [name, opts] of [['desk', { viewport: { width: 1280, height: 820 } }], ['phone', { ...devices['iPhone 13 Mini'] }]]) {
    const ctx = await b.newContext({ ...opts, locale: 'zh-CN' }); const p = await ctx.newPage();
    p.on('pageerror', e => errs.push(name + ' ' + e)); p.on('console', m => { if (m.type() === 'error' && !/fonts/.test(m.text())) errs.push(name + ' console ' + m.text()); });
    await p.goto(url + 'test.html', { waitUntil: 'load' }); await p.waitForTimeout(1500);
    await p.screenshot({ path: `${out}/${name}-0.png` });
    const box = await p.$eval('#stage', e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
    // hover then click Zhejiang (map coords ~ 1000,640 of 1440x900)
    const X = box[0] + box[2] * 990 / 1440, Y = box[1] + box[3] * 650 / 900;
    if (name === 'desk') { await p.mouse.move(X, Y); await p.waitForTimeout(300); await p.screenshot({ path: `${out}/${name}-1hover.png`, clip: { x: box[0], y: box[1], width: box[2], height: box[3] } }); }
    await p.mouse.click(X, Y); await p.waitForTimeout(500); await p.screenshot({ path: `${out}/${name}-2mid.png`, clip: { x: box[0], y: box[1], width: box[2], height: box[3] } });
    await p.waitForTimeout(1300); await p.screenshot({ path: `${out}/${name}-3zj.png`, clip: { x: box[0], y: box[1], width: box[2], height: box[3] } });
    await p.click('#nextB'); await p.waitForTimeout(1600); await p.screenshot({ path: `${out}/${name}-4next.png`, clip: { x: box[0], y: box[1], width: box[2], height: box[3] } });
    console.log(name, 'after next:', await p.$eval('#crumb', e => e.textContent), '|', await p.$eval('#countT', e => e.textContent), '|', await p.$eval('#nextB', e => e.textContent));
    await p.$eval('#mini', e => e.scrollIntoView({ block: 'center' })); await p.waitForTimeout(300);
    await p.click('.hot[data-id="330100"]'); await p.waitForTimeout(1200);
    await p.click('[data-q="0"]'); await p.waitForTimeout(300); await p.click('.term'); await p.waitForTimeout(300);
    const sec = await p.$('#jian'); await sec.screenshot({ path: `${out}/${name}-5card.png` });
    await p.click('[data-site="0"]'); await p.waitForTimeout(1300);
    if (await p.$('#whole:not([hidden])')) await p.click('#whole'); await p.waitForTimeout(900); await p.click('.hot[data-id="320500"]').catch(() => errs.push(name + ' suzhou hot hidden')); await p.waitForTimeout(900);
    const two = await p.$('.two'); await two.screenshot({ path: `${out}/${name}-6suzhou.png` });
    await p.screenshot({ path: `${out}/${name}-full.png`, fullPage: true });
    await ctx.close(); }
  console.log('errors', errs); await b.close(); })();
