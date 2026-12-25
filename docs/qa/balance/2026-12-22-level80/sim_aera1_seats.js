// Era-I day model 2026-12-16 (balance-tester): path + XP + healing + building
// economy in ONE run, per starter. Fight outcomes come from the real
// CombatEngine (table_<tag>.json, test/zz_aera1_probe_test.dart "table per
// starter"); economy numbers are the live building_defs (live/), the code's
// starter goals and the live path rewards.
//
// node sim_aera1.js <tableTag> [runs] [overridesJSON]
//   overrides: { costGrowth, timeGrowth, goalMult, goalExtra:{wood,stone},
//                styles:[names], pathRewardsFile, startWood, startStone }
const fs = require('fs');
const path = require('path');
const TAG = process.argv[2] || 'live';
const RUNS = +(process.argv[3] || 200);
const OVR = process.argv[4] ? JSON.parse(process.argv[4]) : {};
const D = require('path').join(__dirname, '..', '2026-12-16-aera1');
const T = JSON.parse(fs.readFileSync(path.join(D, `table_${TAG}.json`), 'utf8'));
const HP = JSON.parse(fs.readFileSync(path.join(D, 'hp.json'), 'utf8'));
const NODES = JSON.parse(fs.readFileSync(OVR.pathFile || path.join(D, 'live/path_nodes.json'), 'utf8'))
  .sort((a, b) => a.node_order - b.node_order);
const tab = {};
for (const r of T) tab[`${r.starter}|${r.moves}|${r.node}|${r.lv}`] = r;
let seed = 1;
const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);

// ── dials ──
const COST_G = OVR.costGrowth ?? 1.5, TIME_G = OVR.timeGrowth ?? 2.0;
const GOAL_MULT = OVR.goalMult ?? 1;
const xpToNext = (L) => Math.round(6 * Math.pow(L, 2.5));
const killXp = (L, boss = false) => 6 * Math.pow(Math.max(1, L), 1.8) * (boss ? 3 : 1);
const party = (n) => (n > 15 ? 3 : n > 5 ? 2 : 1);
const STARTERS = ['infernoclaw', 'tidelord', 'vineguard'];
const COMMONS = Object.keys(HP).filter((k) => !STARTERS.includes(k));
const COMMON_HP = (L) => COMMONS.reduce((s, k) => s + HP[k][L - 1], 0) / COMMONS.length;
const SEC_PER_HP = { epic: 55, common: 25 }, FISH_PER_HP = { epic: 0.35, common: 0.2 };
const skipGold = (min) => (min <= 0 ? 0 : Math.ceil(10 * Math.pow(min, 0.75)));

// ── buildings (live building_defs, L1) ──
const B = {
  healing_hut: { w: 72, s: 48, min: 2, node: 1, n: 1 },
  small_wood_camp: { w: 120, s: 80, min: 6, node: 2, n: 2, res: 'wood' },
  small_quarry: { w: 120, s: 80, min: 6, node: 2, n: 2, res: 'stone' },
  fish_shop: { w: 108, s: 72, min: 6, node: 2, n: 1, fish: true },
  scout_post: { w: 0, s: 78, min: 6, node: 2, n: 1 },
  small_house: { w: 84, s: 56, min: 5, node: 3, n: 4 },
  builder_camp: { w: 144, s: 96, min: 8, node: 4, n: 1 },
  storehouse: { w: 108, s: 72, min: 5, node: 5, n: 2, store: true },
  gold_vault: { w: 84, s: 56, min: 5, node: 5, n: 1 },
  combat_school: { w: 72, s: 48, min: 7.2, node: 6, n: 1 },
  large_house: { w: 132, s: 88, min: 5, node: 9, n: 1 },
  hatchery: { w: 108, s: 72, min: 5, node: 9, n: 1 },
  breeding_hut: { w: 108, s: 72, min: 5, node: 9, n: 1 },
};
const CAP = OVR.cap ?? 10;
const costAt = (t, L) => ({ w: Math.round(B[t].w * Math.pow(COST_G, L - 1)), s: Math.round(B[t].s * Math.pow(COST_G, L - 1)) });
// Real ladder (building_definitions.dart constructionSecondsAt): L1/L2 capped
// (kFirstBuildCapSeconds / kSecondLevelCapSeconds build-seconds = real seconds),
// from L3 on base × growth^(L−2).
const L1CAP = OVR.l1cap ?? 24, L2CAP = OVR.l2cap ?? 96;
const hoursAt = (t, L) => (L <= 1 ? Math.min(B[t].min * 60, L1CAP) / 3600 : L === 2 ? Math.min(B[t].min * 60, L2CAP) / 3600 : (B[t].min / 60) * Math.pow(TIME_G, L - 2));

