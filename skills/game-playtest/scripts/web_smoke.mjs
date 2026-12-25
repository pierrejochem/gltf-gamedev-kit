// Smoke test for a browser game you are developing.
// usage: node web_smoke.mjs URL [--out DIR] [--keys KeyW,Space] [--size 1280x720] [--wait 2000]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(path.join(process.cwd(), 'package.json'));
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');

const args = process.argv.slice(2), url = args[0];
const opt = (n, d) => { const i = args.indexOf('--' + n); return i > 0 ? args[i + 1] : d; };
if (!/^https?:\/\//.test(url || '')) { console.error('usage: node web_smoke.mjs http://... [options]'); process.exit(2); }
const out = opt('out', 'playtest'), keys = opt('keys', 'KeyW').split(','), wait = +opt('wait', 2000);
const [width, height] = opt('size', '1280x720').split('x').map(Number);
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined,
  args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width, height } });
const errors = [];
page.on('pageerror', e => errors.push('page: ' + e.message));
page.on('console', m => {
  if (m.type() === 'error' && !m.location().url.endsWith('/favicon.ico')) errors.push('console: ' + m.text() + ' ' + m.location().url);
});
const failures = [];
try {
  await page.goto(url, { timeout: 60000 });
  await page.waitForSelector('canvas', { timeout: 30000 });
  await page.waitForTimeout(wait);
  const canvas = page.locator('canvas').first();
  const before = await canvas.screenshot({ path: path.join(out, 'before.png') });
  for (const k of keys) { await page.keyboard.down(k); await page.waitForTimeout(600); }
  const during = await canvas.screenshot({ path: path.join(out, 'input.png') });
  for (const k of keys) await page.keyboard.up(k);
  const probe = await browser.newPage();
  const colours = await probe.evaluate(async src => {
    const img = new Image(); img.src = src; await img.decode();
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 });
    const g = c.getContext('2d'); g.drawImage(img, 0, 0, 64, 64);
    const d = g.getImageData(0, 0, 64, 64).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4) seen.add((d[i] >> 3) + ',' + (d[i + 1] >> 3) + ',' + (d[i + 2] >> 3));
    return seen.size;
  }, 'data:image/png;base64,' + during.toString('base64'));
  if (colours < 3) failures.push('canvas looks blank');
  if (before.equals(during)) failures.push('input changed nothing on screen');
} catch (e) { failures.push(e.message.split('\n')[0]); }
if (errors.length) failures.push(`${errors.length} runtime error(s)`);
const report = { url, size: [width, height], keys, failures, errors: errors.slice(0, 20) };
fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
await browser.close();
process.exit(failures.length ? 1 : 0);
