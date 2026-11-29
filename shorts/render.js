// shorts.html 을 30fps 프레임으로 찍어 ffmpeg 로 MP4(1080x1920) 를 만든다.
// 사용법: node render.js <작업폴더> <출력.mp4> [장면 HTML, 기본 shorts.html]
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const FPS = 30;
const work = path.resolve(process.argv[2] || 'build');
const out = path.resolve(process.argv[3] || 'gochugaru-shorts.mp4');
const html = process.argv[4] || 'shorts.html';
fs.mkdirSync(work, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, html));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(1000);

  const meta = await page.evaluate(() => ({ cues: window.CUES, scenes: window.SCENE_STARTS, dur: window.DURATION, music: window.MUSIC || null }));
  fs.writeFileSync(path.join(work, 'cues.json'), JSON.stringify(meta));
  const audio = path.join(work, 'audio.wav');
  execFileSync('python3', ['-I', path.join(__dirname, 'music.py'), path.join(work, 'cues.json'), audio], { stdio: 'inherit' });

  const ff = spawn('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-i', audio,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(FPS),
    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out,
  ], { stdio: ['pipe', 'inherit', 'inherit'] });

  const frames = Math.round(meta.dur * FPS);
  for (let i = 0; i < frames; i++) {
    await page.evaluate((t) => window.render(t), i / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`frame ${i}/${frames}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
  console.log('done', out);
})();
