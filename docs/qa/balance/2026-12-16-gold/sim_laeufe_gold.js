// Tagesmodell der sechs Spielweisen (Durchläufe 2026-12-09).
// Kampfausgänge: Tabelle aus der ECHTEN CombatEngine (zz_durchlauf_probe,
// table_alt.json = Live-Stand, table_neu.json = nach balance_systeme_gesamt).
// Wirtschaft/Heilung/XP: Live-Formeln (Heilzeit = HP × s/HP × K.O.-Faktor 2,
// Kill-XP 6·L^1,8, Bedarf 6·L^2,5, Wiederholung ×0,4, Turm ×1,5, Arbeit 10/h).
// node sim_laeufe.js [alt|neu] [runs]
const fs = require('fs');
const path = require('path');
const STATE = process.argv[2] || 'neu';
const RUNS = +(process.argv[3] || 300);
const OVR = process.argv[4] ? JSON.parse(process.argv[4]) : {};
const T = JSON.parse(fs.readFileSync(path.join(__dirname, `table_${STATE}.json`), 'utf8'));
const HP = JSON.parse(fs.readFileSync(path.join(__dirname, 'hp_alt.json'), 'utf8'));
const tab = {};
for (const r of T) tab[`${r.moves}|${r.node}|${r.lv}`] = r;
let seed = 1;
const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);

const xpToNext = (L) => Math.round(6 * Math.pow(L, 2.5));
const killXp = (L, boss = false) => 6 * Math.pow(Math.max(1, L), 1.8) * (boss ? 3 : 1);
const party = (n) => (n > 15 ? 3 : n > 5 ? 2 : 1);
const STARTERS = ['infernoclaw', 'tidelord', 'vineguard'];
const COMMON_HP = (L) => { const ks = Object.keys(HP).filter((k) => !STARTERS.includes(k)); return ks.reduce((s, k) => s + HP[k][L - 1], 0) / ks.length; };
const SEC_PER_HP = { epic: 55, common: 25 };
const FISH_PER_HP = { epic: 0.35, common: 0.2 };
let SKIPK = 0.75;
const skipGold = (min) => (min <= 0 ? 0 : Math.ceil(10 * Math.pow(min, SKIPK)));
// Neuer Stand: Kampfschule ab Knoten 6 (trainierte Moves), Zucht ab 9 statt 14.
const SCHOOL_NODE = STATE === 'neu' ? 6 : 99;
const BREED_NODE = STATE === 'neu' ? 9 : 14;

// Spielweisen. sessions = Uhrzeiten der Sitzungen, min = Minuten je Sitzung.
const STYLES = {
  'L1 Pfad-only (Feuer)': { starter: 0, sessions: [8, 13, 19, 22], min: 8, steps: 4000, hunts: 'minimal', replays: 'stuck', tower: false, train: false, work: 1, fishPerDay: 60, hospSlots: 1, goldSkip: false },
  'L2 Aufbau zuerst (Wasser)': { starter: 1, sessions: [8, 12.5, 18, 21.5], min: 7, steps: 6000, hunts: 'some', replays: 'stuck', tower: false, train: true, work: 3, fishPerDay: 250, hospSlots: 2, goldSkip: false, buildDays: 2 },
  'L3 Sammler (Pflanze)': { starter: 2, sessions: [7.5, 10, 12.5, 15, 18, 21.5], min: 7, steps: 10000, hunts: 'many', replays: 'stuck', tower: false, train: true, work: 4, fishPerDay: 220, hospSlots: 2, goldSkip: false, breed: true },
  'L4 Trainer (Feuer)': { starter: 0, sessions: [8, 12.5, 18, 21.5], min: 10, steps: 6000, hunts: 'some', replays: 'always', tower: true, train: true, work: 2, fishPerDay: 300, hospSlots: 2, goldSkip: false },
  'L5 Faul/AFK (Wasser)': { starter: 1, sessions: [8, 20], min: 5, steps: 3000, hunts: 'minimal', replays: 'never', tower: false, train: false, work: 2, fishPerDay: 120, hospSlots: 1, goldSkip: false },
  'L6 Optimierer (Pflanze)': { starter: 2, sessions: [7.5, 10, 12.5, 15, 18, 21.5], min: 8, steps: 8000, hunts: 'many', replays: 'always', tower: true, train: true, work: 4, fishPerDay: 350, hospSlots: 3, goldSkip: true },
};

function winRow(moves, node, lv) {
  const l = Math.max(1, Math.min(10, lv));
  const lo = Math.floor(l), hi = Math.min(10, lo + 1), f = l - lo;
  const a = tab[`${moves}|${node}|${lo}`], b = tab[`${moves}|${node}|${hi}`];
  return { win: a.win * (1 - f) + b.win * f, hp: a.hpWin * (1 - f) + b.hpWin * f, acts: a.acts, xp: a.xp };
}

