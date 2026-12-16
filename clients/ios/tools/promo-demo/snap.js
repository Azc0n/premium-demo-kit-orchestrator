// Usage: node snap.js <page.html> <out.png> <t> [scale]
const puppeteer = require('puppeteer-core'); const path = require('path');
(async () => {
  const [,, pageFile, out, tArg='0', scaleArg='0.5'] = process.argv;
  const browser = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new', args: ['--hide-scrollbars'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1920, deviceScaleFactor: +scaleArg });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + path.resolve(pageFile), { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  for (const t of tArg.split(',')) {
    await page.evaluate(t => window.seek(+t), t);
    await page.screenshot({ path: out.replace('.png', `_${t}.png`), type: 'png' });
  }
  await browser.close();
})();
