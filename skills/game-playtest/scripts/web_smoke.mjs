// Smoke test for a browser game you are developing. Exit 1 on any failure.
// usage: node web_smoke.mjs URL [--out DIR] [--keys KeyW,Space] [--size 1280x720] [--wait 2000]
//        [--hold 600] [--click] [--expr "window.game.player.position.z"]
// --expr  a JavaScript expression read before and after input; the test fails if it does not change.
//         This is the reliable input check: an animated scene changes on screen without any input.
// --click clicks the canvas centre first (games that start or lock the pointer on click).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(path.join(process.cwd(), 'package.json'));
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');

const args = process.argv.slice(2), url = args[0];
const opt = (n, d) => { const i = args.indexOf('--' + n); return i > 0 && args[i + 1] !== undefined ? args[i + 1] : d; };
if (!/^https?:\/\//.test(url || '')) { console.error('usage: node web_smoke.mjs http://... [options]'); process.exit(2); }
const out = opt('out', 'playtest'), wait = +opt('wait', 2000), hold = +opt('hold', 600), expr = opt('expr', '');
const keys = opt('keys', 'KeyW').split(',').filter(Boolean);
const [width, height] = opt('size', '1280x720').split('x').map(Number);
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined,
  args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width, height } });
const errors = [], failures = [], report = { url, size: [width, height], keys };
const ignorable = u => u.endsWith('/favicon.ico');
page.on('pageerror', e => errors.push('page: ' + e.message));
page.on('console', m => { if (m.type() === 'error' && !ignorable(m.location().url)) errors.push('console: ' + m.text() + ' ' + m.location().url); });
page.on('requestfailed', r => { if (!ignorable(r.url())) errors.push('request failed: ' + r.url()); });
page.on('response', r => { if (r.status() >= 400 && !ignorable(r.url())) errors.push(`http ${r.status()}: ${r.url()}`); });
const read = async () => expr ? JSON.stringify(await page.evaluate(expr)) : undefined;
try {
  await page.goto(url, { timeout: 60000 });
  await page.waitForSelector('canvas', { timeout: 30000 });
  await page.waitForTimeout(wait);
  const canvas = page.locator('canvas').first();
  if (args.includes('--click')) await canvas.click();
  report.exprBefore = await read();
  const before = await canvas.screenshot({ path: path.join(out, 'before.png') });
  for (const k of keys) await page.keyboard.down(k);
  await page.waitForTimeout(hold);
  const during = await canvas.screenshot({ path: path.join(out, 'input.png') });
  for (const k of keys) await page.keyboard.up(k);
  report.exprAfter = await read();
  // Frames drawn in one second. Software rendering in CI is slow: compare runs, do not read it as real speed.
  report.framesPerSecond = await page.evaluate(() => new Promise(done => {
    let n = 0; const t0 = performance.now();
    const tick = t => { n++; t - t0 < 1000 ? requestAnimationFrame(tick) : done(n); };
    requestAnimationFrame(tick);
  }));
  const probe = await browser.newPage();
  report.colours = await probe.evaluate(async src => {
    const img = new Image(); img.src = src; await img.decode();
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 });
    const g = c.getContext('2d'); g.drawImage(img, 0, 0, 64, 64);
    const d = g.getImageData(0, 0, 64, 64).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4) seen.add((d[i] >> 3) + ',' + (d[i + 1] >> 3) + ',' + (d[i + 2] >> 3));
    return seen.size;
  }, 'data:image/png;base64,' + during.toString('base64'));
  if (report.colours < 2) failures.push('canvas looks blank');
  if (expr) { if (report.exprBefore === report.exprAfter) failures.push('input did not change ' + expr); }
  else if (keys.length && before.equals(during)) failures.push('input changed nothing on screen');
} catch (e) { failures.push(e.message.split('\n')[0]); }
if (errors.length) failures.push(`${errors.length} runtime error(s)`);
Object.assign(report, { failures, errors: errors.slice(0, 20) });
fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
await browser.close();
process.exit(failures.length ? 1 : 0);
