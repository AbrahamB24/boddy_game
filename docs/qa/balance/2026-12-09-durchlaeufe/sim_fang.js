// Fang-Minispiel (Balkenjagd) nachgebaut 1:1 nach capture_bar_screen.dart /
// capture_math.dart, gespielt von einem Modell-Spieler mit Reaktionszeit.
// Ergebnis: Wurfquote je Spielertyp, Seltenheit, Catch-Wert und Köder.
// node sim_fang.js
const SPEED = { common: 0.24, uncommon: 0.29, rare: 0.34, epic: 0.40 };
const TURN = { common: 0.0035, uncommon: 0.0048, rare: 0.0065, epic: 0.0085 };
const DUR = { common: 9000, uncommon: 10400, rare: 12000, epic: 13600 };
const THR = { common: 0.70, uncommon: 0.55, rare: 0.40, epic: 0.25 };
const width = (c) => 0.16 + 0.22 * (c / (c + 18));
let seed = 7;
const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);

// Spieler: sieht die Lage mit [react] s Verzögerung, hält in Richtung des
// Wildes, wenn es ausserhalb [dead] × Halbbreite der Balkenmitte liegt.
function round(rar, hpFrac, catchRate, react, dead) {
  const depth = Math.max(0, Math.min(1, (THR[rar] - hpFrac) / THR[rar]));
  const speed = SPEED[rar] * (1 - depth * 0.45);
  const half = width(catchRate) / 2;
  let t = 0.3 + rnd() * 0.4, dir = rnd() < 0.5 ? 1 : -1;
  let bar = 0.5, vel = 0, skill = 0, el = 0, hold = 0, holdT = 0;
  const dt = 1 / 60;
  const hist = [];
  while (el < DUR[rar] / 1000) {
    t += dir * speed * dt;
    if (t < 0.08) { t = 0.08; dir = 1; }
    if (t > 0.92) { t = 0.92; dir = -1; }
    if (rnd() < TURN[rar]) dir = -dir;
    hist.push([t, bar]);
    const lag = Math.round(react / dt);
    const seen = hist[Math.max(0, hist.length - 1 - lag)];
    const want = seen[0] < seen[1] - half * dead ? -1 : seen[0] > seen[1] + half * dead ? 1 : 0;
    if (want !== hold) { hold = want; holdT = 0; if (hold) vel = Math.max(-1.55, Math.min(1.55, vel + hold * 0.85)); }
    else if (hold) { holdT += dt; if (holdT >= 0.115) { holdT -= 0.115; vel = Math.max(-1.55, Math.min(1.55, vel + hold * 0.85)); } }
    vel *= 0.86;
    bar += vel * dt;
    if (bar < half) { bar = half; vel = Math.max(0, vel); }
    if (bar > 1 - half) { bar = 1 - half; vel = Math.min(0, vel); }
    if (Math.abs(t - bar) <= half) skill = Math.min(60, skill + (60 / (DUR[rar] / 1000)) * dt);
    el += dt;
  }
  return skill;
}
const players = { 'geübt (0,20 s)': [0.20, 0.3], 'normal (0,30 s)': [0.30, 0.4], 'gelegentlich (0,45 s)': [0.45, 0.5] };
const out = ['Fang-Minispiel, Modell-Spieler, 2000 Würfe je Zelle. Werte = mittlere Fangchance je Wurf (Fischköder Start 5 %)', ''];
for (const [pn, [react, dead]] of Object.entries(players)) {
  for (const cr of [10, 17, 30]) {
    const row = [];
    for (const rar of ['common', 'uncommon', 'rare', 'epic']) {
      let p = 0, sk = 0;
      for (let i = 0; i < 2000; i++) { const s = round(rar, THR[rar] * (0.55 + rnd() * 0.4), cr, react, dead); sk += s; p += Math.min(100, 5 + s) / 100; }
      row.push(`${rar} ${(100 * p / 2000).toFixed(0)} %`);
    }
    out.push(`${pn.padEnd(22)} Catch ${String(cr).padStart(2)} (Balken ${(100 * width(cr)).toFixed(0)} %): ${row.join(' · ')}`);
  }
}
const txt = out.join('\n');
console.log(txt);
require('fs').writeFileSync(require('path').join(__dirname, 'fang_wurfquote_sim.txt'), txt + '\n');
