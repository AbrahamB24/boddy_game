// Per-level ladder of the Small Wood Camp (live L1 120 wood / 80 stone, 6 min),
// before vs after. Output = with ONE average worker (production 20) at 82 % energy.
const P = 20, E = 0.82;
const rows = [];
for (let L = 1; L <= 10; L++) {
  const b = { cost: 200 * Math.pow(1.3, L - 1), min: 6 * Math.pow(1.55, L - 1), out: L * P * 0.5 * Math.pow(1.05, L - 1) * E, outEmpty: 0 };
  const a = { cost: 200 * Math.pow(1.5, L - 1), min: 6 * Math.pow(2.0, L - 1), base: 20 * 0.2 * Math.pow(1.3, L - 1) };
  a.out = a.base + L * P * 0.2 * Math.pow(1.05, L - 1) * E; a.outEmpty = a.base; a.out1 = a.base + P * 0.2 * Math.pow(1.05, L - 1) * E;
  rows.push({ L, b, a });
}
const fmtT = (m) => m < 60 ? `${m.toFixed(0)} min` : m < 1440 ? `${(m / 60).toFixed(1)} h` : `${(m / 1440).toFixed(1)} d`;
console.log('| Lv | Kosten vorher (H+S) | Kosten nachher | Bauzeit vorher | Bauzeit nachher | Output vorher (voll besetzt) | Output nachher leer / 1 Arbeiter / voll | Amortisation Upgrade vorher | nachher (voll) |');
console.log('|---|---|---|---|---|---|---|---|---|');
for (let i = 0; i < rows.length; i++) { const { L, b, a } = rows[i]; const pb = rows[i - 1];
  const amB = i ? b.cost / (b.out - pb.b.out) : b.cost / b.out; const amA = i ? a.cost / (a.out - pb.a.out) : a.cost / a.out;
  console.log(`| ${L} | ${b.cost.toFixed(0)} | ${a.cost.toFixed(0)} | ${fmtT(b.min)} | ${fmtT(a.min)} | ${b.out.toFixed(1)}/h | ${a.outEmpty.toFixed(1)} / ${a.out1.toFixed(1)} / ${a.out.toFixed(1)}/h | ${amB.toFixed(0)} h | ${amA.toFixed(0)} h |`); }
