// Renders fastpass-motion.html to MP4, frame by frame, with Playwright + ffmpeg.
//   node motion/render.js                 -> motion/fastpass-motion.silent.mp4 (1920x1080, 30fps, no sound;
//                                            motion/build.sh adds the soundtrack)
//   node motion/render.js --stills 2,9,27  -> PNG stills at those seconds (for checking)
//   FPS=60 node motion/render.js          -> other frame rates
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const DIR = __dirname;
const SRC = path.join(DIR, 'fastpass-motion.html');
const OUT = process.env.OUT || path.join(DIR, 'fastpass-motion.silent.mp4');
const FPS = Number(process.env.FPS || 30);
const DUR = 55;

function wrap(body) {
  return '<!doctype html><html lang="ko"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<style>body{margin:0}[hidden]{display:none!important}</style></head><body>' + body + '</body></html>';
}

(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fastpass-motion-'));
  const page_html = path.join(tmp, 'index.html');
  fs.writeFileSync(page_html, wrap(fs.readFileSync(SRC, 'utf8')));

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(() => { window.__RENDER = true; });
  await page.goto('file://' + page_html, { waitUntil: 'networkidle' });
  await page.evaluate(async () => {
    const faces = ['400 20px "IBM Plex Sans KR"', '500 20px "IBM Plex Sans KR"', '600 20px "IBM Plex Sans KR"', '700 20px "IBM Plex Sans KR"',
      '500 20px "Space Grotesk"', '700 20px "Space Grotesk"', '400 20px "JetBrains Mono"', '500 20px "JetBrains Mono"', '600 20px "JetBrains Mono"'];
    const sample = '패스트패스 교통 공익신고 영상 판독 0123456789';
    await Promise.all(faces.map(f => document.fonts.load(f, sample).catch(() => null)));
    for (let t = 0; t < 55; t += 2.5) window.renderAt(t); // touch every scene so all glyphs load
    await document.fonts.ready;
  });
  if (errors.length) { console.error('page errors:', errors); process.exit(1); }

  const stillsArg = process.argv.indexOf('--stills');
  if (stillsArg > -1) {
    const times = process.argv[stillsArg + 1].split(',').map(Number);
    const outDir = process.env.STILLS_DIR || DIR;
    for (const t of times) {
      await page.evaluate(t => window.renderAt(t), t);
      const f = path.join(outDir, `still-${String(t).replace('.', '_')}.png`);
      await page.screenshot({ path: f });
      console.log(f);
    }
    await browser.close();
    return;
  }

  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const total = Math.round(DUR * FPS);
  for (let i = 0; i < total; i++) {
    await page.evaluate(t => window.renderAt(t), i / FPS);
    const buf = await page.screenshot({ type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % (FPS * 5) === 0) console.log(`frame ${i}/${total}`);
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', c => (c === 0 ? res() : rej(new Error('ffmpeg exited ' + c)))));
  await browser.close();
  console.log('wrote', OUT);
})().catch(e => { console.error(e); process.exit(1); });
