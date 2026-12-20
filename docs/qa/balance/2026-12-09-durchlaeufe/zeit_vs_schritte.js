// Zeit vs. Schritte: wie viele Minuten kann ein Spieler pro Tag sinnvoll aktiv
// spielen, und was begrenzt ihn (Schritte, Timer, Ressourcen)?
// Formeln = Live-Code (capture_math.dart Jagd-Leiter, creditSteps: JEDE laufende
// Jagd bekommt ALLE Schritte; Energie-Pool 5000 = 100 % = 24 h; Heilzeit
// HP × s/HP; Köder 1 Fisch + 450 Werkbank-Punkte).
// Minuten je Aktion = gemessen im Live-Lauf 1 (Playwright, Auto-Kampf ~65 s,
// Jagd-Kampf + Fangwurf ~2–3 min, Bau/Zuweisen ~1 min je Gebäude).
// node zeit_vs_schritte.js [slots]   (slots = Jagd-Slots, Scout Post L1 = 2)
const SLOTS = +(process.argv[2] || 2);
const HUNTS = [[500, 1], [1000, 2], [2000, 3], [5000, 5], [10000, 8]];
const MIN = { fight: 1.5, huntBattlePerFind: 1.1, throw: 0.4, manage: 2, build: 1 };
const P_THROW = 0.45; // Modell „normal" (sim_fang.js), Fischköder
const BAITS_PER_CATCH = 1 / P_THROW;

// Energie (Arbeiter-Bonus): Ø-Pool bei n gleichmässigen Gutschriften.
function energyAvg(steps, checkins) {
  let pool = 50, sum = 0, n = 0;
  for (let day = 0; day < 4; day++) {
    for (let h = 0; h < 24; h += 0.25) {
      const ci = checkins.find((c) => Math.abs(c - h) < 0.01);
      if (ci !== undefined) {
        let s = steps / checkins.length;
        if (pool < 100) { const use = Math.min(s, (100 - pool) * 50); pool += use / 50; s -= use; }
        if (s > 0) pool = Math.min(125, pool + s * 0.005);
      }
      pool = Math.max(0, pool - 100 / 24 * 0.25);
      if (day === 3) { sum += Math.min(pool, 125) / 100; n++; }
    }
  }
  return sum / n;
}

// Beste Jagdlänge für s Schritte bei c Sitzungen: Neustart nur beim Einchecken.
function bestHunts(steps, sessions) {
  let best = null;
  for (const [len, finds] of HUNTS) {
    const perSlot = Math.min(Math.floor(steps / len), sessions);
    const f = perSlot * finds * SLOTS;
    if (!best || f > best.finds) best = { len, perSlot, finds: f };
  }
  return best;
}

const PROFILES = [
  { name: 'Gelegenheit 3×5 min', sessions: 3, minutes: 15, checkins: [8, 13, 20] },
  { name: 'Aktiv 4×7 min', sessions: 4, minutes: 28, checkins: [8, 12.5, 18, 21.5] },
  { name: 'Vielspieler 6×10+ min', sessions: 6, minutes: 60, checkins: [7.5, 10, 12.5, 15, 18, 21.5] },
];
const rows = [];
for (const steps of [3000, 6000, 10000]) {
  for (const p of PROFILES) {
    const e = energyAvg(steps, p.checkins);
    const h = bestHunts(steps, p.sessions);
    // Fänge: Köder je Fang 2,2; Werkbank 1 Slot × 0,75 h je Köder (Crafting 15).
    const baitCap = Math.floor(24 / 0.75);
    const catches = Math.min(h.finds * 0.8, baitCap / BAITS_PER_CATCH); // 20 % sterben beim Anschlagen
    const huntMin = h.perSlot * SLOTS * MIN.manage / 2 + h.finds * MIN.huntBattlePerFind + catches * BAITS_PER_CATCH * MIN.throw;
    // Kämpfe (Pfad/Turm/Wdh.): heilbegrenzt. Sieg kostet ~30 % HP von 2–3 Monstern ≈ 0,6 h Hospital (1 Slot),
    // Niederlage ≈ 4,3 h. Mit 2 Teams im Wechsel + Warteschlange: ~1 Kampf je 0,35 h über 16 Wach-Stunden.
    const fightsHeal = Math.floor(16 / 0.35);
    const fightsMarks = 24; // Gilde: 12 Marken + 1/h (nur Turm)
    const manage = p.sessions * MIN.manage;
    const want = p.minutes;
    // Verteilung der Wunschzeit: erst Verwaltung, dann Jagden (schrittbegrenzt), dann Kämpfe (heilbegrenzt).
    const huntUse = Math.min(huntMin, Math.max(0, want - manage));
    const fightUse = Math.min(fightsHeal * MIN.fight, Math.max(0, want - manage - huntUse));
    const used = manage + huntUse + fightUse;
    const spare = want - used;
    const huntUnplayed = Math.max(0, huntMin - huntUse);
    rows.push({ steps, profil: p.name, energieArbeiter: Math.round(e * 100) + ' %', jagd: `${h.perSlot}× ${h.len} Schritte × ${SLOTS} Slots`, funde: h.finds, faenge: +catches.toFixed(1),
      jagdMinNoetig: Math.round(huntMin), verwaltungMin: manage, kampfMin: Math.round(fightUse), genutzt: Math.round(used), wunsch: want, leerlaufMin: Math.round(Math.max(0, spare)), jagdUngespieltMin: Math.round(huntUnplayed) });
  }
}
const lines = ['Schritte | Profil | Energie (Arbeiter) | Jagd-Plan | Funde | Fänge | Jagd-Min | Verw. | Kampf-Min | genutzt/Wunsch | Leerlauf | Jagd liegt liegen'];
for (const r of rows) lines.push(`${r.steps} | ${r.profil} | ${r.energieArbeiter} | ${r.jagd} | ${r.funde} | ${r.faenge} | ${r.jagdMinNoetig} | ${r.verwaltungMin} | ${r.kampfMin} | ${r.genutzt}/${r.wunsch} | ${r.leerlaufMin} | ${r.jagdUngespieltMin}`);
console.log(lines.join('\n'));
require('fs').writeFileSync(require('path').join(__dirname, `zeit_vs_schritte_slots${SLOTS}.txt`), lines.join('\n') + '\n');
