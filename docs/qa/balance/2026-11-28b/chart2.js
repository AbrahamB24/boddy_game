// Renders fortschrittskurve.svg/.html from the seed-1 day logs (node chart2.js)
const fs = require('fs');
const S = [['before', 'active', 'Vorher · aktiv', '#257de0'], ['after', 'active', 'Nachher · aktiv', '#f47230'],
  ['before', 'passive', 'Vorher · 2000 Schritte', '#00b894'], ['after', 'passive', 'Nachher · 2000 Schritte', '#f2a600']];
const data = S.map(([m, s, l, c]) => ({ l, c, d: JSON.parse(fs.readFileSync(`days_${m}_${s}_1.json`)).days }));
const W = 900, H = 330, pad = { l: 56, r: 180, t: 40, b: 46 }, days = 12;
function panel(title, key, yMax, yRef, ox) {
  const w = (W - pad.r) / 2 - 30, x = (d) => ox + pad.l + (d) / days * (w - pad.l), y = (v) => pad.t + (1 - v / yMax) * (H - pad.t - pad.b);
  let g = `<text x="${ox + pad.l}" y="22" class="t">${title}</text>`;
  for (let v = 0; v <= yMax; v += yMax / 4) g += `<line x1="${x(0)}" x2="${x(days)}" y1="${y(v)}" y2="${y(v)}" class="grid"/><text x="${x(0) - 8}" y="${y(v) + 4}" class="ax" text-anchor="end">${Math.round(v)}</text>`;
  for (let d = 0; d <= days; d += 2) g += `<text x="${x(d)}" y="${H - pad.b + 18}" class="ax" text-anchor="middle">${d}</text>`;
  g += `<text x="${ox + pad.l + (w - pad.l) / 2}" y="${H - 8}" class="ax" text-anchor="middle">Sim-Tag</text>`;
  if (yRef) g += `<line x1="${x(0)}" x2="${x(days)}" y1="${y(yRef[0])}" y2="${y(yRef[0])}" class="ref"/><text x="${x(days)}" y="${y(yRef[0]) - 6}" class="ax" text-anchor="end">${yRef[1]}</text>`;
  for (const s of data) { const pts = [[0, key === 'lv' ? 1 : 20], ...s.d.map(r => [r.day, r[key]])];
    g += `<polyline fill="none" stroke="${s.c}" stroke-width="2" stroke-linejoin="round" points="${pts.map(([d, v]) => x(d).toFixed(1) + ',' + y(Math.min(v, yMax)).toFixed(1)).join(' ')}"/>`;
    for (const [d, v] of pts.slice(1)) g += `<circle cx="${x(d)}" cy="${y(Math.min(v, yMax))}" r="3" fill="${s.c}" stroke="#fff" stroke-width="1.5"><title>${s.l} · Tag ${d}: ${Math.round(v)}</title></circle>`; }
  return g;
}
let legend = data.map((s, i) => `<line x1="${W - pad.r + 20}" x2="${W - pad.r + 40}" y1="${60 + i * 24}" y2="${60 + i * 24}" stroke="${s.c}" stroke-width="3"/><text x="${W - pad.r + 46}" y="${64 + i * 24}" class="lg">${s.l}</text>`).join('');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><style>.t{font:600 14px system-ui;fill:#191919}.ax{font:11px system-ui;fill:#666}.lg{font:12px system-ui;fill:#191919}.grid{stroke:#e6e6e6}.ref{stroke:#999;stroke-dasharray:4 4}</style><rect width="100%" height="100%" fill="#fff"/>
${panel('Summe Gebäudelevel (Ziel: volle Ära-I-Siedlung)', 'lv', 70, [62, 'volle Siedlung = 62'], 0)}
${panel('Holz pro Stunde (Gebäude + Arbeiter × Energie)', 'rateW', 120, null, (W - pad.r) / 2 + 10)}
${legend}</svg>`;
fs.writeFileSync('fortschrittskurve.svg', svg);
fs.writeFileSync('fortschrittskurve.html', `<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff">${svg}</body>`);
