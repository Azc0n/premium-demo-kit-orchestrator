const puppeteer = require('puppeteer-core'); const path = require('path');
(async () => { const [,, pageFile, out, w, h] = process.argv;
  const browser = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new', args: ['--hide-scrollbars'] });
  const page = await browser.newPage(); await page.setViewport({ width: +w, height: +h, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(pageFile)); await page.screenshot({ path: out, type: 'png', clip: {x:0,y:0,width:+w,height:+h} }); await browser.close(); })();
