// usage: node render.js <projectDir> <full|sheet|cover> [times-json]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
(async () => {
  const pdir = path.resolve(process.argv[2]), mode = process.argv[3] || 'full';
  const work = path.join(pdir, 'work'), tl = JSON.parse(fs.readFileSync(path.join(work, 'timeline.json')));
  const PREV = !!process.env.PREVIEW; const FPS = PREV ? 12 : 30, TOTAL = tl.total;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: PREV ? 0.5 : 1 });
  page.on('console', m => console.log('console:', m.text()));
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.goto('file://' + path.join(__dirname, 'engine.html'));
  await page.evaluate(w => setWords(w), JSON.parse(fs.readFileSync(path.join(work, 'words.json'))));
  const hd = path.join(pdir, 'assets', 'photos_hd');
  const urls = tl.photos.map(p => { const base = path.basename(p.file).replace(/\.[^.]+$/, ''); const f = path.join(hd, base + '.jpg'); return 'file://' + (fs.existsSync(f) ? f : path.join(pdir, 'assets', p.file)); });
  await page.evaluate(l => setPhotos(l), urls);
  await page.evaluate(t => setTimeline(t), tl);
  { // marka logosu: proje (project.brand_logo) > kit/brand/<marka>.png; yoksa yazı olarak çizilir
    const b = (tl.project.brand || '').toLowerCase();
    const cand = [tl.project.brand_logo && path.join(pdir, tl.project.brand_logo), path.join(__dirname, '..', 'brand', b + '.png')].filter(Boolean);
    const lp = cand.find(f => fs.existsSync(f));
    if (lp && tl.project.brand_logo !== false) console.log('logo:', lp, await page.evaluate(u => setBrandLogo(u), 'file://' + lp));
  }
  await page.evaluate(async () => { await Promise.all([document.fonts.load('800 60px Syne'), document.fonts.load('700 30px Syne'), document.fonts.load('italic 400 100px "Instrument Serif"')]); await document.fonts.ready; });
  if (mode === 'cover') {
    await page.evaluate(() => renderCover());
    await page.screenshot({ path: path.join(pdir, 'cover.jpg'), type: 'jpeg', quality: 95 });
  } else if (mode === 'sheet') {
    const times = JSON.parse(process.argv[4]); const dir = path.join(work, 'shots'); fs.mkdirSync(dir, { recursive: true });
    for (const t of times) { await page.evaluate(t => render(t), t); await page.screenshot({ path: path.join(dir, `t${String(t).replace('.', '_')}.jpg`), type: 'jpeg', quality: 80 }); }
  } else {
    const out = path.join(work, PREV ? 'preview_silent.mp4' : 'silent.mp4');
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', PREV ? 'veryfast' : 'fast', '-crf', PREV ? '30' : '18', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(FPS * TOTAL);
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => render(t), i / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: PREV ? 60 : 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 100 === 0) console.log('frame', i, '/', n);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