// ── starter goals (lib/features/settlement/services/starter_goals.dart) ──
const LADDER = [
  { id: 'upgrade_4', ok: (g) => g.maxL >= 4, w: 900, s: 600 },
  { id: 'lv3_x4', ok: (g) => g.atLeast(3) >= 4, w: 800, s: 500 },
  { id: 'upgrade_5', ok: (g) => g.maxL >= 5, w: 1200, s: 800, gold: 40 },
  { id: 'lv4_x6', ok: (g) => g.atLeast(4) >= 6, w: 1500, s: 1000 },
  { id: 'lv5_x4', ok: (g) => g.atLeast(5) >= 4, w: 2000, s: 1300, gold: 50 },
  { id: 'lv5_x8', ok: (g) => g.atLeast(5) >= 8, w: 3000, s: 2000, gold: 80 },
  { id: 'upgrade_7', ok: (g) => g.maxL >= 7, w: 2500, s: 1600 },
];
const GOALS = OVR.goals || [
  { id: 'build_builder_camp', ok: (g) => g.built('builder_camp') >= 1, w: 250, s: 150 },
  { id: 'win_3', ok: (g) => g.wins >= 3, w: 200, s: 120 },
  { id: 'build_scout_post', ok: (g) => g.built('scout_post') >= 1, w: 300, s: 180 },
  { id: 'monsters_3', ok: (g) => g.mons >= 3, gold: 30 },
  { id: 'upgrade_2', ok: (g) => g.maxL >= 2, w: 350, s: 220 },
  { id: 'buildings_8', ok: (g) => g.count >= 8, w: 400, s: 250 },
  { id: 'win_8', ok: (g) => g.wins >= 8, w: 400, s: 250, gold: 25 },
  { id: 'build_hatchery', ok: (g) => g.built('hatchery') >= 1, w: 350, s: 220, gold: 30 },
  { id: 'monsters_6', ok: (g) => g.mons >= 6, gold: 50 },
  { id: 'upgrade_3', ok: (g) => g.maxL >= 3, w: 700, s: 450 },
  { id: 'win_15', ok: (g) => g.wins >= 15, w: 600, s: 400, gold: 60 },
  ...(OVR.ladder ? LADDER.map((x) => ({ ...x, w: x.w * OVR.ladder, s: x.s * OVR.ladder })) : []),
];

const STYLES = {
  'Pfad-only': { sessions: [8, 13, 19, 22], min: 8, steps: 4000, hunts: 0, replays: 'stuck', tower: false, school: false, fishPerDay: 60, hospSlots: 1, goldSkip: false, trips: 0.3, build: true },
  'Aktiv (Ziel-Spieler)': { sessions: [8, 12.5, 18, 21.5], min: 7, steps: 6000, hunts: 2, replays: 'stuck', tower: false, school: true, fishPerDay: 160, hospSlots: 2, goldSkip: false, trips: 1, build: true },
  'Optimierer': { sessions: [7.5, 10, 12.5, 15, 18, 21.5], min: 10, steps: 8000, hunts: 3, replays: 'always', tower: true, school: true, fishPerDay: 300, hospSlots: 3, goldSkip: true, trips: 1.3, build: true },
  'Optimierer ohne Gold-Skip': { sessions: [7.5, 10, 12.5, 15, 18, 21.5], min: 10, steps: 8000, hunts: 3, replays: 'always', tower: true, school: true, fishPerDay: 300, hospSlots: 3, goldSkip: false, trips: 1.3, build: true },
};

function winRow(starter, moves, node, lv) {
  const l = Math.max(1, Math.min(10, lv));
  const lo = Math.floor(l), hi = Math.min(10, lo + 1), f = l - lo;
  const a = tab[`${starter}|${moves}|${node}|${lo}`], b = tab[`${starter}|${moves}|${node}|${hi}`];
  return { win: a.win * (1 - f) + b.win * f, hp: a.hpWin * (1 - f) + b.hpWin * f, xp: a.xp };
}

