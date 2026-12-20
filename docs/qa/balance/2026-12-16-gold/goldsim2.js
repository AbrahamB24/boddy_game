// Gold-Tagesbilanz Ära I (balance-tester, 2026-12-16) — Nachfolger von
// docs/qa/balance/2026-11-30/goldsim.js. Neu gegenüber 11-30:
//   * echte Gold-Kappe = Burg 2000 (live building_defs), nicht 100/200
//   * Burg produziert 1 🪙/h (×1,5/Level, live)
//   * Starter-Ziele (195 🪙 einmalig), Startgeschenk 20
//   * Survival-Rekorde und Gildenboss aus der ECHTEN Engine
//     (probe_survival.txt, probe_guild_boss.txt — Teamgrösse 6 erlaubt,
//     unabhängig von der Kampagnen-Partygrösse)
//   * Gildenturm 15 🪙 je neuer Etage (wöchentlich)
//   * Boss Knoten 20 zahlt live KEIN Gold (kein pack_gold auf node_20)
// node goldsim2.js            → Tabelle für alle Profile (vorher/nachher)
const DAYS = 7, SEEDS = 20;
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// Team eines aktiven Spielers (Tagesmodell 2026-12-10 „Trainer/Aufbau“:
// Boss-Tag 6,5–7,8; 5–8 Fänge/Tag → 6 Monster ab Tag 3).
const TEAM = [null,
  { n: 2, lv: 5 }, { n: 4, lv: 5 }, { n: 6, lv: 6 }, { n: 6, lv: 7 },
  { n: 6, lv: 8 }, { n: 6, lv: 9 }, { n: 6, lv: 10 }];
const NODES_PER_DAY = [0, 3, 3, 3, 3, 3, 3, 2]; // Knoten 1–20 bis Tag 7

// Engine-Messungen (Median-Etagen Survival, Ø Punkte Gildenboss je Versuch).
const SURV = { 2: { 5: 4, 8: 6, 10: 9 }, 4: { 5: 9, 8: 14, 10: 16 }, 6: { 5: 14, 8: 16, 10: 20 } };
const BOSS_PTS = { 2: { 5: 24.8, 8: 36.9, 10: 55.1 }, 4: { 5: 64.5, 8: 81.6, 10: 94.8 }, 6: { 5: 82.5, 8: 93.5, 10: 99.5 } };
const interp = (tab, n, lv) => {
  const t = tab[n] || tab[n >= 6 ? 6 : n >= 4 ? 4 : 2];
  const ks = [5, 8, 10];
  if (lv <= 5) return t[5];
  if (lv >= 10) return t[10];
  const lo = lv < 8 ? 5 : 8, hi = lv < 8 ? 8 : 10;
  return t[lo] + (t[hi] - t[lo]) * (lv - lo) / (hi - lo);
};
const tri = (n) => n * (n + 1) / 2;
const CHEST = [25, 25, 40, 25, 60, 25, 150];
const TASK_GOLD = 42; // Ø Gold der 3 Aufgaben (probe_E 2026-11-30)
const STARTER_GOALS = [0, 85, 60, 50, 0, 0, 0, 0]; // 195 gesamt, früh einlösbar

