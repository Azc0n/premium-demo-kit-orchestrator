// Renders a clip's frames with headless Chrome, then (unless --no-encode) encodes the mp4.
//
//   node render.js <clip dir> [--fps 60] [--from 0] [--to 20] [--preview t1,t2,...]
//
// <clip dir> holds config.js (CONFIG), the bezel PNG and recframes/ (the take, extracted at CONFIG.fps).
// Output: <clip dir>/outframes/f00000.png … and <clip dir>/<CONFIG.output || 'clip.mp4'>.
// --preview renders only the listed seconds as <clip dir>/preview_<t>.png (quick layout checks).
const puppeteer = require('puppeteer-core');
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');

const args = process.argv.slice(2);
const clipDir = path.resolve(args[0] || '.');
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const configPath = path.join(clipDir, opt('config', 'config.js'));   // --config mesh-config.js: an alternative config in the clip dir
if (!fs.existsSync(configPath)) { console.error('no config.js in ' + clipDir); process.exit(1); }
const CONFIG = (() => { const m = {}; new Function('module', fs.readFileSync(configPath, 'utf8') + ';module.exports=CONFIG;')(m); return m.exports; })();
const fps = +opt('fps', CONFIG.fps || 60), loop = CONFIG.loop || 20;
const from = +opt('from', 0), to = +opt('to', loop);
const preview = opt('preview', null);
const noEncode = args.includes('--no-encode');

// the page is served from the clip directory so relative paths (recframes/, bezel.png) resolve there;
// engine.js / devices.js / composite.html live in this tools folder
const toolsDir = __dirname;
const pageHtml = fs.readFileSync(path.join(toolsDir, 'composite.html'), 'utf8')
  .replace('src="engine.js"', `src="file://${toolsDir}/engine.js"`)
  .replace('src="devices.js"', `src="file://${toolsDir}/devices.js"`);
// the per-frame screen palette (mesh_palette.py) is inlined so the page needs no fetch
const palettePath = CONFIG.meshPalette ? path.join(clipDir, CONFIG.meshPalette) : null;
const paletteTag = palettePath && fs.existsSync(palettePath) ? `<script>window.MESH_PALETTE=${fs.readFileSync(palettePath, 'utf8')};</script>` : '';
const pagePath = path.join(clipDir, '.composite.html');
fs.writeFileSync(pagePath, pageHtml.replace('<script src="config.js"></script>', `${paletteTag}<script src="${path.basename(configPath)}"></script>`));

const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

(async () => {
  const browser = await puppeteer.launch({ executablePath: chrome, headless: 'new', args: ['--hide-scrollbars', '--force-device-scale-factor=1', '--font-render-hinting=none', '--allow-file-access-from-files'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1920, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + pagePath, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  const [W, H] = await page.evaluate(() => window.CANVAS || [1920, 1920]);   // CONFIG.screenOnly → the screen's own size
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  if (preview) {
    for (const t of preview.split(',')) {
      await page.evaluate(t => window.seek(+t), t);
      await page.screenshot({ path: path.join(clipDir, `preview_${t}.png`), type: 'png', clip: { x: 0, y: 0, width: W, height: H } });
    }
    await browser.close();
    return;
  }
  const outDir = path.join(clipDir, 'outframes');
  fs.mkdirSync(outDir, { recursive: true });
  const total = Math.round(loop * fps), t0 = Date.now();
  for (let i = Math.round(from * fps); i < Math.min(total, Math.round(to * fps)); i++) {
    await page.evaluate(t => window.seek(t), i / fps);
    await page.screenshot({ path: path.join(outDir, `f${String(i).padStart(5, '0')}.png`), type: 'png', clip: { x: 0, y: 0, width: W, height: H } });
    if (i % 120 === 0) console.log(`frame ${i}/${total} ${(Date.now() - t0) / 1000 | 0}s`);
  }
  await browser.close();
  if (!noEncode) {
    const ff = require('ffmpeg-static');
    const out = path.join(clipDir, CONFIG.output || 'clip.mp4');
    execFileSync(ff, ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(outDir, 'f%05d.png'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-r', String(fps), out], { stdio: 'inherit' });
    console.log('encoded ' + out);
  }
})();
