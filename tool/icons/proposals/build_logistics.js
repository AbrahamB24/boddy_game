// node build_logistics.js <preview.png> — ten new Logistics icon ideas (the chest now belongs to Carry).
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, thick, minus, both, ring, star } = require('./engine.js');
const sack = (c, x, y, s = 1, ramp = 'sand') => { c.shape(ell(x, y + 1.5 * s, 4.4 * s, 3.6 * s), ramp, 'orb'); c.shape(rect(x - 1.6 * s, y - 3 * s, x + 1.6 * s, y - 1 * s), ramp, 'vert'); c.shape(rect(x - 2.2 * s, y - 1.8 * s, x + 2.2 * s, y - 0.8 * s), 'red', 'flat'); };
const L = [
  ['Schubkarre', 'Mit Last', (c) => { c.shape(poly([[3, 8], [19, 8], [16, 16], [6, 16]]), 'wood', 'diag'); c.shape(rect(3, 7, 19, 8.6), 'woodl', 'flat'); c.shape(thick(17, 10, 22, 6, 1.6), 'woodl', 'vert'); c.shape(ring(8, 18, 3.4, 1.4), 'iron', 'orb'); c.shape(ell(8, 6, 3, 2), 'bread', 'orb'); c.shape(ell(13, 5.6, 3, 2), 'apple', 'orb'); }],
  ['Sackstapel', 'Drei Säcke', (c) => { sack(c, 7, 16); sack(c, 17, 16); sack(c, 12, 8); }],
  ['Flaschenzug', 'Rolle mit Last', (c) => { c.shape(rect(3, 2, 21, 4), 'wood', 'vert'); c.line(12, 4, 12, 8, 'iron', 2); c.shape(ring(12, 11, 3.6, 1.4), 'steel', 'orb'); c.line(8.4, 11, 8.4, 17, 'leatherd', 2); c.line(15.6, 11, 15.6, 14, 'leatherd', 2); c.shape(rect(11, 14, 20, 21), 'wood', 'diag'); c.shape(rect(11, 14, 20, 15.2), 'woodl', 'flat'); }],
  ['Silo', 'Kornspeicher', (c) => { c.shape(rect(6, 8, 18, 21), 'stone', 'vert'); c.shape(minus(ell(12, 8, 6.4, 5), rect(0, 8, 24, 24)), 'roof', 'orb'); c.shape(rect(6, 12, 18, 13), 'iron', 'flat'); c.shape(rect(6, 17, 18, 18), 'iron', 'flat'); c.shape(rect(10, 18.4, 14, 21), 'door', 'flat'); }],
  ['Tresor', 'Stahlschrank', (c) => { c.shape(rect(3, 4, 21, 21), 'iron', 'diag'); c.shape(rect(5.5, 6.5, 18.5, 18.5), 'steel', 'diag'); c.shape(ring(12, 12.5, 3.8, 1.8), 'gold', 'orb'); c.px(12, 12.5, 'goldl', 3); c.shape(rect(4, 21, 7, 22.6), 'iron', 'flat'); c.shape(rect(17, 21, 20, 22.6), 'iron', 'flat'); }],
  ['Schloss', 'Vorhängeschloss', (c) => { c.shape(minus(ring(12, 9, 5.6, 3.4), rect(0, 9, 24, 24)), 'steel', 'orb'); c.shape(rect(5, 9, 19, 21), 'gold', 'diag'); c.shape(rect(5, 9, 19, 10.4), 'goldl', 'flat'); c.shape(ell(12, 14.2, 1.8, 1.8), 'black', 'flat'); c.shape(rect(11.2, 14.5, 12.8, 18), 'black', 'flat'); }],
  ['Schlüssel', 'Lagerschlüssel', (c) => { c.shape(ring(7, 8, 5, 2.2), 'gold', 'orb'); c.shape(thick(10, 11, 20, 21, 2.4), 'gold', 'diag'); c.shape(thick(15.5, 16.5, 19, 13, 2), 'goldl', 'flat'); c.shape(thick(18, 19, 21, 16, 2), 'goldl', 'flat'); }],
  ['Heuballen', 'Gebündelt', (c) => { c.shape(rect(3, 7, 21, 19), 'sand', 'diag'); for (const x of [8, 16]) c.shape(rect(x - 0.7, 7, x + 0.7, 19), 'leatherd', 'vert'); for (const y of [10, 13, 16]) c.line(4, y, 20, y, 'bread', 2); c.shape(rect(3, 7, 21, 8.4), 'goldl', 'flat'); }],
  ['Inventarliste', 'Klemmbrett', (c) => { c.shape(rect(4, 4, 20, 21), 'wood', 'diag'); c.shape(rect(6, 7, 18, 19), 'face', 'flat'); c.shape(rect(8.5, 2.5, 15.5, 6, ), 'steel', 'vert'); for (const y of [10, 13, 16]) { c.px(8, y, 'green', 2); c.line(11, y, 16, y, 'iron', 2); } }],
  ['Erweitern', 'Pfeile nach aussen', (c) => { c.shape(rect(8, 8, 16, 16), 'wood', 'diag'); c.shape(poly([[12, 1], [16, 6], [8, 6]]), 'blue', 'diag'); c.shape(poly([[12, 23], [16, 18], [8, 18]]), 'blue', 'diag'); c.shape(poly([[1, 12], [6, 8], [6, 16]]), 'blue', 'diag'); c.shape(poly([[23, 12], [18, 8], [18, 16]]), 'blue', 'diag'); }],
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
