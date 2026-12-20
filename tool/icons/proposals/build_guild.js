// node build_guild.js <preview.png> — ten Guild icon ideas.
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, thick, minus, both, ring, star } = require('./engine.js');
const shield = (c, x, y, w, h, ramp) => c.shape(either2(rect(x - w, y - h, x + w, y + h * 0.2), minus(ell(x, y + h * 0.2, w, h * 0.8), rect(0, 0, 24, y + h * 0.2))), ramp, 'diag');
const either2 = (a, b) => (px, py) => a(px, py) || b(px, py);
const L = [
  ['Wappen', 'Schild mit Stern', (c) => { shield(c, 12, 11, 8, 9, 'blue'); c.shape(star(12, 11, 5, 2.2), 'goldl', 'orb'); c.shape(rect(4, 2, 20, 3.4), 'gold', 'flat'); }],
  ['Banner', 'Hängende Fahne', (c) => { c.shape(rect(3, 2, 21, 3.6), 'wood', 'vert'); c.shape(poly([[5, 3], [19, 3], [19, 18], [12, 22], [5, 18]]), 'red', 'diag'); c.shape(star(12, 10, 4, 1.8), 'goldl', 'orb'); }],
  ['Handschlag', 'Zwei Hände', (c) => { c.shape(thick(2, 9, 12, 13, 5), 'skin', 'diag'); c.shape(thick(22, 9, 12, 13, 5), 'sand', 'diag'); c.shape(rect(2, 6, 5, 16), 'blue', 'vert'); c.shape(rect(19, 6, 22, 16), 'red', 'vert'); c.shape(ell(12, 13, 3.4, 2.6), 'skin', 'orb'); }],
  ['Krone', 'Gildenmeister', (c) => { c.shape(poly([[3, 18], [3, 7], [8, 12], [12, 5], [16, 12], [21, 7], [21, 18]]), 'gold', 'diag'); c.shape(rect(3, 16, 21, 19), 'goldl', 'flat'); c.px(12, 11, 'ruby', 3); c.px(7, 17, 'blue', 2); c.px(17, 17, 'green', 2); }],
  ['Gildenhaus', 'Haus mit Fahne', (c) => { c.shape(rect(4, 10, 20, 21), 'wall', 'vert'); c.shape(poly([[2, 10], [12, 3], [22, 10]]), 'roof', 'diag'); c.shape(rect(10, 14, 14, 21), 'door', 'flat'); c.line(12, 3, 12, -1, 'iron', 1); c.shape(rect(12, 0, 17, 2.4), 'gold', 'flat'); }],
  ['Gekreuzte Schwerter', 'Mit Schild', (c) => { c.shape(thick(4, 4, 20, 20, 2.4), 'steel', 'diag'); c.shape(thick(20, 4, 4, 20, 2.4), 'silver', 'diag'); shield(c, 12, 12, 5.5, 6, 'gold'); }],
  ['Siegelring', 'Mit Gildenwappen', (c) => { c.shape(ring(12, 14, 7, 4.4), 'gold', 'orb'); c.shape(rect(8, 3, 16, 9), 'goldl', 'diag'); c.shape(star(12, 6, 2.6, 1.2), 'red', 'flat'); }],
  ['Münzbeutel', 'Gildenkasse', (c) => { c.shape(ell(12, 15, 7.5, 6.5), 'leather', 'orb'); c.shape(rect(9, 5, 15, 9), 'leather', 'vert'); c.shape(rect(8, 8, 16, 9.6), 'gold', 'flat'); c.shape(ell(12, 15, 3, 3), 'goldl', 'orb'); c.px(12, 15, 'gold', 2); }],
  ['Schriftrolle', 'Gildenvertrag', (c) => { c.shape(rect(5, 4, 19, 20), 'paper', 'vert'); c.shape(ell(12, 4, 8, 1.6), 'sand', 'orb'); c.shape(ell(12, 20, 8, 1.6), 'sand', 'orb'); for (const y of [8, 11, 14]) c.line(7, y, 17, y, 'leatherd', 1); c.shape(ell(15, 17, 2.4, 2.4), 'red', 'orb'); }],
  ['Drei Figuren', 'Gruppe', (c) => { for (const [x, y, s, r] of [[6, 12, 1, 'green'], [18, 12, 1, 'red'], [12, 9, 1.25, 'blue']]) { c.shape(ell(x, y - 2.5 * s, 2.4 * s, 2.4 * s), 'skin', 'orb'); c.shape(minus(ell(x, y + 6 * s, 4 * s, 5.5 * s), rect(0, y + 6 * s, 24, 30)), r, 'orb'); } }],
];
(async () => {
  const S = 110, cs = createCanvas(5 * S + 10, 2 * (S + 22) + 10), g = cs.getContext('2d');
  g.fillStyle = '#4a3f9a'; g.fillRect(0, 0, cs.width, cs.height); g.imageSmoothingEnabled = false; g.fillStyle = '#fff'; g.font = '13px sans-serif'; g.textAlign = 'center';
  for (let i = 0; i < L.length; i++) {
    const c = cv(); L[i][2](c); const x = 5 + (i % 5) * S, y = 5 + Math.floor(i / 5) * (S + 22);
    g.drawImage(await loadImage(c.render()), x + 7, y, 96, 96); g.fillText(`${i + 1} ${L[i][0]}`, x + S / 2, y + 108);
  }
  fs.writeFileSync(process.argv[2], cs.toBuffer('image/png'));
})();