function simulate(starter, sty) {
  const st = { ...sty };
  const mons = [{ L: 1, xp: 0, r: 'epic', id: starter }, { L: 5, xp: 0, r: 'common' }];
  let node = 3; // tutorial = nodes 1–2
  let healFree = 0;
  let fish = 20, gold = 60, baits = 3, catches = 0, fights = 0, losses = 0, replays = 0, towerFl = 1;
  let activeMin = 25, goldSpent = 0, wins = 2;
  const firstTry = {}; // node -> won on first try?
  const DAYS = 14;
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
    return { h: s * (1 - (OVR.healCut ?? 0)) / 3600 / Math.min(st.hospSlots, who.length), fish: f }; // healCut: share the hut level + crew take off (not modelled per level)
  };
  // ── economy state ──
  const E = { wood: OVR.startWood ?? 678, stone: OVR.startStone ?? 258, packsW: 0, packsS: 0 };
  const blds = [{ t: 'healing_hut', L: 1, busyUntil: 0, queued: false }];
  const jobs = []; // {b, L, start, end}
  const claimed = new Set();
  const dayLog = [];
  const firstBuilds = [];
  let lost = 0;
  const built = (t) => blds.filter((b) => b.t === t && b.L >= 1).length;
  const storeCap = () => 500 + blds.filter((b) => b.t === 'storehouse' && b.L >= 1).reduce((s, b) => s + 500 * Math.pow(1.4, b.L - 1), 0);
  const energy = st.steps >= 8000 ? 0.88 : st.steps >= 6000 ? 0.82 : st.steps >= 3000 ? 0.4 : 0.1;
  const prodPerH = (res) => {
    let p = 20; // castle
    const posts = blds.filter((b) => B[b.t].res === res && b.L >= 1);
    for (const b of posts) p += 20 * 0.2 * Math.pow(1.3, b.L - 1);
    // workers: up to L seats per post, monsters are shared between wood/stone
    const seatF = (L) => OVR.seatP ? Math.round(1 + 19 * Math.pow((L - 1) / 79, OVR.seatP)) : L; const seats = posts.reduce((s, b) => s + seatF(b.L), 0);
    const workers = Math.min(seats, Math.ceil(mons.length / 2));
    const avgL = posts.length ? posts.reduce((s, b) => s + b.L, 0) / posts.length : 1;
    p += workers * 4 * Math.pow(1.1, avgL - 1) * energy;
    return p;
  };
  const slots = () => (OVR.slotsBase ?? 1) + (blds.some((b) => b.t === 'builder_camp' && b.L >= 1) ? 1 : 0);
  const queueSlots = () => (OVR.queue ?? 1) + (blds.some((b) => b.t === 'builder_camp' && b.L >= 8) ? 1 : 0);
  const gstate = () => ({ built, wins, mons: mons.length, maxL: Math.max(...blds.map((b) => b.L)), count: blds.filter((b) => b.L >= 1).length, atLeast: (L) => blds.filter((b) => b.L >= L).length });
  const claimGoals = () => {
    for (const g of GOALS) if (!claimed.has(g.id) && g.ok(gstate())) { claimed.add(g.id); E.wood += (g.w || 0) * GOAL_MULT; E.stone += (g.s || 0) * GOAL_MULT; gold += g.gold || 0; }
  };
  const nodeRewards = (n) => {
    const r = (NODES.find((x) => x.node_order === n) || {}).rewards || {};
    for (const [k, v] of Object.entries(r.items || {})) {
      const m = /^pack_(wood|stone|gold|fish)_(\d+)$/.exec(k);
      if (!m) { if (k === 'catch_lure') baits += v; continue; }
      const amt = +m[2] * v;
      if (m[1] === 'wood') E.wood += amt; else if (m[1] === 'stone') E.stone += amt; else if (m[1] === 'gold') gold += amt; else fish += amt;
    }
  };
  let lastT = 8; // hours since day 0 00:00
  const advance = (tNow) => {
    // production + finishing jobs between lastT and tNow (1/4 h steps)
    for (let t = lastT; t < tNow; t += 0.25) {
      const dt = Math.min(0.25, tNow - t);
      const cap = storeCap();
      for (const res of ['wood', 'stone']) {
        const p = prodPerH(res) * dt;
        if (E[res] < cap) { const add = Math.min(p, cap - E[res]); E[res] += add; lost += p - add; } else lost += p;
      }
      // jobs
      for (const j of jobs) if (!j.done && j.start != null && j.end <= t + dt) { j.done = true; j.b.L = j.L; j.b.busy = false; }
      // promote queued
      let active = jobs.filter((j) => !j.done && j.start != null).length;
      for (const j of jobs) if (!j.done && j.start == null && active < slots()) { j.start = t + dt; j.end = j.start + j.h; active++; }
    }
    lastT = tNow;
  };
  const FOCUS = new Set();
  const tryBuild = (tNow, focus, night) => {
    for (let guard = 0; guard < 30; guard++) {
      const active = jobs.filter((j) => !j.done && j.start != null).length;
      const queued = jobs.filter((j) => !j.done && j.start == null).length;
      if (active >= slots() && queued >= queueSlots()) return;
      // candidates
      const cands = [];
      for (const [t, d] of Object.entries(B)) {
        if (node <= d.node && !(t === 'healing_hut')) continue; // unlocked when node d.node WON (node = next to fight)
        const have = blds.filter((b) => b.t === t);
        if (have.length < d.n) cands.push({ t, L: 1, b: null });
        for (const b of have) if (!b.busy && b.L < CAP) cands.push({ t, L: b.L + 1, b });
      }
      if (!cands.length) return;
      const score = (c) => {
        const k = costAt(c.t, c.L); let s = k.w + k.s;
        if (c.L === 1) s *= 0.3; // new buildings first
        if (focus && c.b && (FOCUS.has(c.b) || ((B[c.t].res || B[c.t].store || c.t === "builder_camp" || c.t === "healing_hut") && FOCUS.size < (OVR.focusN ?? 4) && FOCUS.add(c.b)))) s *= focus;
        if (night) s /= Math.min(12, hoursAt(c.t, c.L) + 0.5);
        if (c.t === 'builder_camp' && c.L === 1) s *= 0.1;
        return s;
      };
      cands.sort((a, b) => score(a) - score(b));
      let pick = null;
      for (const c of cands) { const k = costAt(c.t, c.L); if (E.wood >= k.w && E.stone >= k.s) { pick = c; break; } }
      if (!pick) return;
      const k = costAt(pick.t, pick.L);
      E.wood -= k.w; E.stone -= k.s;
      let b = pick.b;
      if (!b) { b = { t: pick.t, L: 0 }; blds.push(b); }
      b.busy = true;
      const h = hoursAt(pick.t, pick.L);
      const j = { b, L: pick.L, h, start: null };
      if (active < slots()) { j.start = tNow; j.end = tNow + h; }
      jobs.push(j);
      if (tNow < 24 + 8) firstBuilds.push({ t: pick.t, L: pick.L, min: Math.round(h * 60) });
    }
  };

  let bossT = null;
  for (let day = 0; day < DAYS && bossT == null; day++) {
    fish += day === 0 ? 0 : st.fishPerDay;
    gold += 110;
    if (day > 0) { E.wood += 120 + 600 * st.trips; E.stone += 180 + 350 * st.trips; } // daily tasks + gather trips
    for (const m of team().slice(0, 4)) giveXp([m], 10 * 24 * energy);
    // hunts: catches + XP from defeated finds
    if (st.hunts > 0 && node > 2) {
      const finds = Math.min(2 * st.hunts, Math.floor(st.steps / 1000) * 2);
      baits += Math.min(12, Math.floor(fish * 0.15)); fish -= Math.min(12, Math.floor(fish * 0.15));
      let got = 0;
      for (let i = 0; i < finds && baits > 0; i++) {
        if (rnd() < 0.2) { giveXp(team().slice(0, 2), killXp(5) / 2); continue; }
        let caught = false;
        while (baits > 0 && !caught) { baits--; caught = rnd() < 0.45; }
        if (caught) got++;
      }
      catches += got;
      const housing = 5 + Math.min(day * 2, 10);
      for (let i = 0; i < got && mons.length < housing; i++) mons.push({ L: 4 + Math.floor(rnd() * 3), xp: 0, r: 'common' });
      activeMin += st.hunts * 3 + got * 0.5;
    }
    if (st.tower) {
      let marks = day === 0 ? 12 : 24;
      while (marks > 0 && towerFl <= 14) {
        const lvE = 5 + Math.floor((towerFl - 1) / 2);
        const tl = teamLv(Math.max(node, 6));
        const p = Math.max(0.05, Math.min(0.97, 0.5 + (tl - lvE) * 0.15));
        marks--; activeMin += 1.5;
        const who = team().slice(0, party(Math.max(node, 6)));
        if (rnd() < p) { giveXp(who, killXp(lvE) * 1.5 / who.length); towerFl++; } else break;
      }
    }
    for (const hour of st.sessions) {
      const now = day * 24 + hour;
      if (st.build) { advance(now); claimGoals(); tryBuild(now, st.focus, hour === st.sessions[st.sessions.length - 1]); activeMin += 1; }
      let budget = st.min;
      const moves = OVR.naive && st.school && node > 6 ? 'naive' : 'kit'; // kit: naive pick was worse than the kit from K15 on (cands_out1), so 'school' no longer means naive
      while (budget > 0 && node <= 20) {
        if (healFree > now) {
          const waitMin = (healFree - now) * 60;
          if (st.goldSkip && gold >= skipGold(waitMin) && waitMin < 180) { gold -= skipGold(waitMin); goldSpent += skipGold(waitMin); healFree = now; }
          else break;
        }
        const lv = teamLv(node);
        const w = winRow(starter, moves, node, lv);
        const who = team().slice(0, party(node));
        fights++; budget -= 2; activeMin += 2;
        const won = rnd() < w.win;
        if (firstTry[node] == null) firstTry[node] = { won, lv };
        if (won) {
          giveXp(who, (w.xp * 1.3) / who.length);
          gold += 60; wins++;
          const hh = healHours(who, w.hp, false);
          if (fish >= hh.fish) { fish -= hh.fish; healFree = now + hh.h; } else { healFree = now + hh.h + (hh.fish - fish) / Math.max(1, st.fishPerDay) * 24; fish = 0; }
          nodeRewards(node);
          node++;
          if (node > 20) { bossT = now; break; }
        } else {
          losses++;
          const hh = healHours(who, 1, true);
          if (fish >= hh.fish) { fish -= hh.fish; healFree = now + hh.h; } else { healFree = now + hh.h + (hh.fish - fish) / Math.max(1, st.fishPerDay) * 24; fish = 0; }
          if (st.replays !== 'never' && node > 3) {
            const reps = st.replays === 'always' ? 4 : 2;
            for (let k = 0; k < reps; k++) {
              const rn = node - 1 - k; if (rn < 3) break;
              const rw = winRow(starter, moves, rn, teamLv(rn));
              replays++; activeMin += 1.5;
              if (rnd() < rw.win) giveXp(team().slice(0, party(rn)), rw.xp * 1.3 * 0.4 / party(rn));
            }
          }
          break;
        }
      }
      if (st.build) { advance(now + 0.01); claimGoals(); tryBuild(now + 0.01, st.focus, hour === st.sessions[st.sessions.length - 1]); }
    }
    // Work XP (xp_balance workPerHour 10 × 1.05^(L−1), energy-gated): every
    // monster on a post earns it all day; battle monsters may hold posts too.
    if ((OVR.workXp ?? 10) > 0) for (const m of mons) giveXp([m], 24 * (OVR.workXp ?? 10) * Math.pow(1.05, 2) * (OVR.energy ?? 0.85));
    advance((day + 1) * 24);
    const lv = blds.filter((b) => b.L >= 1).map((b) => b.L);
    dayLog.push({ day: day + 1, node, l5: lv.filter((x) => x >= 5).length, l10: lv.filter((x) => x >= 10).length, n: lv.length, sumL: lv.reduce((a, b) => a + b, 0), wood: Math.round(E.wood), stone: Math.round(E.stone), lv: +teamLv(20).toFixed(1), lost: Math.round(lost) });
  }
  // keep building to day 8 even after the boss (the city keeps growing)
  for (let day = dayLog.length; day < 8; day++) {
    E.wood += 120 + 600 * st.trips; E.stone += 180 + 350 * st.trips;
    for (const hour of st.sessions) { const now = day * 24 + hour; advance(now); claimGoals(); tryBuild(now, st.focus, hour === st.sessions[st.sessions.length - 1]); }
    advance((day + 1) * 24);
    const lv = blds.filter((b) => b.L >= 1).map((b) => b.L);
    dayLog.push({ day: day + 1, node: 21, l5: lv.filter((x) => x >= 5).length, l10: lv.filter((x) => x >= 10).length, n: lv.length, sumL: lv.reduce((a, b) => a + b, 0), wood: Math.round(E.wood), stone: Math.round(E.stone) });
  }
  return { boss: bossT == null ? 99 : bossT / 24, fights, losses, replays, catches, activeMin, goldSpent, firstTry, dayLog, firstBuilds, levels: blds.map((b) => `${b.t}:${b.L}`) };
}

