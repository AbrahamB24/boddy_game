// Every bottom-menu icon trimmed to its content and fitted into the same square, so all weigh the same
// (user 2026-12-05). node make_menu_icons.js
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const DIR = '../../../assets/images/icons/';
const SRC = { build: 'hammer', monsters: 'paw', map: 'map', social: 'groups', bag: 'backpack', profile: 'person', expedition: 'globe',
  healing: 'medical', crafting: 'gold_crafting', guild: 'guild', breeding: 'gold_heart', hatchery: 'gold_egg', school: 'book', training: 'swords', market: 'bank' };
const OUT = 96, FIT = 88;
// One shared gold ramp (dark outline -> brown -> gold -> pale gold). Every icon is mapped through it after its
// own luminance is stretched to the same range, so they all read as the same metal (user 2026-12-05).
const RAMP = [[0, [0x2a, 0x16, 0x04]], [0.18, [0x6e, 0x3e, 0x08]], [0.5, [0xc8, 0x88, 0x14]], [0.8, [0xf2, 0xc2, 0x3a]], [1, [0xff, 0xea, 0x90]]];
function ramp(t) {
  for (let i = 1; i < RAMP.length; i++) if (t <= RAMP[i][0]) {
    const [t0, a] = RAMP[i - 1], [t1, b] = RAMP[i], u = (t - t0) / (t1 - t0);
    return a.map((v, k) => v + (b[k] - v) * u);
  }
  return RAMP[RAMP.length - 1][1];
}
function unify(g, w, h) {
  const id = g.getImageData(0, 0, w, h), d = id.data, ls = [];
  for (let p = 0; p < d.length; p += 4) if (d[p + 3] > 40) ls.push(0.3 * d[p] + 0.59 * d[p + 1] + 0.11 * d[p + 2]);
  ls.sort((a, b) => a - b);
  const lo = ls[Math.floor(ls.length * 0.03)], hi = ls[Math.floor(ls.length * 0.97)];
  for (let p = 0; p < d.length; p += 4) {
    if (!d[p + 3]) continue;
    const l = 0.3 * d[p] + 0.59 * d[p + 1] + 0.11 * d[p + 2];
    const c = ramp(Math.min(1, Math.max(0, (l - lo) / Math.max(1, hi - lo))));
    d[p] = c[0]; d[p + 1] = c[1]; d[p + 2] = c[2];
  }
  g.putImageData(id, 0, 0);
}
(async () => {
  for (const [k, s] of Object.entries(SRC)) {
    const im = await loadImage(DIR + s + '.webp');
    const c = createCanvas(im.width, im.height), g = c.getContext('2d'); g.drawImage(im, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] > 40) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const w = x1 - x0 + 1, h = y1 - y0 + 1, sc = FIT / Math.max(w, h);
    const o = createCanvas(OUT, OUT), og = o.getContext('2d'); og.imageSmoothingEnabled = false;
    og.drawImage(c, x0, y0, w, h, (OUT - w * sc) / 2, (OUT - h * sc) / 2, w * sc, h * sc);
    unify(og, OUT, OUT);
    fs.writeFileSync(DIR + 'menu_' + k + '.webp', o.toBuffer('image/webp', 100));
  }
})();
