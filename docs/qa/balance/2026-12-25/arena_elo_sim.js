// Arena season sim (balance-systems 2026-12-25): Elo walk against wanderers
// with the win tables from arena_before.txt / arena_nvn.txt (engine probe).
// usage: node arena_elo_sim.js
const fs = require('fs');
const dir = __dirname;
const tab = {}; // key "lv|AxB" -> [[off, p]]
for (const f of ['arena_before.txt', 'arena_nvn.txt', 'arena2_after.txt']) {
  for (const l of fs.readFileSync(`${dir}/${f}`, 'utf8').split('\n')) {
    let m = l.match(/^Lv\s*(\d+) (\d+v\d+) off\s+(-?\d+) \|\s+(\d+)%/);
    let k;
    if (m) k = `${m[1]}|${m[2]}`;
    else { const n = l.match(/^Lv\s*(\d+) (era1|any)\s+(\d+v\d+) off\s+(-?\d+) \|\s+(\d+)%/); if (!n) continue; m = [0, n[1], n[3], n[4], n[5]]; k = `${n[1]}|${n[2]}|${n[3]}`; }
    (tab[k] = tab[k] || []).push([+m[3], +m[4] / 100]);
  }
}
function p(k, off) {
  const t = tab[k].slice().sort((a, b) => a[0] - b[0]);
  if (off <= t[0][0]) return t[0][1];
  if (off >= t[t.length - 1][0]) return t[t.length - 1][1];
  for (let i = 1; i < t.length; i++) if (off <= t[i][0]) {
    const [x0, y0] = t[i - 1], [x1, y1] = t[i];
    return y0 + (y1 - y0) * (off - x0) / (x1 - x0);
  }
}
let seed = 1; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const leagues = [0, 1000, 1100, 1200, 1300], names = ['Bronze', 'Silver', 'Jade', 'Sapphire', 'Diamond'];
const gold = [100, 200, 350, 500, 800];
function season(k, step, perDay = 8, days = 28, runs = 2000) {
  const ends = [], dDia = [];
  for (let r = 0; r < runs; r++) {
    let R = 1000, dia = null;
    for (let d = 0; d < days; d++) {
      for (let i = 0; i < perDay; i++) {
        const off = step ? Math.max(-4, Math.min(12, Math.round((R - 1000) / step))) : 0;
        R = Math.max(0, R + (rnd() < p(k, off) ? 12 : -12));
      }
      if (dia === null && R >= 1300) dia = d + 1;
    }
    ends.push(R); dDia.push(dia);
  }
  ends.sort((a, b) => a - b);
  const lg = R => leagues.filter(x => R >= x).length - 1;
  const dist = [0, 0, 0, 0, 0]; for (const R of ends) dist[lg(R)]++;
  const g = ends.reduce((s, R) => s + gold[lg(R)], 0) / runs;
  const dd = dDia.filter(x => x !== null).sort((a, b) => a - b);
  return { med: ends[runs >> 1], p10: ends[runs / 10 | 0], p90: ends[runs * 9 / 10 | 0],
    dist: dist.map((n, i) => `${names[i]} ${Math.round(n / runs * 100)}%`).join(' '),
    gold: Math.round(g), diaDay: dd.length ? dd[dd.length >> 1] : '-', diaShare: Math.round(dd.length / runs * 100) };
}
const out = [];
out.push('VORHER (Wanderer 4 Monster, Level = eigenes, unabhaengig von der Wertung)');
for (const k of ['5|6v4', '10|6v4', '20|6v4', '5|3v4', '10|3v4', '20|3v4']) {
  const s = season(k, 0); out.push(`${k.padEnd(7)} Ende Median ${s.med} (p10 ${s.p10}, p90 ${s.p90}) | ${s.dist} | Gold/Saison ${s.gold} | Diamant ${s.diaShare}% ab Tag ${s.diaDay}`);
}
for (const step of [25, 40, 60]) {
  out.push(`NACHHER (Wanderer = generierte Verteidigung, eigene Teamgroesse, +1 Level je ${step} Wertung ueber 1000)`);
  for (const lv of [5, 10, 20]) for (const who of ['era1', 'any']) for (const n of ['2v2', '3v3', '6v6']) {
    const k = `${lv}|${who}|${n}`;
    const s = season(k, step); out.push(`${k.padEnd(12)} Ende Median ${s.med} (p10 ${s.p10}, p90 ${s.p90}) | ${s.dist} | Gold/Saison ${s.gold} | Diamant ${s.diaShare}%`);
  }
}
fs.writeFileSync(`${dir}/arena_elo_sim.txt`, out.join('\n') + '\n');
console.log(out.join('\n'));
