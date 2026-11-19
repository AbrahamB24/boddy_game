// node apply_stats2.js — writes the picked work-stat icons (those without an existing icon) into assets/images/icons.
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { STATS, png } = require('./build_stats2.js');
const OUT = path.resolve(__dirname, '../../../assets/images/icons');
const PICKS = { gathering: ['statGathering', 'B'], production: ['statProduction', 'A'], crafting: ['statCrafting', 'A'], trade: ['statTrade', 'B'] };
(async () => {
  for (const [, key, , list] of STATS) {
    const p = PICKS[key]; if (!p) continue;
    const img = await loadImage(png(list['ABCDE'.indexOf(p[1])][2]));
    const c = createCanvas(48, 48), g = c.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
    fs.writeFileSync(path.join(OUT, p[0] + '.webp'), c.toBuffer('image/webp', 95)); console.log('wrote', p[0]);
  }
})();
