// node build_round5.js <out.html>  — new ideas for the fear (Angst) status icon.
const fs = require('fs'), path = require('path');
const E = require('./engine.js');
const { cv, ell, rect, poly, thick, minus, ring } = E;
const { uri, cur, esc } = require('./build_round3.js');

const spider = (c) => {
  for (const [x1, y1, x2, y2] of [[10, 11, 3, 6], [10, 13, 2, 12], [10, 15, 3, 19], [11, 17, 6, 22]]) { c.line(x1, y1, x2, y2, 'black2', 3); c.line(24 - x1, y1, 24 - x2, y2, 'black2', 3); }
  c.shape(ell(12, 14, 3.8, 4.4), 'black', 'orb'); c.shape(ell(12, 8.8, 2.6, 2.4), 'black', 'orb'); c.px(10.5, 8.5, 'red', 2); c.px(13.5, 8.5, 'red', 2); c.px(11, 13, 'purple', 3);
};
const web = (c) => {
  const rays = [[21, 3], [21, 9], [21, 15], [21, 21], [15, 21], [9, 21], [3, 21]];
  for (const [x, y] of rays) c.line(3, 3, x, y, 'ice', 4);
  for (const t of [0.35, 0.6, 0.85]) for (let i = 0; i < rays.length - 1; i++) c.line(3 + (rays[i][0] - 3) * t, 3 + (rays[i][1] - 3) * t, 3 + (rays[i + 1][0] - 3) * t, 3 + (rays[i + 1][1] - 3) * t, 'ice', 3);
  c.shape(ell(16, 14, 1.6, 1.6), 'black', 'orb');
};
const claw = (c) => {
  c.shape(poly([[7, 13], [18, 13], [18, 19], [14, 22], [9, 22], [7, 18]]), 'purple', 'diag');
  for (const [x, y0, y1, xe] of [[8.5, 13, 5, 7], [11.5, 13, 2.5, 11], [14.5, 13, 3, 15.5], [17.5, 14, 7, 20]]) { c.shape(thick(x, y0, xe, y1, 2), 'purple', 'diag'); c.px(xe, y1 - 0.5, 'face', 4); }
};
const hooded = (c) => {
  c.shape(minus(ell(12, 14, 9, 10), rect(0, 22, 24, 24)), 'black', 'orb'); c.shape(ell(12, 11, 5, 5.6), 'black2', 'flat');
  c.shape(ell(9.7, 11, 1.1, 1.5), 'red', 'flat'); c.shape(ell(14.3, 11, 1.1, 1.5), 'red', 'flat'); c.line(6, 20, 8, 23, 'black', 1); c.line(16, 20, 18, 23, 'black', 1);
};
const teeth = (c) => {
  c.shape(minus(ell(12, 12, 10, 6), rect(0, 0, 0, 0)), 'red', 'vert'); c.shape(rect(4, 8.5, 20, 15.5), 'face', 'vert');
  for (let x = 5; x <= 19; x += 2) c.line(x, 8.5, x, 15.5, 'iron', 2); c.line(4, 12, 20, 12, 'iron', 2);
  for (const x of [1, 23]) c.line(x, 8, x, 16, 'ice', 3);
};

const cards = [
  ['Spinne', 'Schwarz, rote Augen', spider], ['Spinnennetz', 'Weiss, mit Spinne', web], ['Schatten-Klaue', 'Violette Hand mit Krallen', claw], ['Dunkle Gestalt', 'Kapuze, rote Augen', hooded], ['Zähneklappern', 'Zittern, Zähne', teeth],
];
const art = (fn) => { const c = cv(); fn(c); return `<img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="">`; };
const html0 = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
const sec = `<section class="concept" data-name="Angst (neue Vorschläge)" data-keys="faceFear"><div class="info"><h3>Angst (neue Vorschläge)</h3><p class="want">Nichts aus der letzten Runde hat gepasst. Neue Symbole ohne Gesicht. Das heutige Icon bleibt, bis du wählst.</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs"><figure><img class="px" src="${cur('faceFear')}" width="72" height="72" alt=""><figcaption>faceFear</figcaption></figure></div></div><div class="cards">${cards.map(([l, d, f], j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${art(f)}</span><b>${esc(l)}</b><small>${esc(d)}</small></button>`).join('')}</div></div></section>`;
const html = html0.replace('<title>Icons Ära 1</title>', '<title>Icons Ära 1, Angst</title>').replace('<h1>Icons Ära 1</h1>', '<h1>Angst, neue Vorschläge</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Alle anderen Icons sind im Spiel übernommen. Offen ist nur noch das Symbol für Angst.</p>')
  .replace(/<div class="stats">[\s\S]*?<\/div>/, '<div class="stats"><span><b>1</b> Zeile zur Auswahl</span></div>').replace('{{BODY}}', sec)
  .replace(/<footer>[\s\S]*?<\/footer>/, '').replace('</style>', '.want{margin:.5rem 0 0;max-width:62ch}\n</style>');
fs.writeFileSync(process.argv[2], html);
