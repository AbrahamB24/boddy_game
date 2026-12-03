// Grid search over the proposed dials (3 seeds). node grid.js [style]
const { execFileSync } = require('child_process');
const style = process.argv[2] || 'active';
const rows = [];
const G = JSON.parse(process.argv[3] || '{}');
const keys = Object.keys(G); const combos = keys.reduce((acc, k) => acc.flatMap(o => G[k].map(v => ({ ...o, [k]: v }))), [{}]);
for (const o of combos) {
  const rs = [1, 2, 3].map(seed => JSON.parse(execFileSync('node', [__dirname + '/sim2.js', JSON.stringify(o), style, String(seed), '12'], { encoding: 'utf8' })));
  const avg = (f) => +(rs.reduce((a, r) => a + (f(r) ?? 13), 0) / rs.length).toFixed(2);
  rows.push({ ...o, full: avg(r => r.fullDay), afford: avg(r => r.affordDay), passive: avg(r => r.passiveShareAll), pT: avg(r => r.passiveShareTrips), fullH: avg(r => r.fullHperDay), lost: avg(r => r.lostPerDay), trips: avg(r => r.tripsPerDay), pas: avg(r => r.passivePerDay) });
}
rows.sort((a, b) => a.full - b.full);
console.table(rows);
