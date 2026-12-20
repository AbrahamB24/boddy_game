// node make_gold_menu.js — gold versions of the icons the bottom menu needs (user 2026-12-05: "alle Icons unten golden").
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, rect, poly, star, ell, minus } = require('./engine.js');
const DIR = '../../../assets/images/icons/';
const lo = [0x7a, 0x4a, 0x0c], hi = [0xff, 0xe8, 0x8a];
async function gold(src, out) {
  const im = await loadImage(DIR + src + '.webp');
  const c = createCanvas(im.width, im.height), g = c.getContext('2d'); g.drawImage(im, 0, 0);
  const id = g.getImageData(0, 0, c.width, c.height), d = id.data;
  for (let p = 0; p < d.length; p += 4) {
    if (!d[p + 3]) continue;
    const l = (0.3 * d[p] + 0.59 * d[p + 1] + 0.11 * d[p + 2]) / 255;
    if (l < 0.1) continue;
    const t = Math.min(1, Math.max(0, ((l - 0.1) / 0.7)) ** 1.0);
    for (let k = 0; k < 3; k++) d[p + k] = lo[k] + (hi[k] - lo[k]) * t;
  }
  g.putImageData(id, 0, 0);
  fs.writeFileSync(DIR + out + '.webp', c.toBuffer('image/webp', 100));
}
(async () => {
  await gold('statCrafting', 'gold_crafting');
  await gold('statHp', 'gold_heart');
  await gold('egg_base', 'gold_egg');
  const c = cv();
  c.shape(rect(3, 2, 21, 3.6), 'brass', 'vert');
  c.shape(poly([[5, 3], [19, 3], [19, 18], [12, 22], [5, 18]]), 'gold', 'diag');
  c.shape(star(12, 10, 4, 1.8), 'goldl', 'orb');
  const o = createCanvas(24, 24); o.getContext('2d').drawImage(await loadImage(c.render()), 0, 0);
  fs.writeFileSync(DIR + 'guild.webp', (await loadImage(c.render())) && o.toBuffer('image/webp', 100));
})();
