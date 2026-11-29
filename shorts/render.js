// Renders a Short (short-a.html / short-b.html) frame by frame to a silent MP4.
//   node shorts/render.js short-a.html                 -> shorts/short-a.silent.mp4
//   node shorts/render.js short-a.html --stills 1,9,16 -> PNG stills (STILLS_DIR, default shorts/)
// Each page exposes window.renderAt(t), window.__DUR, __W, __H via common.js.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

const DIR = __dirname;
const name = process.argv[2];
if (!name) { console.error('usage: node shorts/render.js short-a.html [--stills t1,t2]'); process.exit(1); }
const SRC = path.join(DIR, name);
const OUT = process.env.OUT || path.join(DIR, name.replace(/\.html$/, '.silent.mp4'));
const FPS = Number(process.env.FPS || 30);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(() => { window.__RENDER = true; });
  await page.goto('file://' + SRC, { waitUntil: 'networkidle' });
  const DUR = await page.evaluate(async () => {
    const faces = ['400 20px "IBM Plex Sans KR"', '500 20px "IBM Plex Sans KR"', '600 20px "IBM Plex Sans KR"', '700 20px "IBM Plex Sans KR"',
      '500 20px "Space Grotesk"', '700 20px "Space Grotesk"', '500 20px "JetBrains Mono"', '600 20px "JetBrains Mono"', '700 20px "JetBrains Mono"'];
    await Promise.all(faces.map(f => document.fonts.load(f, '패스트패스 신호위반 0123456789').catch(() => null)));
    for (let t = 0; t < window.__DUR; t += 1.5) window.renderAt(t);
    await document.fonts.ready;
    return window.__DUR;
  });
  if (errors.length) { console.error('page errors:', errors); process.exit(1); }
  const clip = { x: 0, y: 0, width: 1080, height: 1920 };

  const si = process.argv.indexOf('--stills');
  if (si > -1) {
    const outDir = process.env.STILLS_DIR || DIR;
    for (const t of process.argv[si + 1].split(',').map(Number)) {
      await page.evaluate(t => window.renderAt(t), t);
      const f = path.join(outDir, `${name.replace('.html', '')}-${String(t).replace('.', '_')}.png`);
      await page.screenshot({ path: f, clip });
      console.log(f);
    }
    await browser.close(); return;
  }

  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const total = Math.round(DUR * FPS);
  for (let i = 0; i < total; i++) {
    await page.evaluate(t => window.renderAt(t), i / FPS);
    const buf = await page.screenshot({ type: 'png', clip });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % (FPS * 5) === 0) console.log(`${name}: frame ${i}/${total}`);
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', c => (c === 0 ? res() : rej(new Error('ffmpeg exited ' + c)))));
  await browser.close();
  console.log('wrote', OUT);
})().catch(e => { console.error(e); process.exit(1); });
