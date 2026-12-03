// Era-I build-economy simulation of an "active player" against the LIVE dials
// (building_defs / path_nodes / gather_defs / game_config, read 2026-11-28).
// Usage: node sim.js [steps/day] [battles/day] [variant]
//   variant: live | fix   (fix = proposed dials)
const fs = require('fs');
const STEPS = +(process.argv[2] || 6000);
const BATTLES_PER_DAY = +(process.argv[3] || 3);
const VARIANT = process.argv[4] || 'live';
const DAYS = +(process.argv[5] || 7);
const SEED = +(process.argv[6] || 1);
let rs = SEED; const rnd = () => ((rs = (rs * 1103515245 + 12345) % 2147483648) / 2147483648);

// ── dials ──
const PROD_MULT = +(process.env.MULT || (VARIANT === 'fix' ? 0.5 : 2.0));      // worker post wood/stone mult
const CASTLE_RATE = 20;                                 // castle wood & stone /h (L1)
const CASTLE_CAP = 500, CASTLE_GOLD_CAP = 2000;
const ENERGY_FULL_STEPS = 5000, DRAIN = 100 / 24, MAXP = 125, FLOOR = 0;
const GATHER_S_PER_UNIT = { wood: 3000, stone: 3000 }, UNITS_PER_CARRY = 20, TRAVEL_S = 300;
const SPOT = { wood: { cap: 1200, regen: 120 }, stone: { cap: 1000, regen: 100 } };
// building defs (live): cost L1, cost factor, build h L1, time factor, slots
const DEF = {
  small_wood_camp: { c: { wood: 120, stone: 80 }, cf: 1.3, h: 0.1, tf: 1.55, res: 'wood', mult: PROD_MULT, lf: 1.1, slots: 1, unlock: 2 },
  small_quarry: { c: { wood: 120, stone: 80 }, cf: 1.3, h: 0.1, tf: 1.55, res: 'stone', mult: PROD_MULT, lf: 1.1, slots: 1, unlock: 2 },
  large_wood_camp: { c: { wood: 192, stone: 128 }, cf: 1.3, h: 0.1667, tf: 1.3, res: 'wood', mult: PROD_MULT, lf: 1.5, slots: 2, unlock: 6 },
  // live: path node 7 grants the RETIRED id large_stone_camp -> never buildable
  large_quarry: { c: { wood: 192, stone: 128 }, cf: 1.3, h: 0.1667, tf: 1.55, res: 'stone', mult: PROD_MULT, lf: 1.5, slots: 2, unlock: VARIANT === 'fix' ? 7 : 999 },
  small_house: { c: { wood: 84, stone: 56 }, cf: 1.3, h: 0.0833, tf: 1.55, housing: 2, unlock: 3 },
  storehouse: { c: { wood: 108, stone: 72 }, cf: 1.3, h: 0.0833, tf: 1.3, store: 500, slf: 1.4, unlock: 5 },
};
const ONE_OFF = [ // unique buildings, built once when unlocked (cost only)
  ['healing_hut', 1, { wood: 72, stone: 48 }], ['thinker_circle', 1, { wood: 202, stone: 134 }],
  ['fish_shop', 2, { wood: 108, stone: 72 }], ['builder_camp', 4, { wood: 144, stone: 96 }],
  ['gold_vault', 5, { wood: 84, stone: 56 }], ['scout_post', 8, { stone: 78 }],
  ['hatchery', 14, { wood: 108, stone: 72 }], ['breeding_hut', 14, { wood: 108, stone: 72 }],
];
// path packs per node (live)
const PACK = { 5: [50, 30], 6: [60, 40], 7: [70, 50], 8: [80, 50], 9: [90, 60], 10: [90, 70], 11: [100, 70], 12: [100, 80], 13: [100, 90], 14: [100, 90], 15: [100, 90], 16: [200, 100], 17: [200, 100], 18: [200, 100], 19: [200, 100], 20: [200, 100] };
const STAR_GOLD = 25; // ~avg of 20/40 first-star gold per node