function run(seed, m) {
  const r = rng(seed);
  let gold = 0, node = 0, streak = 0, houses = 1, survBest = 0, towerFl = 0, castleL = 1;
  let bossAccrued = 0, towerAccrued = 0;
  const days = [];
  for (let day = 1; day <= DAYS; day++) {
    const src = { aufgaben: 0, truhe: 0, sterne: 0, ziele: 0, burg: 0, haeuser: 0, trip: 0, survival: 0, gildenboss: 0, turm: 0, geschenk: 0 };
    const t = TEAM[day];
    if (day === 1) src.geschenk = 20;
    src.ziele = STARTER_GOALS[day];
    // Aufgaben + Truhe
    let all = true;
    for (let k = 0; k < 3; k++) { if (r() < 0.9) src.aufgaben += TASK_GOLD / 3; else all = false; }
    if (all) { streak++; src.truhe = CHEST[(streak - 1) % 7]; } else streak = 0;
    // Pfad: Erst-Sterne. Härterer Pfad (§4i): erster Sieg 35 % ★★★, 30 % ★★,
    // 35 % ★; fehlende Sterne holt eine Wiederholung später zur Hälfte nach.
    for (let k = 0; k < NODES_PER_DAY[day] && node < 20; k++) {
      node++;
      const u = r();
      const s = u < 0.35 ? 3 : u < 0.65 ? 2 : 1;
      src.sterne += (s >= 2 ? 20 : 0) + (s >= 3 ? 40 : 0);
      if (s < 3 && r() < 0.5) src.sterne += (s < 2 ? 20 : 0) + 40; // späteres Nachholen
      if (node === 3 || node === 9) houses++;
      if (node === 20 && m.bossGold) src.sterne += m.bossGold;
    }
    if (day >= 2 && houses < 6) houses++;
    if (day === 3 || day === 5) castleL++;
    src.burg = 24 * Math.pow(1.5, castleL - 1);
    src.haeuser = houses * 0.25 * 24;
    if (day >= 2) src.trip = 8;
    // Survival: ein Rekordlauf pro Tag mit dem besten Team (Grösse bis 6!)
    if (m.survival) {
      const fl = Math.round(interp(SURV, t.n, t.lv));
      if (fl > survBest) { src.survival = m.survDial * (tri(fl) - tri(survBest)) + survBest; survBest = fl; }
      else src.survival = fl; // Wiederholung: 1 🪙 je Etage
    }
    // Gildenboss: 3 Versuche/Tag, Punkte aus der Engine
    if (m.guild) {
      const pts = 3 * interp(BOSS_PTS, t.n, t.lv);
      bossAccrued += pts;
      if (day === DAYS) {
        // Woche vorbei: Auszahlung
        const counted = m.bossCap ? Math.min(bossAccrued, m.bossCap) : bossAccrued;
        const fell = m.guild === 'voll' ? 1 : (bossAccrued >= 3000 ? 1 : 0);
        src.gildenboss = counted * m.bossPerPoint + fell * m.bossFallen;
      }
    }
    if (m.guild) {
      const newFl = Math.min(14, towerFl + 3);
      towerAccrued += 15 * (newFl - towerFl); towerFl = newFl;
      if (day === DAYS) src.turm = towerAccrued;
    }
    const earned = Object.values(src).reduce((a, b) => a + b, 0);
    days.push({ day, earned, src });
  }
  return days;
}

function avg(m) {
  const acc = Array.from({ length: DAYS }, (_, i) => ({ day: i + 1, earned: 0, src: {} }));
  for (let s = 1; s <= SEEDS; s++) run(s * 977, m).forEach((d, i) => {
    acc[i].earned += d.earned / SEEDS;
    for (const k in d.src) acc[i].src[k] = (acc[i].src[k] || 0) + d.src[k] / SEEDS;
  });
  return acc;
}

const BEFORE = { survival: true, survDial: 15, bossPerPoint: 2, bossFallen: 300, bossCap: 0, bossGold: 0 };
const AFTER = { survival: true, survDial: 3, bossPerPoint: 1, bossFallen: 150, bossCap: 300, bossGold: 50 };
const PROFILES = {
  'A aktiv, ohne Gilde — vorher': { ...BEFORE },
  'A aktiv, ohne Gilde — nachher': { ...AFTER },
  'B aktiv, Solo-Gilde — vorher': { ...BEFORE, guild: 'solo' },
  'B aktiv, Solo-Gilde — nachher': { ...AFTER, guild: 'solo' },
  'C aktiv, volle Gilde (10) — vorher': { ...BEFORE, guild: 'voll', bossCap: 300 /* Balken fällt nach ~300 Punkten je Mitglied */ },
  'C aktiv, volle Gilde (10) — nachher': { ...AFTER, guild: 'voll' },
};
const lines = ['# Gold-Tagesbilanz Ära I (goldsim2.js, ' + SEEDS + ' Seeds, Ziel §9a: ~200–250 🪙/Tag)'];
const summary = {};
for (const [name, m] of Object.entries(PROFILES)) {
  const a = avg(m);
  lines.push('', '## ' + name, 'Tag | verdient | ' + Object.keys(a[0].src).join('/'));
  let E = 0; const tot = {};
  a.forEach((d) => { E += d.earned; for (const k in d.src) tot[k] = (tot[k] || 0) + d.src[k]; lines.push(`${d.day} | ${d.earned.toFixed(0)} | ${Object.values(d.src).map((x) => x.toFixed(0)).join('/')}`); });
  lines.push(`Summe 7 Tage ${E.toFixed(0)} → Ø ${(E / DAYS).toFixed(0)} 🪙/Tag (${((E / DAYS / 225 - 1) * 100).toFixed(0)} % gegen 225)`);
  lines.push('Anteile: ' + Object.entries(tot).filter(([, v]) => v > 0).sort((x, y) => y[1] - x[1]).map(([k, v]) => `${k} ${Math.round(v)}`).join(', '));
  summary[name] = { total: Math.round(E), perDay: Math.round(E / DAYS), byDay: a.map((d) => Math.round(d.earned)), parts: Object.fromEntries(Object.entries(tot).map(([k, v]) => [k, Math.round(v)])) };
}
require('fs').writeFileSync(__dirname + '/goldsim2_out.txt', lines.join('\n'));
require('fs').writeFileSync(__dirname + '/goldsim2_out.json', JSON.stringify(summary, null, 1));
console.log(lines.join('\n'));
