// Fortschrittskurve Aktiv-Spieler (Median), vorher (live) vs nachher — SVG/HTML
const fs = require('fs');
function parse(f) {
  const out = {}; let cur;
  for (const l of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
    if (l.startsWith('{')) out[cur].push(JSON.parse(l));
    else if (/Aktiv/.test(l)) { cur = l.split(' ')[0]; out[cur] = []; }
  }
  return out;
}
const A = parse('daylog_live.txt'), B = parse('daylog_v2a.txt');
const ST = [['infernoclaw', 'Feuer'], ['tidelord', 'Wasser'], ['vineguard', 'Pflanze']];
const W = 300, H = 190, m = { l: 38, r: 12, t: 28, b: 30 };
const C1 = '#257de0', C2 = '#f47230';
function panel(x0, y0, title, key, ymax, yt, band) {
  const sx = (d) => x0 + m.l + (d / 12) * (W - m.l - m.r), sy = (v) => y0 + H - m.b - (v / ymax) * (H - m.t - m.b);
  let s = `<text x="${x0 + m.l}" y="${y0 + 16}" class="t">${title}</text>`;
  if (band) s += `<rect x="${sx(5)}" y="${sy(ymax)}" width="${sx(7) - sx(5)}" height="${sy(0) - sy(ymax)}" fill="#e9e9e9"/><text x="${sx(6)}" y="${sy(0) - 6}" class="s" text-anchor="middle">Ziel 5–7</text>`;
  for (const v of yt) s += `<line x1="${sx(0)}" x2="${sx(12)}" y1="${sy(v)}" y2="${sy(v)}" stroke="#ddd"/><text x="${sx(0) - 5}" y="${sy(v) + 4}" class="s" text-anchor="end">${v}</text>`;
  for (let d = 0; d <= 12; d += 2) s += `<text x="${sx(d)}" y="${y0 + H - 12}" class="s" text-anchor="middle">${d}</text>`;
  return { s, sx, sy };
}
function line(p, rows, key, col, f = (v) => v) {
  const pts = [[0, key === 'node' ? 3 : 0], ...rows.map((r) => [r.day, f(Math.min(r[key], key === 'node' ? 21 : 99))])];
  return `<polyline fill="none" stroke="${col}" stroke-width="2" points="${pts.map(([d, v]) => `${p.sx(d)},${p.sy(v)}`).join(' ')}"/>` +
    pts.map(([d, v]) => `<circle cx="${p.sx(d)}" cy="${p.sy(v)}" r="3" fill="${col}" stroke="#fff" stroke-width="1.5"/>`).join('');
}
let body = '';
ST.forEach(([id, name], i) => {
  const x0 = i * W;
  let p = panel(x0, 0, `${name}: Pfad-Knoten (21 = Boss besiegt)`, 'node', 21, [5, 10, 15, 20], true);
  body += p.s + line(p, A[id], 'node', C2) + line(p, B[id], 'node', C1);
  p = panel(x0, H, `${name}: Gebäude auf Stufe ≥ 5`, 'l5', 19, [5, 10, 15], false);
  body += p.s + line(p, A[id], 'l5', C2) + line(p, B[id], 'l5', C1);
});
const html = `<!DOCTYPE html><html><body style="margin:0;background:#fff;font-family:Segoe UI,Arial">
<svg width="${3 * W}" height="${2 * H + 40}" xmlns="http://www.w3.org/2000/svg">
<style>.t{font-size:12px;font-weight:600;fill:#191919}.s{font-size:10px;fill:#666}</style>
${body}
<g transform="translate(40,${2 * H + 18})"><circle cx="0" cy="0" r="4" fill="${C2}"/><text x="8" y="4" class="s">Vorher (live: ×1,5/×2,0, 1 Bauslot, alter Pfad)</text>
<circle cx="300" cy="0" r="4" fill="${C1}"/><text x="308" y="4" class="s">Nachher (×1,35/×1,8, 2 Bauslots, Ziel-Leiter, neuer Pfad)</text>
<text x="640" y="4" class="s">x = Sim-Tag · Aktiv, Median 100 Läufe</text></g>
</svg></body></html>`;
fs.writeFileSync('chart_fortschritt.html', html);