const out = {};
const styles = OVR.styles || Object.keys(STYLES);
for (const starter of STARTERS) {
  for (const name of styles) {
    const sty = { ...STYLES[name], ...(OVR.style || {}) };
    const rs = [];
    for (let i = 0; i < RUNS; i++) { seed = 1000 + i * 7; rs.push(simulate(starter, sty)); }
    rs.sort((a, b) => a.boss - b.boss);
    const q = (p) => rs[Math.min(RUNS - 1, Math.floor(RUNS * p))];
    const med = (f) => { const v = rs.map(f).sort((a, b) => a - b); return v[Math.floor(v.length / 2)]; };
    const ft = {};
    for (let n = 3; n <= 20; n++) { const xs = rs.map((r) => r.firstTry[n]).filter(Boolean); ft[n] = xs.length ? { win: +(xs.filter((x) => x.won).length / xs.length).toFixed(2), lv: +(xs.reduce((s, x) => s + x.lv, 0) / xs.length).toFixed(1) } : null; }
    const byDay = (d, k) => med((r) => (r.dayLog[d - 1] || r.dayLog[r.dayLog.length - 1])[k]);
    if (OVR.debug) { console.log(starter, name); for (const d of q(0.5).dayLog) console.log(JSON.stringify(d)); console.log(q(0.5).levels.join(" ")); }
    out[`${starter} | ${name}`] = {
      bossMedian: +q(0.5).boss.toFixed(1), bossP10: +q(0.1).boss.toFixed(1), bossP90: +q(0.9).boss.toFixed(1),
      fights: med((r) => r.fights), losses: med((r) => r.losses), activeMinPerDay: Math.round(med((r) => r.activeMin / Math.max(1, Math.min(r.boss, 14)))),
      goldSkip: med((r) => r.goldSpent), firstTry: ft,
      buildings: Object.fromEntries([3, 5, 6, 7].map((d) => [`d${d}`, { l5: byDay(d, 'l5'), l10: byDay(d, 'l10'), n: byDay(d, 'n'), sumL: byDay(d, 'sumL') }])),
      firstBuilds: q(0.5).firstBuilds.slice(0, 12),
      levelsD7: q(0.5).levels,
    };
  }
}
const file = path.join(__dirname, `sim_${TAG}${OVR.tag ? '_' + OVR.tag : ''}.json`);
fs.writeFileSync(file, JSON.stringify(out, null, 1));
for (const [k, v] of Object.entries(out)) {
  const ft = (n) => (v.firstTry[n] ? `${Math.round(v.firstTry[n].win * 100)}%@${v.firstTry[n].lv}` : '-');
  console.log(`${k.padEnd(44)} Boss Tag ${String(v.bossMedian).padStart(4)} (p10 ${v.bossP10}, p90 ${v.bossP90})  Niederl ${v.losses}  aktiv ${v.activeMinPerDay}m/T  Skip ${v.goldSkip}  | 1.Versuch K3 ${ft(3)} K4 ${ft(4)} K5 ${ft(5)} K6 ${ft(6)} K8 ${ft(8)} K10 ${ft(10)} K15 ${ft(15)} | L5/L10 d5 ${v.buildings.d5.l5}/${v.buildings.d5.l10} d6 ${v.buildings.d6.l5}/${v.buildings.d6.l10} d7 ${v.buildings.d7.l5}/${v.buildings.d7.l10} (n ${v.buildings.d7.n})`);
}
