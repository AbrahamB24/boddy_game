// Fortschrittskurve: Pfad-Knoten über Sim-Tage je Spielweise, alter vs. neuer Stand.
// node chart_fortschritt.js  -> fortschritt_knoten_tage.svg (Daten: laeufe_alt.json, laeufe_neu.json; SIMULIERT)
const fs = require('fs');
const path = require('path');
const alt = require('./laeufe_alt.json');
const neu = require('./laeufe_neu.json');
const COLORS = ['#2a6fdb', '#d9822b', '#2e9e5b', '#a63fb3', '#7a7a7a', '#c23b3b'];
const W = 460, H = 300, M = { l: 44, r: 12, t: 34, b: 40 };
const DMAX = 14;
function panel(data, title, ox) {
  const x = (d) => ox + M.l + (d / DMAX) * (W - M.l - M.r);
  const y = (n) => M.t + (1 - n / 20) * (H - M.t - M.b);
  let s = `<text x="${ox + M.l}" y="20" font-size="14" font-weight="600" fill="#222">${title}</text>`;
  for (let n = 0; n <= 20; n += 5) s += `<line x1="${x(0)}" x2="${x(DMAX)}" y1="${y(n)}" y2="${y(n)}" stroke="#e4e4e4"/><text x="${x(0) - 6}" y="${y(n) + 4}" font-size="11" text-anchor="end" fill="#666">${n}</text>`;
  for (let d = 0; d <= DMAX; d += 2) s += `<text x="${x(d)}" y="${H - M.b + 16}" font-size="11" text-anchor="middle" fill="#666">${d}</text>`;
  // Zielband Ära I 5-7 Tage
  s += `<rect x="${x(5)}" y="${M.t}" width="${x(7) - x(5)}" height="${H - M.t - M.b}" fill="#2e9e5b" opacity="0.08"/>`;
  s += `<text x="${(x(5) + x(7)) / 2}" y="${M.t + 12}" font-size="10" text-anchor="middle" fill="#2e7a4b">Ziel 5–7 T.</text>`;
  Object.entries(data).forEach(([k, v], i) => {
    const pts = [[0, 1]];
    let last = 1;
    for (const [d, n] of Object.entries(v.verlauf).map(([d, n]) => [+d, n]).sort((a, b) => a[0] - b[0])) {
      pts.push([d + 1, last]); pts.push([d + 1, n]); last = n; // Stand am Tagesende
    }
    const end = Math.min(DMAX, v.tagBossMedian);
    pts.push([end, last]);
    s += `<polyline fill="none" stroke="${COLORS[i]}" stroke-width="2" points="${pts.map(([d, n]) => `${x(Math.min(d, DMAX)).toFixed(1)},${y(n).toFixed(1)}`).join(' ')}"/>`;
    if (v.tagBossMedian <= DMAX) s += `<circle cx="${x(v.tagBossMedian)}" cy="${y(20)}" r="3.5" fill="${COLORS[i]}"/>`;
  });
  s += `<text x="${ox + W / 2}" y="${H - 6}" font-size="11" text-anchor="middle" fill="#444">Sim-Tag</text>`;
  return s;
}
let legend = '';
Object.keys(neu).forEach((k, i) => {
  legend += `<rect x="${20 + (i % 3) * 305}" y="${H + 6 + Math.floor(i / 3) * 16}" width="12" height="3" fill="${COLORS[i]}"/><text x="${36 + (i % 3) * 305}" y="${H + 11 + Math.floor(i / 3) * 16}" font-size="11" fill="#333">${k} (${alt[k].tagBossMedian}→${neu[k].tagBossMedian} T.)</text>`;
});
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${2 * W}" height="${H + 44}" font-family="Segoe UI, sans-serif"><rect width="100%" height="100%" fill="#fff"/>
${panel(alt, 'Alter Stand (live): Pfad-Knoten über Tage', 0)}
${panel(neu, 'Neuer Stand (Gesamt-SQL, simuliert)', W)}
<text x="4" y="${M.t - 6}" font-size="10" fill="#666">Knoten</text>
${legend}</svg>`;
fs.writeFileSync(path.join(__dirname, 'fortschritt_knoten_tage.svg'), svg);
console.log('ok');
