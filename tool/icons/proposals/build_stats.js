// node build_stats.js <out.html> [<preview.png>] — the five combat stats, five icon ideas each.
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, thick, minus, both, ring, heart, star } = require('./engine.js');
const uri = (buf) => `data:image/png;base64,${buf.toString('base64')}`;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

// ---- HP ----
const H = (c, x = 12, y = 12.5, s = 9.2) => c.shape(heart(x, y, s), 'red', 'orb');
const hp = [
  ['Herz', 'Das klassische Herz', (c) => { H(c); c.px(6, 8, 'face', 4); c.px(7, 7, 'face', 4); }],
  ['Herzschlag', 'Herz mit Puls-Linie', (c) => { H(c); const P = [[3, 12], [8, 12], [10, 7], [13, 17], [15, 12], [21, 12]]; for (let i = 1; i < P.length; i++) c.line(...P[i - 1], ...P[i], 'face', 4); }],
  ['Heilkreuz', 'Herz mit weissem Kreuz', (c) => { H(c); c.shape(rect(10.5, 8, 13.5, 17), 'face', 'flat', -0.1); c.shape(rect(7.5, 11, 16.5, 14), 'face', 'flat', -0.1); }],
  ['Goldring', 'Kleines Herz im Goldring', (c) => { c.shape(ring(12, 12, 10.5, 8.8), 'gold', 'orb'); H(c, 12, 12.7, 6); c.px(9, 10, 'face', 4); }],
  ['Heiltrank', 'Rotes Fläschchen', (c) => { c.shape(rect(10, 2, 14, 7), 'ice', 'diag'); c.shape(rect(9.5, 1.5, 14.5, 3), 'leather', 'vert'); c.shape(ell(12, 15, 8, 7), 'ice', 'orb'); c.shape(ell(12, 16, 6.4, 5.2), 'red', 'orb'); c.px(8, 12, 'face', 4); }],
];
// ---- Attack ----
const blade = (c) => {
  c.shape(thick(20, 3, 10, 13, 3, 'steel'), 'steel', 'diag'); c.shape(thick(7, 10, 13, 16, 2), 'gold', 'vert'); c.shape(thick(9, 15, 5, 19, 2), 'leatherd', 'vert');
  c.shape(ell(4, 20, 1.7, 1.7), 'gold', 'orb');
};
const attack = [
  ['Schwert', 'Ein Schwert, schräg', (c) => blade(c)],
  ['Gekreuzt', 'Zwei gekreuzte Schwerter', (c) => { blade(c); c.shape(thick(4, 3, 14, 13, 2.6), 'steel', 'diag'); c.shape(thick(17, 10, 11, 16, 2), 'gold', 'vert'); c.shape(thick(15, 15, 19, 19, 2), 'leatherd', 'vert'); c.shape(ell(20, 20, 1.6, 1.6), 'gold', 'orb'); }],
  ['Axt', 'Kriegsaxt', (c) => { c.shape(thick(5, 21, 17, 5, 2.2), 'wood', 'vert'); c.shape(poly([[11, 3], [19, 2], [22, 8], [18, 13], [14, 10]]), 'steel', 'diag'); c.px(18, 5, 'face', 4); }],
  ['Krallen', 'Drei Kratzspuren', (c) => { for (const k of [-5, 0, 5]) c.shape(poly([[13 + k, 2], [15.4 + k, 2], [9.4 + k, 22], [7 + k, 22]]), 'red', 'diag'); }],
  ['Treffer', 'Zackiger Schlag-Stern', (c) => { c.shape(star(12, 12, 11, 5.4, 9), 'orange', 'orb'); c.shape(star(12, 12, 6.2, 3, 9), 'goldl', 'orb'); }],
];
// ---- Defense ----
const SH = [[4, 3], [20, 3], [20, 12], [12, 22], [4, 12]];
const defense = [
  ['Wappenschild', 'Blau mit Stahlrand', (c) => { c.shape(poly(SH), 'steel', 'diag'); c.shape(poly([[6, 5], [18, 5], [18, 11.5], [12, 19.5], [6, 11.5]]), 'blue', 'diag'); c.shape(rect(11, 6, 13, 16), 'steel', 'flat', 0.1); }],
  ['Rundschild', 'Holz mit Eisenbuckel', (c) => { c.shape(ell(12, 12, 10, 10), 'wood', 'orb'); c.shape(ring(12, 12, 10, 8.6), 'iron', 'flat'); c.shape(ell(12, 12, 3.4, 3.4), 'steel', 'orb'); for (let a = 0; a < 6; a++) c.px(12 + 6.4 * Math.cos(a * 1.047), 12 + 6.4 * Math.sin(a * 1.047), 'woodl', 4); }],
  ['Turmschild', 'Hoch, aus Stahl', (c) => { c.shape(rect(5, 2, 18, 21), 'steel', 'diag'); c.shape(rect(5, 2, 18, 4), 'iron', 'vert'); c.shape(rect(10, 9, 13, 16), 'iron', 'vert', 0.1); for (const [x, y] of [[7, 5], [16, 5], [7, 19], [16, 19]]) c.px(x, y, 'face', 4); }],
  ['Helm', 'Ritterhelm mit Visier', (c) => { c.shape(minus(ell(12, 12, 8.5, 9.5), rect(0, 19, 24, 24)), 'steel', 'orb'); c.shape(rect(5, 13, 8, 20), 'steel', 'vert'); c.shape(rect(16, 13, 19, 20), 'steel', 'vert'); c.shape(rect(8, 11.5, 16, 13.5), 'black', 'flat'); c.shape(rect(11, 13.5, 13, 19), 'iron', 'vert'); }],
  ['Brustpanzer', 'Plattenrüstung', (c) => { c.shape(poly([[5, 4], [9, 3], [12, 5], [15, 3], [19, 4], [20, 12], [17, 21], [7, 21], [4, 12]]), 'steel', 'diag'); c.shape(rect(6.5, 14.5, 17.5, 16.5), 'gold', 'vert'); c.shape(rect(11.4, 6, 12.6, 14), 'iron', 'flat'); c.px(12, 15.5, 'face', 4); }],
];
// ---- Speed ----
const chev = (x) => poly([[x, 4], [x + 8, 12], [x, 20], [x - 3.6, 20], [x + 4.4, 12], [x - 3.6, 4]]);
const speed = [
  ['Flügel', 'Ein weisser Flügel', (c) => { c.shape(poly([[2, 18], [5, 9], [12, 4], [21, 3], [18, 8], [20, 10], [15, 13], [16, 15], [11, 16], [9, 20], [5, 20]]), 'face', 'diag'); c.line(5, 17, 18, 6, 'ice', 3); c.line(8, 17, 17, 10, 'ice', 3); }],
  ['Doppelpfeil', 'Zwei Pfeilspitzen nach vorn', (c) => { c.shape(chev(5), 'orange', 'diag'); c.shape(chev(13), 'gold', 'diag'); }],
  ['Tempo-Streifen', 'Drei Speed-Linien', (c) => { for (const [y, l, x0] of [[6, 18, 5], [12, 21, 2], [18, 16, 6]]) c.shape(poly([[x0, y - 1.2], [l, y - 1.2], [l + 3, y], [l, y + 1.2], [x0, y + 1.2]]), 'ice', 'vert'); }],
  ['Stoppuhr', 'Uhr mit Tempo-Strichen', (c) => { c.shape(rect(10.5, 2, 13.5, 4.5), 'iron', 'vert'); c.shape(ell(13, 14, 8, 8), 'steel', 'orb'); c.shape(ell(13, 14, 6.4, 6.4), 'face', 'orb', -0.25); c.line(13, 14, 13, 9, 'black', 2); c.line(13, 14, 16, 16, 'black', 2); for (const y of [9, 13, 17]) c.line(1, y, 4, y, 'orange', 2); }],
  ['Flügelschuh', 'Stiefel mit kleinem Flügel', (c) => { c.shape(poly([[8, 3], [15, 3], [15, 12], [21, 15], [21, 20], [7, 20], [7, 13]]), 'leather', 'diag'); c.shape(rect(7, 19, 21, 21.5), 'leatherd', 'vert'); c.shape(poly([[1, 6], [7, 5], [6, 9], [2, 9]]), 'face', 'diag'); c.shape(poly([[0.5, 10], [6, 10], [5, 13], [2, 13]]), 'face', 'diag'); }],
];
// ---- Catch rate ----
const catchRate = [
  ['Fangball', 'Roter Ball mit Knopf', (c) => { c.shape(ell(12, 12, 9.5, 9.5), 'face', 'orb'); c.shape(both(ell(12, 12, 9.5, 9.5), rect(0, 0, 24, 11)), 'red', 'orb'); c.shape(rect(2.5, 11, 21.5, 13), 'black', 'flat'); c.shape(ring(12, 12, 3.8, 2.4), 'black', 'flat'); c.shape(ell(12, 12, 2.4, 2.4), 'face', 'orb'); }],
  ['Netz', 'Fangnetz mit Griff', (c) => { c.shape(ell(11, 10, 9, 9), 'sand', 'flat', -0.1); c.shape(both(ell(11, 10, 7.6, 7.6), (x, y) => Math.floor(x + y) % 4 !== 0 && Math.floor(x - y + 48) % 4 !== 0), 'iron', 'flat', 0.6); c.shape(ring(11, 10, 9, 7.6), 'wood', 'orb'); c.shape(thick(17, 16, 22, 21, 2.2), 'wood', 'vert'); }],
  ['Zielscheibe', 'Treffsicher', (c) => { c.shape(ell(11, 12, 9.5, 9.5), 'red', 'orb'); c.shape(ell(11, 12, 7, 7), 'face', 'orb'); c.shape(ell(11, 12, 4.6, 4.6), 'red', 'orb'); c.shape(ell(11, 12, 2, 2), 'face', 'orb'); c.shape(thick(21, 2, 12, 11, 1.1), 'wood', 'vert'); c.shape(poly([[19, 1], [23, 1], [23, 5]]), 'face', 'flat'); }],
  ['Pfote', 'Tatzenabdruck', (c) => { c.shape(ell(12, 15.5, 5.6, 4.6), 'paw', 'orb'); for (const [x, y, r] of [[5.5, 10, 2.2], [9.5, 5.5, 2.4], [14.5, 5.5, 2.4], [18.5, 10, 2.2]]) c.shape(ell(x, y, r, r * 1.2), 'paw', 'orb'); }],
  ['Käfig', 'Fangkäfig', (c) => { c.shape(rect(3, 3, 20, 5.5), 'iron', 'vert'); c.shape(rect(3, 18, 20, 21), 'iron', 'vert'); for (const x of [4.5, 8, 11.5, 15, 18.5]) c.shape(rect(x, 5.5, x + 1.2, 17.5), 'steel', 'diag'); c.shape(ell(11.5, 12, 2.4, 2.4), 'paw', 'orb'); }],
];
const STATS = [
  ['HP', 'hp', 'Wie viel Schaden das Monster aushält, bevor es umfällt.', hp],
  ['Attack', 'attack', 'Wie viel Schaden das Monster austeilt.', attack],
  ['Defense', 'defense', 'Wie viel Schaden das Monster abwehrt.', defense],
  ['Speed', 'speed', 'Wer im Kampf zuerst dran ist; beschleunigt auch Expeditionen.', speed],
  ['Catch Rate', 'catchRate', 'Die Chance, ein wildes Monster zu fangen.', catchRate],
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
html = html.replace('<title>Icons Ära 1</title>', '<title>Stat-Icons</title>').replace('<h1>Icons Ära 1</h1>', '<h1>Stat-Icons</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Fünf Vorschläge pro Stat, im Stil der übrigen Icons. Anwählen und kopieren wie bisher.</p>').replace(/<div class="stats">[\s\S]*?<\/div>/, '<div class="stats"><span><b>5</b> Stats</span><span><b>25</b> Icons</span></div>')
  .replace('{{BODY}}', body).replace(/<footer>[\s\S]*?<\/footer>/, '').replace('</style>', '.want{margin:.5rem 0 0;max-width:62ch}\n</style>');
fs.writeFileSync(process.argv[2], html);
if (process.argv[3]) (async () => {
  const S = 96, cs = createCanvas(5 * S + 20, 5 * S + 20), g = cs.getContext('2d'); g.fillStyle = '#243645'; g.fillRect(0, 0, cs.width, cs.height); g.imageSmoothingEnabled = false;
  for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) g.drawImage(await loadImage(png(STATS[r][3][k][2])), 10 + k * S, 10 + r * S, S - 6, S - 6);
  fs.writeFileSync(process.argv[3], cs.toBuffer('image/png'));
})();
