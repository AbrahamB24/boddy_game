// One dial per step, cumulative from the code state "before" (node ablation.js)
const { execFileSync } = require('child_process');
const steps = [
  ['before (Code-Stand nach Lauf 1)', {}],
  ['+ Grundrate 20 P, +30 %/Lv, energiefrei', { idlePts: 20, idleGrowth: 1.3, baseGated: false }],
  ['+ Posten-mult 0.5 → 0.2', { mult: 0.2 }],
  ['+ Kurven Kosten ×1.5 / Zeit ×2.0', { cf: 1.5, tf: 2.0 }],
  ['+ Builder Camp 2. Slot ab L1', { builderSlotLv: 1 }],
  ['+ Bau-Warteschlange 1', { queue: 1 }],
  ['+ Scout Post 2 Slots auf L1', { scoutL1: 2 }],
];
let o = { mult: 0.5, idlePts: 0, idleGrowth: 1, baseGated: true, cf: null, tf: null, builderSlotLv: 3, skipPerHour: 600, skipExp: 1, expSlotsBase: 1, scoutSlotLv: 3, queue: 0, scoutL1: 1, castle: 20 };
const rows = [];
for (const [name, d] of steps) { o = { ...o, ...d };
  const rs = [1, 2, 3, 4, 5].map(seed => JSON.parse(execFileSync('node', [__dirname + '/sim2.js', JSON.stringify(o), 'active', String(seed), '14'], { encoding: 'utf8' })));
  const a = (k) => +(rs.reduce((x, r) => x + (r[k] ?? 15), 0) / rs.length).toFixed(2);
  const p = JSON.parse(execFileSync('node', [__dirname + '/sim2.js', JSON.stringify(o), 'passive', '1', '14'], { encoding: 'utf8' }));
  rows.push({ step: name, fullDay: a('fullDay'), passiveShare: a('passiveShareAll'), lostPerDay: a('lostPerDay'), fullH: a('fullHperDay'), passiveStyleFullDay: p.fullDay ?? '>14' });
}
console.table(rows);
