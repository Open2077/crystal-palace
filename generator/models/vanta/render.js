// node render.js OUTDIR: the security consoles' three pictures (pics.html), 1600 x 900 each
const { chromium } = require('playwright'), path = require('path');
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1600, height: 900 } });
  for (const m of ['main', 'cams', 'ops']) { await p.goto('file://' + path.join(__dirname, 'pics.html') + '?m=' + m); await p.waitForTimeout(400); await p.screenshot({ path: path.join(process.argv[2], 'vanta_' + m + '.png') }); }
  await b.close();
})();