// monster pool: real rolled stats (anonymous) from the live DB
const POOL = fs.readFileSync(__dirname + '/pool.jsonl', 'utf8').trim().split('\n').map(JSON.parse);
const stat = (m, k) => Math.max(1, Math.round((+m[k] || 10) + (+m[k + 's'] || 0.3) * (m.lvl - 1)));
const newMonster = (lvl) => { const m = { ...POOL[Math.floor(rnd() * POOL.length)], lvl }; m.cs = m.cs ?? 0.2; return m; };

// ── state ──
const S = { wood: 750, stone: 300, gold: 20, energy: 100, battles: 1, monsters: [newMonster(4)],
  bld: [], oneOff: new Set(['healing_hut']), trip: null, spot: { wood: 1200, stone: 1000 },
  lost: { wood: 0, stone: 0 }, made: { pW: 0, pS: 0, aW: 0, aS: 0 }, spent: { wood: 0, stone: 0 }, builds: 0, upgrades: 0 };
const housing = () => 5 + S.bld.filter(b => b.t === 'small_house').reduce((a, b) => a + 2 + (b.l >= 5) + (b.l >= 10), 0);
const cap = () => CASTLE_CAP + S.bld.filter(b => b.t === 'storehouse').reduce((a, b) => a + 500 * Math.pow(1.4, b.l - 1), 0);
const costAt = (d, L) => Object.fromEntries(Object.entries(d.c).map(([k, v]) => [k, Math.round(v * Math.pow(d.cf, L - 1))]));
const afford = (c) => Object.entries(c).every(([k, v]) => S[k] >= v);
const pay = (c) => { for (const [k, v] of Object.entries(c)) { S[k] -= v; S.spent[k] = (S.spent[k] || 0) + v; } };
function rates() {
  let w = CASTLE_RATE, s = CASTLE_RATE;
  for (const b of S.bld) { const d = DEF[b.t]; if (!d.res || b.busyUntil > S.t) continue;
    for (const m of b.workers) { const v = stat(m, 'p') * d.mult * Math.pow(d.lf, b.l - 1); if (d.res === 'wood') w += v; else s += v; } }
  return { w, s };
}
const log = []; const csv = ['sim_h,day,wood,stone,gold,cap,woodRate,stoneRate,energy,buildings,levels,monsters,battles'];
function checkIn(day) {
  // 1. battles (path), healing assumed in between (not modelled here)
  S.bacc = (S.bacc||0) + BATTLES_PER_DAY / 4;
  while (S.bacc >= 1 && S.battles < 20) { S.bacc--; S.battles++; const p = PACK[S.battles]; if (p) { S.wood += p[0]; S.stone += p[1]; } S.gold += STAR_GOLD + (S.battles === 20 ? 60 : 0); }
  // 2. catches up to housing (~6/day target, 1.5 per check-in)
  let catches = 1.5; while (catches >= 1 && S.monsters.length < housing()) { S.monsters.push(newMonster(Math.max(3, 3 + S.battles / 2))); catches--; }
  S.monsters.forEach(m => m.lvl = Math.max(m.lvl, 3 + S.battles * 0.6));
  // 4. build
  const free = () => S.monsters.filter(m => !m.post && !m.onTrip);
  for (const [id, u, c] of ONE_OFF) if (!S.oneOff.has(id) && S.battles >= u && afford(c)) { pay(c); S.oneOff.add(id); S.builds++; S.day.b++; }
  const unlocked = (t) => S.battles >= DEF[t].unlock;
  const slotsOf = (b) => DEF[b.t].slots * b.l;
  let guard = 0;
  while (guard++ < 40) {
    // keep up to 2 monsters for the gather trip
    const idle = free().sort((a, b) => stat(b, 'p') - stat(a, 'p'));
    const spare = idle.length - 2;
    const openSlot = S.bld.find(b => DEF[b.t].res && b.workers.length < slotsOf(b));
    if (spare > 0 && openSlot) { const m = idle[0]; m.post = openSlot; openSlot.workers.push(m); continue; }
    const r = rates(); const need = r.w > r.s * 1.3 ? 'stone' : 'wood';
    const cand = [];
    if (S.monsters.length >= housing() && unlocked('small_house')) cand.push(['small_house']);
    if (S.lostSince > 0 && unlocked('storehouse') && !S.storeThisCi) cand.push(['storehouse']);
    if (spare > 0) for (const t of need === 'stone' ? ['large_quarry', 'small_quarry'] : ['large_wood_camp', 'small_wood_camp']) if (unlocked(t)) { cand.push([t]); break; }
    const prod = S.bld.filter(b => DEF[b.t].res && b.l < 10 && b.busyUntil <= S.t && b.workers.length >= slotsOf(b)).sort((a, b) => a.l - b.l);
    if (prod.length && spare > 0) cand.push(['up', prod[0]]);
    let done = false;
    for (const [t, x] of cand) {
      if (t === 'up') { const c = costAt(DEF[x.t], x.l + 1); if (afford(c)) { pay(c); x.l++; x.busyUntil = S.t + DEF[x.t].h * Math.pow(DEF[x.t].tf, x.l - 1); S.upgrades++; S.day.u++; S.day.waitH += DEF[x.t].h * Math.pow(DEF[x.t].tf, x.l - 1); done = true; break; } }
      else { const c = costAt(DEF[t], 1); if (afford(c)) { pay(c); if (t === 'storehouse') S.storeThisCi = true; S.bld.push({ t, l: 1, workers: [], busyUntil: S.t + DEF[t].h }); S.builds++; S.day.b++; S.day.waitH += DEF[t].h; done = true; break; } }
    }
    if (!done) { if (cand.length) S.day.blocked++; break; }
  }
  S.storeThisCi = false; S.lostSince = 0;
  // 5. gather trip: the (up to) 2 unposted monsters
  if (S.trip && S.trip.end <= S.t) { S[S.trip.r] += S.trip.amt; S.made[S.trip.r === 'wood' ? 'aW' : 'aS'] += S.trip.amt; S.day[S.trip.r === 'wood' ? 'aW' : 'aS'] += S.trip.amt; S.trip.g.forEach(m => m.onTrip = false); S.trip = null; }
  if (!S.trip) { const g = free().sort((a, b) => stat(b, 'g') - stat(a, 'g')).slice(0, 3); if (g.length) { const r = (S.stone + 1) / (S.wood + 1) < 0.8 ? 'stone' : 'wood';
      const rate = g.reduce((a, m) => a + stat(m, 'g'), 0) * 3600 / GATHER_S_PER_UNIT[r];
      const amt = Math.min(g.reduce((a, m) => a + stat(m, 'c'), 0) * UNITS_PER_CARRY, S.spot[r]);
      if (amt > 5) { S.spot[r] -= amt; g.forEach(m => m.onTrip = true); S.trip = { r, amt, g, end: S.t + amt / rate + TRAVEL_S / 3600 }; } } }
}
// steps arrive in 4 syncs a day (08, 12:30, 18, 21:30)
const CHECKINS = [8, 12.5, 18, 21.5]; const STEP_SHARE = [0.15, 0.3, 0.35, 0.2];
S.t = 8; S.lostSince = 0; const DAYLOG = []; const newDay = () => ({ pW: 0, pS: 0, aW: 0, aS: 0, lostW: 0, lostS: 0, b: 0, u: 0, blocked: 0, waitH: 0, eSum: 0, n: 0 }); S.day = newDay();
for (let h = 8; h < 8 + DAYS * 24; h += 0.25) {
  S.t = h; const day = Math.floor((h) / 24) + 1, hod = h % 24;
  const ci = CHECKINS.findIndex(c => Math.abs(c - hod) < 0.01);
  if (ci >= 0) {
    // steps → energy
    let steps = STEPS * STEP_SHARE[ci], p = S.energy;
    if (p < 100) { const use = Math.min(steps, (100 - p) * ENERGY_FULL_STEPS / 100); p += use * 100 / ENERGY_FULL_STEPS; steps -= use; }
    if (steps > 0 && p < MAXP) p = Math.min(MAXP, p + steps * 0.005);
    S.energy = p;
    checkIn(day);
  }
  // production tick (energy-gated)
  const mult = Math.max(FLOOR, S.energy / 100) * 0.25; const r = rates(); const c = cap();
  for (const [k, v, mk] of [['wood', r.w, 'pW'], ['stone', r.s, 'pS']]) {
    const add = v * mult; const room = Math.max(0, c - S[k]); const got = Math.min(add, room); S[k] += got; S.made[mk] += got; S.lost[k] += add - got; S.day[mk] += got; S.day[k === 'wood' ? 'lostW' : 'lostS'] += add - got; S.lostSince += add - got;
  }
  S.day.eSum += S.energy; S.day.n++; S.energy = Math.max(0, S.energy - DRAIN * 0.25);
  if (Math.abs(hod - 7.75) < 0.01) { DAYLOG.push({ day: Math.floor((h - 8) / 24) + 1, ...Object.fromEntries(Object.entries(S.day).map(([k, v]) => [k, Math.round(v)])), energyAvg: Math.round(S.day.eSum / S.day.n), stockW: S.wood | 0, stockS: S.stone | 0, gold: S.gold | 0, cap: cap() | 0, buildings: S.bld.length + S.oneOff.size + 1, levels: S.bld.reduce((a, b) => a + b.l, 0) + S.oneOff.size + 1, monsters: S.monsters.length, battles: S.battles, rateW: rates().w | 0, rateS: rates().s | 0 }); S.day = newDay(); }
  for (const k of ['wood', 'stone']) S.spot[k] = Math.min(SPOT[k].cap, S.spot[k] + SPOT[k].regen * 0.25);
  S.gold += (1 + 0.25 * S.bld.filter(b => b.t === 'small_house').length) * mult;
  if (Math.abs(hod - 21.5) < 0.01) { S.gold += 15 + 20 + 12 + 25; } // daily tasks + chest (day-1 chest)
  if (Math.abs(hod % 6) < 0.01 || ci >= 0) csv.push([h - 8, day, S.wood | 0, S.stone | 0, S.gold | 0, cap() | 0, r.w | 0, r.s | 0, S.energy | 0, S.bld.length + S.oneOff.size, S.bld.reduce((a, b) => a + b.l, 0), S.monsters.length, S.battles].join(','));
}
const sumLv = S.bld.reduce((a, b) => a + b.l, 0);
const out = { STEPS, BATTLES_PER_DAY, VARIANT, DAYS, made: Object.fromEntries(Object.entries(S.made).map(([k, v]) => [k, Math.round(v)])),
  lost: { wood: S.lost.wood | 0, stone: S.lost.stone | 0 }, spent: S.spent, end: { wood: S.wood | 0, stone: S.stone | 0, gold: S.gold | 0, cap: cap() | 0 },
  builds: S.builds, upgrades: S.upgrades, prodBuildings: S.bld.map(b => b.t + ':' + b.l).join(' '), monsters: S.monsters.length, rates: rates() };
console.log(JSON.stringify(out));
console.table(DAYLOG.map(d => { const { eSum, n, ...r } = d; return r; }));
fs.writeFileSync(__dirname + `/days_${VARIANT}_${PROD_MULT}_${STEPS}_${BATTLES_PER_DAY}.json`, JSON.stringify(DAYLOG));
fs.writeFileSync(__dirname + `/sim_${VARIANT}_${STEPS}_${BATTLES_PER_DAY}.csv`, csv.join('\n'));
