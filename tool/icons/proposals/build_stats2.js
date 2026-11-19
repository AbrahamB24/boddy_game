// node build_stats2.js <out.html> [<preview.png>] — the nine work stats, five icon ideas each.
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, thick, minus, both, ring, heart, star } = require('./engine.js');
const uri = (buf) => `data:image/png;base64,${buf.toString('base64')}`;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const sack = (c, ramp = 'leather') => { c.shape(ell(12, 15, 7.8, 7), ramp, 'orb'); c.shape(rect(9.5, 5, 14.5, 9.5), ramp, 'vert'); c.shape(rect(8.5, 8, 15.5, 9.6), 'red', 'vert'); };
const crate = (c, x0, y0, x1, y1) => { c.shape(rect(x0, y0, x1, y1), 'wood', 'diag'); c.shape(rect(x0, y0, x1, y0 + 1.3), 'woodl', 'flat'); c.shape(rect(x0, y1 - 1.3, x1, y1), 'woodl', 'flat'); c.shape(thick(x0 + 1, y0 + 1, x1 - 1, y1 - 1, 1.2), 'woodl', 'flat', 0.1); };

const gathering = [
  ['Korb', 'Mit Äpfeln', (c) => { c.shape(poly([[4, 11], [20, 11], [17, 21], [7, 21]]), 'leather', 'diag'); c.shape(minus(ring(12, 11, 7.4, 5.8), rect(0, 11, 24, 24)), 'leatherd', 'orb'); c.shape(ell(9, 10, 2.6, 2.6), 'red', 'orb'); c.shape(ell(15, 9.6, 2.6, 2.6), 'green', 'orb'); c.line(6, 15, 18, 15, 'leatherd', 2); }],
  ['Sichel', 'Zum Ernten', (c) => { c.shape(both(ring(12, 12, 9.5, 6), (x, y) => y < 13 && x > 3), 'steel', 'diag'); c.shape(thick(5, 13, 4, 21, 2.6), 'wood', 'vert'); }],
  ['Ähre', 'Getreide', (c) => { c.shape(thick(12, 22, 12, 7, 1.3), 'green', 'vert'); for (const y of [4, 7.5, 11, 14.5]) { c.shape(ell(9.2, y + 1, 1.8, 2.6), 'goldl', 'orb'); c.shape(ell(14.8, y + 1, 1.8, 2.6), 'gold', 'orb'); } c.shape(ell(12, 3, 1.6, 2.6), 'goldl', 'orb'); }],
  ['Beutel', 'Sammelbeutel', (c) => sack(c)],
  ['Pilz', 'Sammelgut', (c) => { c.shape(minus(ell(12, 11, 9, 7.5), rect(0, 11, 24, 24)), 'red', 'orb'); c.shape(rect(9, 11, 15, 20), 'face', 'vert'); for (const [x, y] of [[8, 7], [13, 6], [16.5, 9]]) c.shape(ell(x, y, 1.4, 1.2), 'face', 'flat'); }],
];
const production = [
  ['Zahnrad', 'Wie eine Fabrik', (c) => c.shape(minus(star(12, 12, 10.6, 7.8, 10), ell(12, 12, 3.4, 3.4)), 'steel', 'orb')],
  ['Amboss', 'Schmiede', (c) => { c.shape(poly([[3, 8], [21, 8], [18, 12], [15, 12], [16, 17], [19, 19], [19, 21], [5, 21], [5, 19], [8, 17], [9, 12], [6, 12]]), 'iron', 'diag'); c.shape(rect(3, 7, 21, 9), 'steel', 'flat'); }],
  ['Fabrik', 'Mit Schornstein', (c) => { c.shape(rect(4, 12, 20, 21), 'clay', 'diag'); c.shape(rect(15, 5, 18.5, 12), 'coal', 'vert'); c.shape(ell(17, 3.4, 2.4, 1.8), 'silver', 'orb'); for (const x of [6.5, 11]) c.shape(rect(x, 14.5, x + 2.6, 17.5), 'goldl', 'flat'); }],
  ['Warenstapel', 'Drei Kisten', (c) => { crate(c, 2.5, 12, 11.5, 21); crate(c, 12.5, 12, 21.5, 21); crate(c, 7, 3, 17, 11.5); }],
  ['Barren', 'Fertiges Metall', (c) => { c.shape(poly([[3, 19], [7, 10], [17, 10], [21, 19]]), 'gold', 'diag'); c.shape(rect(7, 10, 17, 12.5), 'goldl', 'flat'); c.px(9, 14, 'face', 4); c.px(10, 13, 'face', 4); }],
];
const construction = [
  ['Hammer', 'Bauhammer', (c) => { c.shape(thick(6, 21, 15, 10, 2.6), 'wood', 'vert'); c.shape(thick(11, 5, 19, 13, 6), 'iron', 'diag'); c.px(13, 6, 'face', 4); }],
  ['Kelle', 'Maurerkelle', (c) => { c.shape(poly([[3, 20], [8, 9], [19, 13]]), 'steel', 'diag'); c.shape(thick(16, 12, 21, 4, 2.4), 'wood', 'vert'); }],
  ['Mauer', 'Backsteine', (c) => { for (let r = 0; r < 5; r++) { const y = 3 + r * 3.9; for (let x = r % 2 ? -3.2 : 0; x < 24; x += 6.6) c.shape(both(rect(x + 0.5, y, x + 6.2, y + 2.9), rect(2, 0, 21.5, 24)), 'clay', 'diag'); } }],
  ['Kran', 'Baukran', (c) => { c.shape(rect(5, 3, 7.5, 22), 'orange', 'vert'); c.shape(rect(3, 3, 21, 5.5), 'orange', 'vert'); c.line(18, 6, 18, 14, 'iron', 2); c.shape(rect(15.5, 14, 20.5, 18), 'steel', 'diag'); c.shape(rect(3, 20, 10, 22), 'iron', 'flat'); }],
  ['Bauhelm', 'Schutzhelm', (c) => { c.shape(minus(ell(12, 14, 9, 9), rect(0, 14, 24, 24)), 'orange', 'orb'); c.shape(rect(2, 13.5, 22, 16.5), 'orange', 'vert'); c.shape(rect(10.5, 5, 13.5, 13.5), 'goldl', 'vert'); }],
];
const crafting = [
  ['Werkbank', 'Mit Werkzeug', (c) => { c.shape(rect(2, 10, 22, 13), 'woodl', 'vert'); c.shape(rect(4, 13, 6.5, 21), 'wood', 'vert'); c.shape(rect(17.5, 13, 20, 21), 'wood', 'vert'); c.shape(rect(8, 6, 16, 9.5), 'steel', 'diag'); c.shape(rect(6, 8, 9, 9.5), 'iron', 'flat'); }],
  ['Säge', 'Handsäge', (c) => { c.shape(poly([[4, 8], [21, 5], [21, 10], [4, 14]]), 'steel', 'diag'); for (let x = 5; x < 21; x += 2) c.px(x, 13 - (x - 4) * 0.2, 'iron', 2); c.shape(rect(1, 8.5, 5, 15), 'wood', 'vert'); }],
  ['Nadel', 'Nadel und Faden', (c) => { c.shape(thick(5, 20, 19, 4, 1.3), 'steel', 'diag'); c.shape(ring(17, 7, 2, 0.9), 'steel', 'flat'); c.shape(ell(8, 17, 3, 3), 'red', 'orb'); c.shape(thick(9, 15, 15, 12, 1), 'red', 'flat'); }],
  ['Schere', 'Zuschneiden', (c) => { c.shape(thick(6, 3, 18, 16, 2), 'steel', 'diag'); c.shape(thick(18, 3, 6, 16, 2), 'steel', 'diag'); c.shape(ring(6.5, 19, 3, 1.6), 'red', 'orb'); c.shape(ring(17.5, 19, 3, 1.6), 'red', 'orb'); }],
  ['Werkzeugkiste', 'Kiste mit Griff', (c) => { c.shape(minus(ring(12, 10, 5.4, 3.8), rect(0, 10, 24, 24)), 'iron', 'orb'); c.shape(rect(3, 10, 21, 20), 'red', 'diag'); c.shape(rect(3, 13, 21, 14.2), 'ruby', 'flat', -0.2); c.shape(rect(10, 12, 14, 15.5), 'gold', 'vert'); }],
];
const breeding = [
  ['Ei', 'Geflecktes Ei', (c) => { c.shape(ell(12, 13, 7.2, 9.2), 'face', 'orb'); for (const [x, y] of [[9, 9], [14, 12], [10, 16]]) c.shape(ell(x, y, 1.3, 1.1), 'orange', 'flat'); }],
  ['Zwei Herzen', 'Paarung', (c) => { c.shape(heart(8.2, 13, 5.6), 'red', 'orb'); c.shape(heart(15.8, 11.5, 5.6), 'pink', 'orb'); }],
  ['Schlüpfen', 'Ei mit Riss', (c) => { c.shape(ell(12, 13, 7.2, 9.2), 'face', 'orb'); const P = [[5, 12], [8, 10], [10, 13], [13, 10], [16, 13], [19, 11]]; for (let i = 1; i < P.length; i++) c.line(...P[i - 1], ...P[i], 'black', 2); }],
  ['Nest', 'Ei im Nest', (c) => { c.shape(ell(12, 11, 5, 6.4), 'face', 'orb'); c.shape(minus(ell(12, 16, 10, 5.4), rect(0, 0, 24, 14.5)), 'bark', 'diag'); c.line(4, 17, 20, 17, 'ring', 2); }],
  ['Erbgut', 'Doppelhelix', (c) => { for (let y = 2; y <= 22; y++) { const s = Math.sin(y * 0.6) * 5; c.px(12 + s, y, 'blue', 2); c.px(12 - s, y, 'pink', 2); if (y % 3 === 0) c.line(12 - s, y, 12 + s, y, 'face', 3); } }],
];
const healing = [
  ['Pflaster', 'Heftpflaster', (c) => { c.shape(thick(4, 19, 19, 4, 6.4), 'bread', 'diag'); c.shape(thick(10, 13.4, 13.4, 10, 3.6), 'face', 'flat'); c.px(8, 16, 'leatherd', 2); c.px(16, 8, 'leatherd', 2); }],
  ['Kreuz', 'Rotes Kreuz', (c) => { c.shape(rect(9, 3, 14.5, 20.5), 'red', 'diag'); c.shape(rect(3, 9, 20.5, 14.5), 'red', 'diag'); }],
  ['Verband', 'Mullbinde', (c) => { c.shape(ell(11, 12, 8.5, 8.5), 'face', 'orb'); c.shape(ell(11, 12, 3, 3), 'iron', 'orb'); c.shape(thick(15, 17, 21, 21, 3.2), 'face', 'diag'); }],
  ['Heilkraut', 'Grünes Blatt', (c) => { c.shape(poly([[12, 21], [5, 12], [8, 5], [12, 3], [16, 5], [19, 12]]), 'green', 'orb'); c.line(12, 20, 12, 6, 'leaf', 4); }],
  ['Heiltrank', 'Grünes Fläschchen', (c) => { c.shape(rect(10, 2, 14, 7), 'ice', 'diag'); c.shape(rect(9.5, 1.5, 14.5, 3), 'leather', 'vert'); c.shape(ell(12, 15, 8, 7), 'ice', 'orb'); c.shape(ell(12, 16, 6.4, 5.2), 'green', 'orb'); c.px(8, 12, 'face', 4); }],
];
const trade = [
  ['Münzstapel', 'Goldmünzen', (c) => { for (const y of [17, 13, 9]) c.shape(ell(12, y + 1, 8, 3.6), 'gold', 'vert'); c.shape(ell(12, 8, 8, 3.6), 'goldl', 'orb'); }],
  ['Waage', 'Handelswaage', (c) => { c.shape(thick(3, 7, 21, 7, 1.4), 'gold', 'vert'); c.shape(rect(11.3, 4, 12.7, 20), 'gold', 'vert'); c.shape(rect(7, 20, 17, 21.6), 'gold', 'vert'); c.shape(poly([[1.5, 10], [8.5, 10], [5, 15]]), 'brass', 'diag'); c.shape(poly([[15.5, 10], [22.5, 10], [19, 15]]), 'brass', 'diag'); c.line(5, 7, 5, 10, 'gold', 2); c.line(19, 7, 19, 10, 'gold', 2); }],
  ['Geldbeutel', 'Mit Münze', (c) => { sack(c); c.shape(ell(12, 16, 3.4, 3.4), 'gold', 'orb'); }],
  ['Karren', 'Handelskarren', (c) => { c.shape(rect(3, 8, 18, 15), 'wood', 'diag'); c.shape(rect(3, 8, 18, 9.4), 'woodl', 'flat'); c.shape(ring(9, 18, 3.8, 1.8), 'iron', 'orb'); c.shape(thick(18, 13, 22, 8, 1.6), 'wood', 'vert'); c.shape(ell(8, 6.5, 2.4, 1.6), 'gold', 'orb'); c.shape(ell(13, 6.5, 2.4, 1.6), 'gold', 'orb'); }],
  ['Tausch', 'Zwei Pfeile', (c) => { c.shape(poly([[3, 6], [14, 6], [14, 3], [21, 8], [14, 13], [14, 10], [3, 10]]), 'gold', 'diag'); c.shape(poly([[21, 14], [10, 14], [10, 11], [3, 16], [10, 21], [10, 18], [21, 18]]), 'blue', 'diag'); }],
];
const logistics = [
  ['Kiste', 'Lagerkiste', (c) => crate(c, 3, 5, 21, 20)],
  ['Lagerhaus', 'Haus mit Tor', (c) => { c.shape(rect(4, 10, 20, 21), 'wall', 'diag'); c.shape(poly([[2, 10], [12, 3], [22, 10]]), 'roof', 'diag'); c.shape(rect(9, 14, 15, 21), 'door', 'vert'); }],
  ['Fass', 'Lagerfass', (c) => { c.shape(ell(12, 12, 7.4, 9.4), 'wood', 'orb'); c.shape(rect(5, 7, 19, 8.4), 'iron', 'flat'); c.shape(rect(5, 15.6, 19, 17), 'iron', 'flat'); c.px(9, 11, 'woodl', 4); }],
  ['Regal', 'Lagerregal', (c) => { c.shape(rect(3, 3, 21, 4.6), 'wood', 'vert'); c.shape(rect(3, 11.2, 21, 12.8), 'wood', 'vert'); c.shape(rect(3, 19.4, 21, 21), 'wood', 'vert'); c.shape(rect(3, 3, 4.6, 21), 'wood', 'vert'); c.shape(rect(19.4, 3, 21, 21), 'wood', 'vert'); c.shape(rect(6, 6.5, 11, 11), 'bread', 'diag'); c.shape(rect(13, 7.5, 18, 11), 'clay', 'diag'); c.shape(rect(7, 14.5, 17, 19), 'sand', 'diag'); }],
  ['Platz schaffen', 'Kiste mit Pfeil', (c) => { crate(c, 2.5, 10, 14, 21); c.shape(poly([[19, 3], [22.5, 8], [20, 8], [20, 14], [18, 14], [18, 8], [15.5, 8]]), 'blue', 'diag'); }],
];
const carry = [
  ['Rucksack', 'Mit Taschen', (c) => { c.shape(rect(6, 7, 18, 20), 'leather', 'diag'); c.shape(rect(6, 7, 18, 11), 'leatherd', 'vert'); c.shape(rect(8.5, 14, 15.5, 19), 'leatherd', 'vert'); c.shape(minus(ring(12, 7, 3.6, 2), rect(0, 7, 24, 24)), 'leatherd', 'orb'); }],
  ['Bündel', 'Am Wanderstock', (c) => { c.shape(thick(3, 21, 21, 5, 1.5), 'wood', 'vert'); c.shape(ell(17, 8, 4.8, 4.6), 'face', 'orb'); c.shape(rect(12.5, 8, 21, 9.4), 'red', 'flat'); }],
  ['Tasche', 'Tragetasche', (c) => { c.shape(rect(5, 9, 19, 21), 'orange', 'diag'); c.shape(minus(ring(9.5, 9, 3, 1.6), rect(0, 9, 24, 24)), 'leatherd', 'orb'); c.shape(minus(ring(14.5, 9, 3, 1.6), rect(0, 9, 24, 24)), 'leatherd', 'orb'); c.shape(rect(5, 13, 19, 14.4), 'leather', 'flat'); }],
  ['Gewicht', 'Schweres Gewicht', (c) => { c.shape(poly([[7, 10], [17, 10], [20.5, 21], [3.5, 21]]), 'iron', 'diag'); c.shape(minus(ring(12, 8, 3.6, 2), rect(0, 9, 24, 24)), 'iron', 'orb'); c.shape(rect(10, 14, 14, 17), 'steel', 'flat'); }],
  ['Paket', 'Verschnürt', (c) => { c.shape(rect(3.5, 6, 20.5, 20), 'sand', 'diag'); c.shape(rect(10.8, 6, 13.2, 20), 'red', 'vert'); c.shape(rect(3.5, 11.8, 20.5, 14.2), 'red', 'vert'); c.shape(ell(12, 5, 2.6, 1.8), 'red', 'orb'); }],
];
const STATS = [
  ['Gathering', 'gathering', 'Draussen auf der Karte sammeln und die Last füllen.', gathering],
  ['Production', 'production', 'In einem Produktionsgebäude Waren herstellen.', production],
  ['Construction', 'construction', 'Auf der Baustelle: beschleunigt den Bau.', construction],
  ['Crafting', 'crafting', 'An der Werkbank Gegenstände fertigen.', crafting],
  ['Breeding', 'breeding', 'In der Zuchthütte oder im Brutkasten.', breeding],
  ['Healing', 'medicine', 'Im Spital: verkürzt die Heilzeit.', healing],
  ['Trade', 'trade', 'Im Handelszentrum.', trade],
  ['Logistics', 'logistics', 'Im Lager: schafft Platz für mehr Vorrat.', logistics],
  ['Carry', 'carry', 'Wie viel Beute eine Expedition oder Karawane heimbringt.', carry],
];
const png = (f) => { const c = cv(); f(c); return c.render(); };
module.exports = { STATS, png };
if (require.main !== module) return;
let body = '';
STATS.forEach(([name, key, want, list]) => {
  const cards = list.map(([l, d, f], j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art"><img class="px sm" src="${uri(png(f))}" width="56" height="56" alt=""></span><b>${esc(l)}</b><small>${esc(d)}</small></button>`).join('');
  body += `<section class="concept" data-name="${name}" data-keys="${key}"><div class="info"><h3>${name}</h3><p class="want">${esc(want)}</p></div><div class="vars"><div class="cards">${cards}</div></div></section>`;
});
let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
html = html.replace('<title>Icons Ära 1</title>', '<title>Work-Stat-Icons</title>').replace('<h1>Icons Ära 1</h1>', '<h1>Work-Stat-Icons</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Fünf Vorschläge pro Stat, im Stil der übrigen Icons. Anwählen und kopieren wie bisher.</p>').replace(/<div class="stats">[\s\S]*?<\/div>/, '<div class="stats"><span><b>9</b> Stats</span><span><b>45</b> Icons</span></div>')
  .replace('{{BODY}}', body).replace(/<footer>[\s\S]*?<\/footer>/, '').replace('</style>', '.want{margin:.5rem 0 0;max-width:62ch}\n</style>');
fs.writeFileSync(process.argv[2], html);
if (process.argv[3]) (async () => {
  const S = 96, cs = createCanvas(5 * S + 20, 9 * S + 20), g = cs.getContext('2d'); g.fillStyle = '#243645'; g.fillRect(0, 0, cs.width, cs.height); g.imageSmoothingEnabled = false;
  for (let r = 0; r < 9; r++) for (let k = 0; k < 5; k++) g.drawImage(await loadImage(png(STATS[r][3][k][2])), 10 + k * S, 10 + r * S, S - 6, S - 6);
  fs.writeFileSync(process.argv[3], cs.toBuffer('image/png'));
})();
