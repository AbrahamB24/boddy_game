// node build_round7.js <out.html> <preview.png> — Globus + Kiste neu, 5 Vorschlaege, je Gold und Naturfarbe.
const fs = require('fs'), path = require('path');
const { cv, uri, cur, esc, tint, ell, rect, poly, thick, minus, both, ring } = require('./build_round3.js');
const T = [0.15, 0.45, 0.78];
const pal = (m) => (m === 'gold'
  ? { sea: 'brown', land: 'goldl', rim: 'gold', rimh: 'goldl', wood: 'gold', woodl: 'goldl', dark: 'brown', iron: 'goldl', fruitA: 'goldl', fruitB: 'gold' }
  : { sea: 'blue', land: 'green', rim: 'brass', rimh: 'gold', wood: 'wood', woodl: 'woodl', dark: 'bark', iron: 'steel', fruitA: 'apple', fruitB: 'bread' });
const fin = (f) => (m) => (c) => { f(c, pal(m)); if (m === 'gold') tint(c, 'gold', T); };
const inE = (cx, cy, r, p) => both(ell(cx, cy, r, r), p);
// ---- Globus ----
const gA = fin((c, p) => {
  c.shape(ell(12, 10.5, 9, 9), p.sea, 'orb');
  c.shape(inE(12, 10.5, 9, poly([[4, 8], [8, 3], [12, 5], [11, 9], [8, 13], [5, 12]])), p.land, 'orb');
  c.shape(inE(12, 10.5, 9, poly([[14, 10], [20, 8], [20, 14], [16, 18], [13, 15]])), p.land, 'orb');
  c.shape(rect(11, 19, 13, 20.5), p.rim, 'vert'); c.shape(rect(7, 20.5, 17, 22), p.rim, 'vert');
});
const gB = fin((c, p) => {
  c.shape(ell(12, 12, 10, 10), p.sea, 'orb');
  c.shape(inE(12, 12, 10, poly([[3, 8], [9, 3], [14, 6], [10, 11], [6, 15], [3, 13]])), p.land, 'orb');
  c.shape(inE(12, 12, 10, poly([[14, 12], [21, 10], [19, 18], [14, 20]])), p.land, 'orb');
  c.shape(both(ell(12, 12, 10, 10), rect(2, 11.4, 22, 12.6)), p.rim, 'flat');
  c.shape(both(ell(12, 12, 10, 10), minus(ell(12, 12, 4.6, 10), ell(12, 12, 3.6, 10))), p.rim, 'flat');
});
const gC = fin((c, p) => {
  c.shape(ell(12, 11, 8, 8), p.sea, 'orb');
  c.shape(inE(12, 11, 8, poly([[5, 8], [10, 4], [13, 8], [9, 12], [5, 12]])), p.land, 'orb');
  c.shape(inE(12, 11, 8, poly([[14, 12], [19, 11], [17, 17], [14, 16]])), p.land, 'orb');
  c.shape(ring(12, 11, 11, 9.6), p.rim, 'orb'); c.shape(rect(11, 20, 13, 21.2), p.rim, 'vert'); c.shape(rect(7, 21.2, 17, 22.6), p.rim, 'vert');
});
const gD = fin((c, p) => {
  c.shape(poly([[12, 2], [19, 5], [22, 12], [19, 19], [12, 22], [5, 19], [2, 12], [5, 5]]), p.sea, 'diag');
  c.shape(poly([[5, 5], [12, 2], [14, 8], [9, 12], [4, 11]]), p.land, 'diag');
  c.shape(poly([[14, 12], [22, 12], [19, 19], [14, 17]]), p.land, 'diag'); c.shape(poly([[9, 14], [12, 22], [5, 19]]), p.land, 'vert');
});
const gE = fin((c, p) => {
  c.shape(ell(12, 12, 10, 10), p.sea, 'orb');
  c.shape(inE(12, 12, 10, poly([[3, 7], [9, 3], [15, 7], [12, 13], [7, 15], [3, 12]])), p.land, 'orb');
  c.shape(inE(12, 12, 10, poly([[14, 13], [21, 11], [19, 20], [13, 19]])), p.land, 'orb');
  for (const [x, y, w] of [[13, 5, 5], [4, 16, 5], [10, 9, 4]]) c.shape(both(ell(12, 12, 10, 10), rect(x, y, x + w, y + 1.4)), 'face', 'flat');
});
// ---- Kiste ----
const cA = fin((c, p) => {
  c.shape(rect(2, 4, 22, 21), p.wood, 'diag'); c.shape(minus(rect(2, 4, 22, 21), rect(4.2, 6.2, 19.8, 18.8)), p.woodl, 'vert');
  c.shape(thick(4, 6, 20, 19, 2), p.woodl, 'diag'); c.shape(thick(20, 6, 4, 19, 2), p.woodl, 'diag', 0.1);
});
const cB = fin((c, p) => {
  c.shape(ell(8, 8, 3.4, 3), p.fruitA, 'orb'); c.shape(ell(15, 8, 3.4, 3), p.fruitB, 'orb');
  c.shape(rect(3, 10, 21, 21), p.wood, 'diag'); c.shape(rect(3, 10, 21, 12), p.woodl, 'vert'); c.line(5, 16, 19, 16, p.dark, 1); c.line(5, 18.5, 19, 18.5, p.dark, 1);
});
const cC = fin((c, p) => {
  c.shape(rect(2, 10, 22, 21), p.wood, 'diag'); c.shape(both(ell(12, 10, 10, 7), rect(0, 3, 24, 10)), p.woodl, 'vert');
  c.shape(rect(2, 10, 22, 12), p.rimh, 'vert'); c.shape(rect(10, 10, 14, 16), p.rimh, 'diag'); c.px(12, 13, 'black', 2);
});
const cD = fin((c, p) => {
  c.shape(rect(2, 5, 22, 21), p.wood, 'diag'); c.shape(rect(2, 5, 22, 7), p.woodl, 'vert'); c.line(3, 12, 21, 12, p.dark, 1); c.line(3, 16.5, 21, 16.5, p.dark, 1);
  for (const x of [2, 19]) c.shape(rect(x, 5, x + 2.4, 21), p.iron, 'vert'); c.shape(rect(10, 9, 14, 14), p.iron, 'diag');
});
const cE = fin((c, p) => {
  for (const [x, y, w] of [[1, 12, 10], [12, 12, 10], [6, 3, 11]]) { c.shape(rect(x, y, x + w, y + 8), p.wood, 'diag'); c.shape(rect(x, y + 3.2, x + w, y + 4.6), p.woodl, 'vert'); c.shape(rect(x, y, x + w, y + 1), p.woodl, 'vert'); }
});
module.exports = { gA, cA, gB, cC };
const cards = [['Klassisch', 'Kugel mit Fuss, Holzkiste mit Kreuzlatten', gA, cA], ['Gitter und Obst', 'Globus mit Gitternetz, offene Kiste mit Inhalt', gB, cB], ['Messing und Schatz', 'Globus im Messingring, Schatzkiste', gC, cC], ['Kantig', 'Low-Poly-Globus, Kiste mit Eisenbeschlag', gD, cD], ['Wolken und Stapel', 'Planet mit Wolken, gestapelte Kisten', gE, cE]];
const img = (f, mm) => { const c = cv(); f(mm)(c); return `<img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="">`; };
const art = (g, k) => ['gold', 'nat'].map((mm) => img(g, mm)).join('') + '<span style="width:12px"></span>' + ['gold', 'nat'].map((mm) => img(k, mm)).join('');
let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
const sec = `<section class="concept" data-name="Globus und Kiste" data-keys="globe crate"><div class="info"><h3>Globus und Kiste</h3><p class="want">Beide Icons neu: Kontinente und Meer klar lesbar, Latten sichtbar. Je Variante links der Globus, rechts die Kiste, jeweils Gold und Naturfarbe.</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs"><figure><img class="px" src="${cur('globe')}" width="72" height="72" alt=""><figcaption>globe</figcaption></figure><figure><img class="px" src="${cur('crate')}" width="72" height="72" alt=""><figcaption>crate</figcaption></figure></div></div><div class="cards">${cards.map(([l, d, g, k], j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${art(g, k)}</span><b>${esc(l)}</b><small>${esc(d)}</small></button>`).join('')}</div></div></section>`;
html = html.replace('<title>Icons Ära 1</title>', '<title>Globus und Kiste</title>').replace('<h1>Icons Ära 1</h1>', '<h1>Globus und Kiste</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Fünf Vorschläge. Anwählen und kopieren wie bisher.</p>').replace(/<div class="stats">[\s\S]*?<\/div>/, '<div class="stats"><span><b>5</b> Varianten</span></div>')
  .replace('{{BODY}}', sec).replace(/<footer>[\s\S]*?<\/footer>/, '').replace('</style>', '.want{margin:.5rem 0 0;max-width:62ch}\n</style>');
fs.writeFileSync(process.argv[2], html);
if (process.argv[3]) {
  const { createCanvas, loadImage } = require('@napi-rs/canvas');
  (async () => {
    const S = 4, cell = 24 * S, W = 5 * (4 * cell + 60) + 20, cvs = createCanvas(W, cell + 20), g = cvs.getContext('2d');
    g.fillStyle = '#e8dcc0'; g.fillRect(0, 0, W, cell + 20); g.imageSmoothingEnabled = false;
    let x = 10;
    for (const [, , gg, k] of cards) for (const [f, mm] of [[gg, 'gold'], [gg, 'nat'], [k, 'gold'], [k, 'nat']]) { const c = cv(); f(mm)(c); g.drawImage(await loadImage(c.render()), x, 10, cell, cell); x += cell + (mm === 'nat' ? 30 : 0); }
    fs.writeFileSync(process.argv[3], cvs.toBuffer('image/png'));
  })();
}