function simulate(sty) {
  const st = { ...sty, ...OVR }; SKIPK = st.skipK ?? 0.75;
  const starter = STARTERS[st.starter];
  // monsters: [level, xp, rarity]
  const mons = [{ L: 1, xp: 0, r: 'epic', id: starter }, { L: 5, xp: 0, r: 'common' }];
  let node = 2; // Tutorial: Knoten 1–2 gespielt (gemessen, Lauf 1)
  let healFree = 0; // Stunde, ab der das Hauptteam wieder voll ist
  let fish = 0, gold = 120, baits = 3, catches = 0, fights = 0, losses = 0, replays = 0, towerFl = 1, hunts = 0;
  let activeMin = 25; // Tutorial ~25 min (gemessen inkl. Lesen)
  let waitBlocked = 0, goldSpent = 0, skippedH = 0, waitH = 0;
  const log = [];
  const DAYS = 21;
  const team = () => mons.slice().sort((a, b) => (b.r === 'epic') - (a.r === 'epic') || b.L - a.L);
  const teamLv = (n) => { const t = team().slice(0, party(n)); return t.reduce((s, m) => s + m.L, 0) / t.length; };
  const giveXp = (who, x) => { for (const m of who) { m.xp += x; while (m.L < 10 && m.xp >= xpToNext(m.L)) { m.xp -= xpToNext(m.L); m.L++; } if (m.L >= 10) m.xp = 0; } };
  const healHours = (who, frac, ko) => {
    let s = 0, f = 0;
    for (const m of who) {
      const hp = m.r === 'epic' ? HP[m.id][m.L - 1] : COMMON_HP(m.L);
      const miss = hp * (ko ? 1 : frac) * (ko ? 2 : 1);
      s += miss * SEC_PER_HP[m.r]; f += miss * FISH_PER_HP[m.r];
    }
    return { h: s / 3600 / Math.min(st.hospSlots, who.length), fish: f };
  };
  for (let day = 0; day < DAYS; day++) {
    fish += day === 0 ? 0 : st.fishPerDay;
    if (st.buildDays && day < st.buildDays) fish += 0; // Aufbau: Fisch kommt später voll
    gold += (st.goldPerDay ? (st.goldPerDay[Math.min(day, st.goldPerDay.length - 1)]) : 110); // 2026-12-16: Tagesgold ohne Sterne aus goldsim2
    // passive XP: Arbeitsplätze (10/h × Energie)
    const energy = st.steps >= 6000 ? 0.82 : st.steps >= 3000 ? 0.4 : 0.1;
    for (const m of team().slice(0, st.work)) giveXp([m], 10 * 24 * energy);
    // Jagden: Schritte → Funde, Köder → Fänge. 2 Slots ab Knoten 2 (Scout Post).
    const huntCap = { minimal: node > 15 && mons.length < 3 ? 2 : 0, some: 3, many: 99 }[st.hunts];
    const findsBySteps = Math.min(2 * Math.min(st.sessions.length, st.steps / 1000) * 2, 4 * st.steps / 1000);
    const finds = Math.min(huntCap * 2, Math.floor(findsBySteps));
    if (finds > 0) {
      hunts += Math.ceil(finds / 2);
      baits += Math.min(10, Math.floor(fish * 0.15)); fish -= Math.min(10, Math.floor(fish * 0.15)); // Werkbank
      const pThrow = 0.45;
      let got = 0;
      for (let i = 0; i < finds && baits > 0; i++) {
        // ~20 % der Funde fallen schon beim ersten Attack um (Messung §10)
        if (rnd() < 0.2) { giveXp(team().slice(0, 2), killXp(5) / 2); continue; }
        let caught = false;
        while (baits > 0 && !caught) { baits--; caught = rnd() < pThrow; }
        if (caught) got++;
      }
      catches += got;
      const housing = 5 + Math.min(day * 2, 10);
      for (let i = 0; i < got && mons.length < housing; i++) mons.push({ L: 5, xp: 0, r: 'common' });
      activeMin += Math.ceil(finds / 2) * 3 + got * 0.5;
      const hh = healHours(team().slice(1, 3), 0.3, false); fish -= hh.fish * 0.5;
    }
    // Zucht: +1 Monster je 32 h ab Brut-Knoten (Sammler/Optimierer)
    if (st.breed && node > BREED_NODE && day % 2 === 0) mons.push({ L: 1, xp: 0, r: 'common' });
    // Turm (Gilde): Etagen bis Lv-Wand, 12 Marken + 1/h.
    if (st.tower) {
      let marks = 12 + 12;
      while (marks > 0 && towerFl <= 14) {
        const lvE = 5 + Math.floor((towerFl - 1) / 2);
        const tl = teamLv(Math.max(node, 6));
        const p = Math.max(0.05, Math.min(0.97, 0.5 + (tl - lvE) * 0.15));
        marks--; activeMin += 1.5;
        const who = team().slice(0, party(Math.max(node, 6)));
        if (rnd() < p) { giveXp(who, killXp(lvE) * 1.5 * Math.max(1, who.length - 1) / who.length); towerFl++; }
        else break;
      }
    }
    // Sitzungen: Pfad-Versuche, solange das Team geheilt ist.
    for (const hour of st.sessions) {
      const now = day * 24 + hour;
      // Aufbau zuerst: die ersten Tage nur ein Kampf pro Tag (erste Sitzung).
      let budget = st.buildDays && day < st.buildDays ? (hour === st.sessions[0] ? 2 : 0) : st.min;
      const moves = st.train && node >= SCHOOL_NODE ? 'naive' : 'kit';
      while (budget > 0 && node <= 20) {
        if (healFree > now) {
          const waitMin = (healFree - now) * 60;
          if (st.goldSkip && gold >= skipGold(waitMin) && waitMin < (st.maxSkipMin ?? 120)) { gold -= skipGold(waitMin); goldSpent += skipGold(waitMin); skippedH += waitMin / 60; healFree = now; }
          else { waitBlocked++; waitH += Math.min(waitMin / 60, 4); break; }
        }
        const lv = teamLv(node);
        const w = winRow(moves, node, lv);
        const who = team().slice(0, party(node));
        fights++; budget -= 2; activeMin += 2;
        if (rnd() < w.win) {
          const stars = w.hp < 0.4 ? 1.5 : 1.3;
          giveXp(who, (w.xp * stars) / who.length);
          gold += (st.starGold ?? 60);
          const hh = healHours(who, w.hp, false);
          if (fish >= hh.fish) { fish -= hh.fish; healFree = now + hh.h; } else { healFree = now + hh.h + (hh.fish - fish) / Math.max(1, st.fishPerDay) * 24; fish = 0; }
          log.push({ day, node, lv: +lv.toFixed(1), win: 1 });
          node++;
          if (node > 20) break;
        } else {
          losses++;
          const hh = healHours(who, 1, true);
          if (fish >= hh.fish) { fish -= hh.fish; healFree = now + hh.h; } else { healFree = now + hh.h + (hh.fish - fish) / Math.max(1, st.fishPerDay) * 24; fish = 0; }
          log.push({ day, node, lv: +lv.toFixed(1), win: 0 });
          // Wiederholungen für XP (×0,4), wenn der Spieler das tut
          if (st.replays !== 'never' && node > 3) {
            const reps = st.replays === 'always' ? 3 : 2;
            for (let k = 0; k < reps; k++) {
              const rn = node - 1 - k; if (rn < 3) break;
              const rw = winRow(moves, rn, teamLv(rn));
              replays++; activeMin += 1.5;
              if (rnd() < rw.win) giveXp(team().slice(0, party(rn)), rw.xp * 1.3 * 0.4 / party(rn));
            }
          }
          break;
        }
      }
      if (node > 20) return { day: day + hour / 24, node, fights, losses, replays, catches, hunts, activeMin, perDay: activeMin / (day + 1), waitBlocked, waitH, goldSpent, skippedH, team: mons.length, lv: teamLv(20), log };
    }
  }
  return { day: 99, node, fights, losses, replays, catches, hunts, activeMin, perDay: activeMin / DAYS, waitBlocked, waitH, goldSpent, skippedH, team: mons.length, lv: teamLv(20), log };
}

