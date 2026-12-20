// Kumuliertes Gold über Sim-Tage (goldsim2_out.json, SIMULIERT), vorher/nachher.
// node chart_gold.js -> gold_kumuliert.svg
const fs = require('fs');
const S = require('./goldsim2_out.json');
const W = 720, H = 400, M = { l: 64, r: 170, t: 52, b: 48 }, DMAX = 7, YMAX = 9000;
const x = (d) => M.l + (d / DMAX) * (W - M.l - M.r);
const y = (v) => M.t + (1 - v / YMAX) * (H - M.t - M.b);
let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="Segoe UI, Arial, sans-serif"><rect width="${W}" height="${H}" fill="#ffffff"/>`;
s += `<text x="${M.l}" y="22" font-size="15" font-weight="600" fill="#191919">Gold verdient, kumuliert über Ära I (simuliert, aktiver Spieler)</text>`;
s += `<text x="${M.l}" y="40" font-size="11" fill="#666666">gestrichelt = vorher, durchgezogen = nachher · Band = Ziel 200–250 🪙/Tag</text>`;
for (let v = 0; v <= YMAX; v += 1500) s += `<line x1="${x(0)}" x2="${x(DMAX)}" y1="${y(v)}" y2="${y(v)}" stroke="#ececec"/><text x="${x(0) - 8}" y="${y(v) + 4}" font-size="11" text-anchor="end" fill="#666666">${v.toLocaleString('de-CH')}</text>`;
for (let d = 0; d <= DMAX; d++) s += `<text x="${x(d)}" y="${H - M.b + 18}" font-size="11" text-anchor="middle" fill="#666666">${d}</text>`;
s += `<text x="${(x(0) + x(DMAX)) / 2}" y="${H - 8}" font-size="11" text-anchor="middle" fill="#666666">Sim-Tag</text>`;
s += `<polygon points="${x(0)},${y(0)} ${x(7)},${y(1750)} ${x(7)},${y(1400)}" fill="#008a17" opacity="0.12"/>`;
const series = [
  ['A aktiv, ohne Gilde — vorher', '#257de0', true, 'ohne Gilde, vorher'],
  ['A aktiv, ohne Gilde — nachher', '#257de0', false, 'ohne Gilde, nachher'],
  ['B aktiv, Solo-Gilde — vorher', '#f47230', true, 'Solo-Gilde, vorher'],
  ['B aktiv, Solo-Gilde — nachher', '#f47230', false, 'Solo-Gilde, nachher'],
];
const ends = [];
for (const [k, c, dash, label] of series) {
  let acc = 0; const pts = [[0, 0], ...S[k].byDay.map((v, i) => [i + 1, (acc += v)])];
  s += `<polyline fill="none" stroke="${c}" stroke-width="2" ${dash ? 'stroke-dasharray="6 4"' : ''} points="${pts.map(([d, v]) => `${x(d)},${y(v)}`).join(' ')}"/>`;
  for (const [d, v] of pts.slice(1)) s += `<circle cx="${x(d)}" cy="${y(v)}" r="4" fill="${c}" stroke="#fff" stroke-width="2"/>`;
  ends.push([y(acc), `${label}: ${acc.toLocaleString('de-CH')}`]);
}
ends.sort((a, b) => a[0] - b[0]);
for (let i = 1; i < ends.length; i++) if (ends[i][0] - ends[i - 1][0] < 16) ends[i][0] = ends[i - 1][0] + 16;
for (const [yy, t] of ends) s += `<text x="${x(DMAX) + 10}" y="${yy + 4}" font-size="11" fill="#191919">${t}</text>`;
s += `</svg>`;
fs.writeFileSync(__dirname + '/gold_kumuliert.svg', s);
