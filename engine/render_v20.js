const { chromium } = require('playwright');
const fs = require('fs');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const dir = __dirname;
  const mode = process.argv[2] || 'full';
  const FPS = 25, TOTAL = parseFloat(process.env.TOTAL || '65.4');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('console', m => console.log('console:', m.text()));
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.goto('file://' + path.join(dir, 'index.html'));
  await page.evaluate(w => setWords(w), JSON.parse(fs.readFileSync(path.join(dir, 'words.json'), 'utf8')));
  const pdir = path.join(dir, 'photos');
  const plist = fs.existsSync(pdir) ? fs.readdirSync(pdir).filter(f => /\.(jpe?g|png|webp)$/i.test(f)).sort().map(f => 'file://' + path.join(pdir, f)) : [];
  console.log('photos:', plist.length);
  await page.evaluate(l => setPhotos(l), plist);
  await page.evaluate(b => setBeats(b), JSON.parse(fs.readFileSync(path.join(dir, 'song/analysis.json'), 'utf8')).beats);
  if (fs.existsSync(path.join(dir, 'anchors.json'))) await page.evaluate(a => setWarp(a), JSON.parse(fs.readFileSync(path.join(dir, 'anchors.json'), 'utf8')));
  await page.evaluate(() => buildShots());
  await page.evaluate(() => buildCues());
  await page.evaluate(async () => { await Promise.all([document.fonts.load('800 60px Syne'),document.fonts.load('700 30px Syne'),document.fonts.load('italic 400 100px "Instrument Serif"')]); await document.fonts.ready; });
  if (mode === 'timing') {
    fs.writeFileSync(path.join(dir, 'timing.json'), JSON.stringify(await page.evaluate(() => timing())));
  } else if (mode === 'cover') {
    await page.evaluate(() => renderCover());
    await page.screenshot({ path: path.join(dir, 'cover.jpg'), type: 'jpeg', quality: 95 });
  } else if (mode === 'sheet') {
    const times = JSON.parse(process.argv[3]);
    fs.mkdirSync(path.join(dir, 'shots'), { recursive: true });
    for (const t of times) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: path.join(dir, 'shots', `t${String(t).replace('.', '_')}.jpg`), type: 'jpeg', quality: 80 });
    }
  } else {
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', '-crf', '18', path.join(dir, 'silent.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(FPS * TOTAL);
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => render(t), i / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 100 === 0) console.log('frame', i, '/', n);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