const res = {};
for (const [name, sty] of Object.entries(STYLES)) {
  const rs = [];
  for (let i = 0; i < RUNS; i++) { seed = 1000 + i * 7; rs.push(simulate(sty)); }
  rs.sort((a, b) => a.day - b.day);
  const med = (k) => { const v = rs.map((r) => r[k]).sort((a, b) => a - b); return v[Math.floor(v.length / 2)]; };
  res[name] = {
    tagBossMedian: +rs[Math.floor(RUNS / 2)].day.toFixed(1), p10: +rs[Math.floor(RUNS * 0.1)].day.toFixed(1), p90: +rs[Math.floor(RUNS * 0.9)].day.toFixed(1),
    nieGeschafft21Tage: rs.filter((r) => r.day >= 99).length / RUNS,
    kaempfe: med('fights'), niederlagen: med('losses'), wiederholungen: med('replays'), faenge: med('catches'), jagden: med('hunts'),
    aktivMinGesamt: Math.round(med('activeMin')), aktivMinProTag: Math.round(med('perDay')), heilblockiertSitzungen: med('waitBlocked'),
    goldSkip: med('goldSpent'), teamGroesse: med('team'),
    // Knoten pro Tag (Median-Lauf)
    verlauf: (() => { const r = rs[Math.floor(RUNS / 2)]; const byDay = {}; for (const e of r.log) if (e.win) byDay[e.day] = e.node; return byDay; })(),
  };
}
const outFile = path.join(__dirname, `laeufe_${STATE}${process.argv[4] ? '_ovr' : ''}.json`);
fs.writeFileSync(outFile, JSON.stringify(res, null, 1));
for (const [k, v] of Object.entries(res)) console.log(k.padEnd(28), `Boss Tag ${v.tagBossMedian} (p10 ${v.p10}, p90 ${v.p90}) nie:${Math.round(v.nieGeschafft21Tage * 100)}% Kämpfe ${v.kaempfe} Niederl. ${v.niederlagen} Wdh ${v.wiederholungen} Fänge ${v.faenge} aktiv ${v.aktivMinProTag} min/Tag  heilblockiert ${v.heilblockiertSitzungen} Gold-Skip ${v.goldSkip}`);
