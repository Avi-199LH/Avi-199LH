// Records the live portfolio as a short GIF for the profile README.
// Run by .github/workflows/portfolio-preview.yml. Needs Playwright and ffmpeg.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const URL = 'https://avi-199lh.github.io/Personal-Portfolio-/';

(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'frames-')); let n = 0;
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1120, height: 630 }, reducedMotion: 'no-preference' });
  const shot = async (times = 1, wait = 60) => {
    for (let i = 0; i < times; i++) { await page.screenshot({ path: path.join(dir, String(n++).padStart(3, '0') + '.png') }); await page.waitForTimeout(wait); }
  };
  const top = sel => page.evaluate(s => document.querySelector(s).getBoundingClientRect().top + scrollY, sel);
  const jump = y => page.evaluate(v => scrollTo({ top: v, behavior: 'instant' }), y);
  const answer = await page.goto(URL, { waitUntil: 'load', timeout: 60000 });
  if (!answer.ok()) throw new Error('The portfolio answered ' + answer.status());
  await page.waitForTimeout(3200);
  await shot(5);
  for (let i = 0; i <= 7; i++) { await page.mouse.move(430 + i * 36, 170 + Math.sin(i) * 30); await shot(); }
  await page.mouse.move(5, 625);
  for (let i = 1; i <= 11; i++) { await jump(i * 60); await shot(); }
  await jump(await top('#projects')); await page.waitForTimeout(400);
  await shot(9);
  await page.click('#open'); await shot(6, 20);
  await page.waitForFunction(() => document.querySelector('#projects').dataset.view === 'grid', null, { timeout: 30000 });
  await page.waitForTimeout(600); await shot(7);
  await jump(await top('#contact')); await page.waitForTimeout(400);
  await shot(12);
  await browser.close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '8', '-i', path.join(dir, '%03d.png'), '-vf',
    'scale=840:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle', 'portfolio.gif']);
  console.log(n + ' frames,', Math.round(fs.statSync('portfolio.gif').size / 1024) + ' KB');
})().catch(e => { console.error(e); process.exit(1); });
