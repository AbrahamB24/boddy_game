// Vorher/nachher: Rundlauf innerhalb der Seltenheit (rar_fit1 iter 0 vs rar_after1)
// und Starter pro Pfad-Knoten 1–6 (path_kit_before vs path_pathovr_C/after1).
const fs = require('fs');
const parse = (f, marker) => {
  const t = fs.readFileSync(f, 'utf8');
  const blk = t.split('-- iter ')[marker === undefined ? 1 : marker];
  return blk.split('\n').filter((l) => l.includes(' avg ')).map((l) => {
    const p = l.trim().split(/\s+/);
    return [p[0], p[1], +l.match(/avg (\d+)%/)[1]];
  });
};
const B = parse('rar_fit1.txt');
const A = Object.fromEntries(parse('rar_after1.txt').map((r) => [r[0], r[2]]));
const W = 1200, H = 430, L = 50, T = 50, PW = 1130, PH = 280;
const y = (v) => T + PH - (v / 100) * PH;
let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>`;
s += `<text x="${L}" y="26" font-size="15" font-weight="bold">Rundlauf innerhalb der Seltenheit (1v1, Start-Fähigkeiten, Lv 5/10/20 gemittelt): vorher (grau) / nachher mit Art-Faktor (blau)</text>`;
s += `<rect x="${L}" y="${y(60)}" width="${PW}" height="${y(40) - y(60)}" fill="#2a9d8f" opacity="0.12"/>`;
for (const v of [0, 25, 50, 75, 100]) s += `<line x1="${L}" x2="${L + PW}" y1="${y(v)}" y2="${y(v)}" stroke="#e4e4e4"/><text x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${v}%</text>`;
const gw = PW / B.length, bw = 15;
B.forEach((b, i) => {
  const x0 = L + i * gw + gw / 2 - bw;
  const a = A[b[0]];
  s += `<rect x="${x0}" y="${y(b[2])}" width="${bw - 1}" height="${PH - (y(b[2]) - T)}" fill="#bbb"/>`;
  s += `<rect x="${x0 + bw}" y="${y(a)}" width="${bw - 1}" height="${PH - (y(a) - T)}" fill="#2266aa"/>`;
  s += `<text x="${x0 + bw}" y="${y(Math.max(b[2], a)) - 4}" text-anchor="middle" font-size="9">${b[2]}→${a}</text>`;
  s += `<text transform="translate(${L + i * gw + gw / 2 + 3},${T + PH + 8}) rotate(60)" font-size="10">${b[0]} (${b[1][0].toUpperCase()})</text>`;
});
s += `<text x="${L}" y="${H - 10}">Grünes Band = Ziel 40–60 %. C/U/R/E = Seltenheit. Nightblade auf Faktor 1,10 gedeckelt (Budget-Toleranz).</text>`;
s += '</svg>';
fs.writeFileSync('arten_rundlauf_vorher_nachher.svg', s);
fs.writeFileSync('arten_rundlauf.html', `<html><body style="margin:0">${s}</body></html>`);
console.log('ok', B.length);
