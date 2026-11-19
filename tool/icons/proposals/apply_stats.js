// node apply_stats.js — writes the picked stat icons as 48px webp into assets/images/icons.
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { STATS, png } = require('./build_stats.js');
const OUT = path.resolve(__dirname, '../../../assets/images/icons');
// picks: stat key -> [file name, index in its list]
const PICKS = JSON.parse(fs.readFileSync(path.join(__dirname, 'stat_picks.json'), 'utf8'));
(async () => {
  for (const [name, key, , list] of STATS) {
    const p = PICKS[key]; if (!p) continue;
    const img = await loadImage(png(list['ABCDE'.indexOf(p.v)][2]));
    const c = createCanvas(48, 48), g = c.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
    fs.writeFileSync(path.join(OUT, p.file + '.webp'), c.toBuffer('image/webp', 95)); console.log('wrote', p.file);
  }
})();
