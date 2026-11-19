// node build_round6.js <out.html> — the person icon with jagged "wave" lines left and right (5 ideas).
const fs = require('fs'), path = require('path');
const { cv, uri, cur, esc, bust, tint, LIGHT1 } = require('./build_round3.js');

function zig(c, cx, y0, y1, amp, step, ramp, tone = 4) {
  let px = null;
  for (let y = y0, k = 0; y <= y1; y += step, k++) {
    const x = cx + (k % 2 ? amp : -amp);
    if (px) { c.line(px[0], px[1], x, y, ramp, tone); c.line(px[0] + 1, px[1], x + 1, y, ramp, tone); }
    px = [x, y];
  }
}
const person = (c, shirt) => bust(c, 12, 8.5, 3.2, shirt, 22);
const mk = (zigs) => (m) => (c) => {
  const col = m === 'gold' ? 'blue' : 'ice';
  person(c, m === 'gold' ? 'blue' : 'ice');
  const ramp = m === 'gold' ? 'blue' : 'ice';
  zigs(c, ramp);
  if (m === 'gold') tint(c, 'gold', [0.12, 0.4, 0.75]);
};
const A = mk((c, r) => { for (const cx of [4, 20]) zig(c, cx, 4, 20, 1.3, 2, r); });
const B = mk((c, r) => { for (const [cx, y0, y1, a] of [[5, 7, 15, 1.2], [2, 5, 17, 1.2], [19, 7, 15, 1.2], [22, 5, 17, 1.2]]) zig(c, cx, y0, y1, a, 2, r); });
const C = mk((c, r) => { for (const cx of [3, 21]) zig(c, cx, 2, 22, 1.5, 2, r); });
const D = mk((c, r) => { for (const [cx, dir] of [[5, -1], [19, 1]]) for (const y of [6, 11, 16]) { c.line(cx, y, cx + dir * 3, y + 1.5, r, 4); c.line(cx + dir * 3, y + 1.5, cx + dir * 1, y + 3, r, 4); c.line(cx + dir * 1, y + 3, cx + dir * 4, y + 4.5, r, 4); } });
const Ee = mk((c, r) => { for (const [cx, y0, y1, a] of [[4.5, 5, 19, 1.3], [1.5, 8, 16, 1], [19.5, 5, 19, 1.3], [22.5, 8, 16, 1]]) zig(c, cx, y0, y1, a, 2, r); });
const cards = [['Zwei Zickzack-Linien', 'Je eine lange Linie links und rechts', A], ['Wachsende Wellen', 'Je zwei, innen länger', B], ['Ganze Höhe', 'Eine Linie über die ganze Höhe', C], ['Blitz-Striche', 'Schräg nach aussen', D], ['Doppelt', 'Innen lang, aussen kurz', Ee]];
const art = (f) => ['gold', 'ice'].map((m) => { const c = cv(); f(m)(c); return `<img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="">`; }).join('');
let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
const sec = `<section class="concept" data-name="Person mit Zickzack-Linien" data-keys="person faceFear"><div class="info"><h3>Person mit Zickzack-Linien</h3><p class="want">Das Personen-Icon mit gezackten Strichen links und rechts, wie eine Welle. Jede Karte zeigt es in Gold (als normales Personen-Icon) und in Weiss (zum Beispiel für Angst, weil die Person zittert).</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs"><figure><img class="px" src="${cur('person')}" width="72" height="72" alt=""><figcaption>person</figcaption></figure><figure><img class="px" src="${cur('faceFear')}" width="72" height="72" alt=""><figcaption>faceFear</figcaption></figure></div></div><div class="cards">${cards.map(([l, d, f], j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${art(f)}</span><b>${esc(l)}</b><small>${esc(d)}</small></button>`).join('')}</div></div></section>`;
html = html.replace('<title>Icons Ära 1</title>', '<title>Person mit Zickzack</title>').replace('<h1>Icons Ära 1</h1>', '<h1>Person mit Zickzack-Linien</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Fünf Vorschläge. Anwählen und kopieren wie bisher.</p>').replace(/<div class="stats">[\s\S]*?<\/div>/, '<div class="stats"><span><b>5</b> Varianten</span></div>')
  .replace('{{BODY}}', sec).replace(/<footer>[\s\S]*?<\/footer>/, '').replace('</style>', '.want{margin:.5rem 0 0;max-width:62ch}\n</style>');
fs.writeFileSync(process.argv[2], html);
