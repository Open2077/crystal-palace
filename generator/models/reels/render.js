// node render.js OUTDIR: every picture of the reels (reels.html): <theme>_<symbol>.png 512 x 512, sign_<theme>.png 1024 x 128, pays_<theme>.png 1024 x 512
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const PAYS = JSON.parse(fs.readFileSync(path.join(__dirname, 'pays.json')));
const SETS = { neon: ['WD', 'S7', 'B3', 'B2', 'BR', 'CH', 'XX'], crystal: ['WD', 'SC', 'PL', 'CR', 'DM', 'AC', 'KG', 'QN', 'JK', 'TN'], combat: ['SK', 'GR', 'BD', 'CM', 'RF', 'PS', 'KN', 'AM'], jackpot: ['NE', 'JP', 'GD', 'HS', 'BL', 'DC', 'CN'] };
(async () => {
  const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1024, height: 512 } }), bad = [];
  p.on('pageerror', e => bad.push(String(e)));
  const url = 'file://' + path.join(__dirname, 'reels.html');
  for (const t in SETS) {
    for (const s of SETS[t]) { await p.goto(url + '?s=' + t + ':' + s); await p.screenshot({ path: path.join(out, t + '_' + s + '.png'), clip: { x: 0, y: 0, width: 512, height: 512 } }); }
    await p.goto(url + '?sign=' + t); await p.screenshot({ path: path.join(out, 'sign_' + t + '.png'), clip: { x: 0, y: 0, width: 1024, height: 128 } });
    await p.goto('about:blank'); await p.goto(url + '?pays=' + t + '#' + encodeURIComponent(JSON.stringify(PAYS[t]))); await p.waitForTimeout(150);
    await p.screenshot({ path: path.join(out, 'pays_' + t + '.png'), clip: { x: 0, y: 0, width: 1024, height: 512 } });
  }
  await b.close(); console.log(bad.length ? bad : 'ok');
})();
