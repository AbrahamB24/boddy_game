// Era-I build-economy simulation, model 2 (2026-11-28b): IDLE BASE RATE +
// worker bonus, build slots, build-time ladder, play styles.
//
// Usage: node sim2.js <model> <style> [seed] [days]
//   model: before | live | after | <json overrides>   (see MODELS)
//   style: active | passive | pause | skip
// Prints one JSON summary line; writes days_<model>_<style>_<seed>.json.
const fs = require('fs');
const MODEL_ARG = process.argv[2] || 'after';
const STYLE = process.argv[3] || 'active';
const SEED = +(process.argv[4] || 1);
const DAYS = +(process.argv[5] || 10);
let rs = SEED * 7919; const rnd = () => ((rs = (rs * 1103515245 + 12345) % 2147483648) / 2147483648);

// ── models ──
// before = code state after the 2026-11-28 pass (mult 0.5, no idle base,
//          everything energy-gated, live cost/time factors)
// live   = what the live DB runs today (mult 2 — balance_aufbau SQL not applied)
// after  = proposed curves
const MODELS = {
  before: { mult: 0.5, idlePts: 0, idleGrowth: 1, baseGated: true, cf: null, tf: null,
            builderSlotLv: 3, skipPerHour: 600, skipExp: 1, expSlotsBase: 1, scoutSlotLv: 3 },
  live:   { mult: 2, idlePts: 0, idleGrowth: 1, baseGated: true, cf: null, tf: null,
            builderSlotLv: 3, skipPerHour: 600, skipExp: 1, expSlotsBase: 1, scoutSlotLv: 3 },
  after:  { mult: 0.2, idlePts: 20, idleGrowth: 1.3, baseGated: false, cf: 1.5, tf: 2.0, queue: 1,
            builderSlotLv: 1, skipPerHour: 216, skipExp: 0.75, expSlotsBase: 1, scoutL1: 2, scoutSlotLv: 3 },
};
const M = MODELS[MODEL_ARG] ? { ...MODELS[MODEL_ARG] } : { ...MODELS.after, ...JSON.parse(MODEL_ARG) };
const STY = {
  active:  { steps: 6000, checkins: [8, 12.5, 18, 21.5], share: [0.15, 0.3, 0.35, 0.2], battlesPerDay: 3, catchesPerCi: 1.5, tasksGold: 72, skip: false, pause: [], session: 6 },
  passive: { steps: 2000, checkins: [8, 20], share: [0.5, 0.5], battlesPerDay: 2, catchesPerCi: 1, tasksGold: 45, skip: false, pause: [], session: 8 },
  pause:   { steps: 6000, checkins: [8, 12.5, 18, 21.5], share: [0.15, 0.3, 0.35, 0.2], battlesPerDay: 3, catchesPerCi: 1.5, tasksGold: 72, skip: false, pause: [3, 4], session: 6 },
  steps3000: { steps: 3000, checkins: [8, 12.5, 18, 21.5], share: [0.15, 0.3, 0.35, 0.2], battlesPerDay: 3, catchesPerCi: 1.5, tasksGold: 72, skip: false, pause: [], session: 6 },
  skip:    { steps: 6000, checkins: [8, 12.5, 18, 21.5], share: [0.15, 0.3, 0.35, 0.2], battlesPerDay: 3, catchesPerCi: 1.5, tasksGold: 72, skip: true, pause: [], session: 6 },
}[STYLE];

// ── live roster (building_defs, read 2026-11-28): era-I band cost, L1 minutes, live factors ──
const R = {
  small_wood_camp: { c: { wood: 120, stone: 80 }, min: 6, cf: 1.3, tf: 1.55, res: 'wood', seats: 1, seatStep: 1, unlock: 2 },
  small_quarry:    { c: { wood: 120, stone: 80 }, min: 6, cf: 1.3, tf: 1.55, res: 'stone', seats: 1, seatStep: 1, unlock: 2 },
  large_wood_camp: { c: { wood: 192, stone: 128 }, min: 10, cf: 1.3, tf: 1.3, res: 'wood', seats: 2, seatStep: 2, unlock: 6 },
  large_quarry:    { c: { wood: 192, stone: 128 }, min: 10, cf: 1.3, tf: 1.55, res: 'stone', seats: 2, seatStep: 2, unlock: 7 },
  small_house:     { c: { wood: 84, stone: 56 }, min: 5, cf: 1.3, tf: 1.55, housing: 2, unlock: 3 },
  storehouse:      { c: { wood: 108, stone: 72 }, min: 5, cf: 1.3, tf: 1.3, store: 500, unlock: 5 },
  healing_hut:     { c: { wood: 72, stone: 48 }, min: 2, cf: 1.3, tf: 1.55, unlock: 1, cap: 3 },
  thinker_circle:  { c: { wood: 202, stone: 134 }, min: 9.6, cf: 1.3, tf: 1.3, unlock: 1, cap: 3 },
  fish_shop:       { c: { wood: 108, stone: 72 }, min: 6, cf: 1.3, tf: 1.55, unlock: 2, cap: 3, fish: true },
  builder_camp:    { c: { wood: 144, stone: 96 }, min: 8, cf: 1.3, tf: 1.55, unlock: 4, cap: 3 },
  gold_vault:      { c: { wood: 84, stone: 56 }, min: 5, cf: 1.3, tf: 1.3, unlock: 5, cap: 3 },
  scout_post:      { c: { stone: 78 }, min: 6, cf: 1.3, tf: 1.3, unlock: 8, cap: 3 },
  hatchery:        { c: { wood: 108, stone: 72 }, min: 5, cf: 1.3, tf: 1.55, unlock: 14, cap: 3 },
  breeding_hut:    { c: { wood: 108, stone: 72 }, min: 5, cf: 1.3, tf: 1.55, unlock: 14, cap: 3 },
};
// THE "full era-I settlement" (same definition as the 2026-11-28 run)
const TARGET = [
  ['healing_hut', 1, 3], ['thinker_circle', 1, 3], ['fish_shop', 1, 3], ['builder_camp', 1, 3],
  ['gold_vault', 1, 3], ['scout_post', 1, 3], ['hatchery', 1, 3], ['breeding_hut', 1, 3],
  ['small_wood_camp', 2, 5], ['small_quarry', 2, 5], ['large_wood_camp', 1, 3], ['large_quarry', 1, 3],
  ['small_house', 6, 1], ['storehouse', 2, 3],
];
const cfOf = (d) => M.cf ?? d.cf, tfOf = (d) => M.tf ?? d.tf;
const costAt = (t, L) => Object.fromEntries(Object.entries(R[t].c).map(([k, v]) => [k, Math.round(v * Math.pow(cfOf(R[t]), L - 1))]));
const hoursAt = (t, L) => R[t].min / 60 * Math.pow(tfOf(R[t]), L - 1);
const totalTargetCost = () => { const s = { wood: 0, stone: 0, h: 0 }; for (const [t, n, L] of TARGET) for (let l = 1; l <= L; l++) { const c = costAt(t, l); s.wood += n * (c.wood || 0); s.stone += n * (c.stone || 0); s.h += n * hoursAt(t, l); } return s; };

// ── idle base: points per L1 seat × post mult × growth^(L-1), scaled by trade value ──
const VALUE = { wood: 0.1, stone: 0.1, fish: 0.35 };
const idleBase = (t, L) => { const d = R[t]; if (!d.res && !d.fish || !M.idlePts) return 0; const res = d.res || 'fish';
  return M.idlePts * (d.fish ? 0.5 : M.mult) * (d.seats || 1) * Math.pow(M.idleGrowth, L - 1) * (0.1 / VALUE[res]); };
// NOTE fish-shop post mult is 0.5 and unchanged by M.mult

// ── monsters ──
const POOL = fs.readFileSync(__dirname + '/pool.jsonl', 'utf8').trim().split('\n').map(JSON.parse);
const st = (m, k) => Math.max(1, (+m[k] || 10) + (+m[k + 's'] || 0.3) * (m.lvl - 1));
const newMonster = (lvl) => ({ ...POOL[Math.floor(rnd() * POOL.length)], lvl });
const SPOT = { wood: { cap: 1200, regen: 120 }, stone: { cap: 1000, regen: 100 } };

const S = { wood: 750, stone: 300, gold: 20, fish: 20, energy: 100, battles: 1, monsters: [newMonster(4)],
  bld: [{ t: 'healing_hut', l: 1, busyUntil: 0, workers: [] }], trips: [], spot: { wood: 1200, stone: 1000 },
  made: { pW: 0, pS: 0, baseW: 0, baseS: 0, tripW: 0, tripS: 0, packW: 0, packS: 0, fishBase: 0 }, lost: 0, goldSkip: 0, skipH: 0,
  fullDay: null, affordDay: null };
const PACK = { 5: [50, 30], 6: [60, 40], 7: [70, 50], 8: [80, 50], 9: [90, 60], 10: [90, 70], 11: [100, 70], 12: [100, 80], 13: [100, 90], 14: [100, 90], 15: [100, 90], 16: [200, 100], 17: [200, 100], 18: [200, 100], 19: [200, 100], 20: [200, 100] };
const has = (t) => S.bld.filter(b => b.t === t);
const lvOf = (t) => Math.max(0, ...has(t).map(b => b.l));
const done = (b) => b.busyUntil <= S.t;
const housing = () => 5 + has('small_house').filter(done).length * 2;
const cap = () => 500 + has('storehouse').reduce((a, b) => a + (b.l > 1 || done(b) ? 500 * Math.pow(1.25, (done(b) ? b.l : b.l - 1) - 1) : 0), 0);
const bcL = () => Math.max(0, ...has('builder_camp').map(b => done(b) ? b.l : b.l - 1));
const buildSlots = () => 1 + (bcL() >= M.builderSlotLv ? 1 : 0) + (M.builderSlot2Lv && bcL() >= M.builderSlot2Lv ? 1 : 0);
const expSlots = () => M.expSlotsBase + (has('scout_post').some(done) ? (M.scoutL1 || 1) : 0) + (has('scout_post').some(b => (done(b) ? b.l : b.l - 1) >= M.scoutSlotLv) ? 1 : 0);
const busySites = () => S.bld.filter(b => !done(b) && !b.queued).length;
const queued = () => S.bld.filter(b => b.queued).length;
const seatsOf = (b) => (R[b.t].seats || 0) + (R[b.t].seatStep || 0) * (b.l - 1);
const afford = (c) => Object.entries(c).every(([k, v]) => S[k] >= v);
const pay = (c) => { for (const [k, v] of Object.entries(c)) S[k] -= v; };
function rates() {
  let bw = M.castle ?? 20, bs = M.castle ?? 20, ww = 0, ws = 0, fish = 0; // castle 20/20 belongs to the base
  for (const b of S.bld) { const d = R[b.t]; if (!(d.res || d.fish)) continue;
    const L = done(b) ? b.l : b.l - 1; if (L < 1) continue; // under upgrade: old level? game: 0 while upgrading
    if (!done(b)) continue; // game: a building mid-upgrade makes nothing
    const base = idleBase(b.t, L); if (d.res === 'wood') bw += base; else if (d.res === 'stone') bs += base; else fish += base;
    for (const m of b.workers) { if (m.ko) continue; const v = st(m, 'p') * (d.fish ? 0.5 : M.mult) * Math.pow(1.05, L - 1); if (d.res === 'wood') ww += v; else if (d.res === 'stone') ws += v; else fish += 0; }
  }
  return { bw, bs, ww, ws, fish };
}
const skipPrice = (h) => Math.max(1, Math.ceil(M.skipPerHour * Math.pow(h, M.skipExp)));

const DAYLOG = []; const newDay = () => ({ fullH: 0, pW: 0, pS: 0, tW: 0, tS: 0, kW: 0, kS: 0, lost: 0, builds: 0, ups: 0, waitRes: 0, waitSlot: 0, idleSlotH: 0, ci: 0, eSum: 0, n: 0, spentW: 0, spentS: 0 });
let D = newDay();

function targetState() {
  for (const [t, n, L] of TARGET) { const bs = has(t); if (bs.length < n) return false; if (bs.filter(b => b.l >= L && done(b)).length < n) return false; }
  return true;
}
// Next wanted action toward the target (priority order). Returns [kind, t, b?] list.
function wanted() {
  const out = [];
  const r = rates(); const needStone = (r.bs + r.ws) * 1.0 < (r.bw + r.ww) * 0.75 || S.stone < S.wood * 0.5;
  if (S.monsters.length >= housing() && has('small_house').length < 6 && S.battles >= R.small_house.unlock) out.push(['new', 'small_house']);
  const full = Math.max(S.wood, S.stone) > 0.85 * cap();
  if (full && S.battles >= R.storehouse.unlock) { if (has('storehouse').length < 2) out.push(['new', 'storehouse']); else { const sh = has('storehouse').filter(done).sort((a, b) => a.l - b.l)[0]; if (sh && sh.l < 3) out.push(['up', 'storehouse', sh]); } }
  const prodOrder = needStone ? ['small_quarry', 'large_quarry', 'small_wood_camp', 'large_wood_camp'] : ['small_wood_camp', 'large_wood_camp', 'small_quarry', 'large_quarry'];
  for (const t of prodOrder) { const [, n, L] = TARGET.find(x => x[0] === t); if (S.battles < R[t].unlock) continue;
    if (has(t).length < n) out.push(['new', t]);
    const b = has(t).filter(done).filter(b => b.l < L).sort((a, b) => a.l - b.l)[0]; if (b) out.push(['up', t, b]); }
  for (const [t, , L] of TARGET) { if (!R[t].cap || S.battles < R[t].unlock) continue;
    if (!has(t).length) out.push(['new', t]); else { const b = has(t)[0]; if (done(b) && b.l < L) out.push(['up', t, b]); } }
  for (const t of ['small_house', 'storehouse']) { const [, n, L] = TARGET.find(x => x[0] === t); if (S.battles < R[t].unlock) continue;
    if (has(t).length < n && t === 'small_house') out.push(['new', t]);
    if (t === 'storehouse') { if (has(t).length < n) out.push(['new', t]); const b = has(t).filter(done).filter(b => b.l < L)[0]; if (b) out.push(['up', t, b]); } }
  return out;
}
function startBuild(kind, t, b) {
  if (kind === 'new') { const c = costAt(t, 1); pay(c); D.spentW += c.wood || 0; D.spentS += c.stone || 0; S.bld.push({ t, l: 1, busyUntil: S.t + hoursAt(t, 1), workers: [] }); D.builds++; }
  else { const c = costAt(t, b.l + 1); pay(c); D.spentW += c.wood || 0; D.spentS += c.stone || 0; b.l++; b.busyUntil = S.t + hoursAt(t, b.l); D.ups++; }
}
function checkIn(nextCi) {
  D.ci++;
  // battles (path)
  S.bacc = (S.bacc || 0) + STY.battlesPerDay / STY.checkins.length;
  while (S.bacc >= 1 && S.battles < 20) { S.bacc--; S.battles++; const p = PACK[S.battles]; if (p) { S.wood += p[0]; S.stone += p[1]; D.kW += p[0]; D.kS += p[1]; S.made.packW += p[0]; S.made.packS += p[1]; } S.gold += 25 + (S.battles === 20 ? 60 : 0); }
  let c = STY.catchesPerCi; S.cacc = (S.cacc || 0) + c; while (S.cacc >= 1 && S.monsters.length < housing()) { S.monsters.push(newMonster(Math.max(3, 3 + S.battles / 2))); S.cacc--; }
  S.monsters.forEach(m => m.lvl = Math.max(m.lvl, 3 + S.battles * 0.6));
  // return trips
  for (const tr of S.trips.filter(tr => tr.end <= S.t)) { const got = Math.min(tr.amt, Math.max(0, cap() - S[tr.r])); S.lost += tr.amt - got; D.lost += tr.amt - got; tr.amt = got; S[tr.r] += tr.amt; if (tr.r === 'wood') { S.made.tripW += tr.amt; D.tW += tr.amt; } else { S.made.tripS += tr.amt; D.tS += tr.amt; } tr.g.forEach(m => m.onTrip = false); }
  S.trips = S.trips.filter(tr => tr.end > S.t);
  // build — the player stays STY.session minutes, so a site that finishes
  // inside the session can be followed by the next one right away
  const t0 = S.t; let startedAny = false, waitedSlot = false, waitedRes = false;
  for (let sm = 0; sm <= STY.session; sm += 0.5) {
    S.t = t0 + sm / 60; let guard = 0;
    while (guard++ < 30) {
      const w = wanted(); if (!w.length) break;
      const toQueue = busySites() >= buildSlots();
      if (toQueue && queued() >= (M.queue || 0)) { waitedSlot = true; break; }
      const cOf = ([k, t, b]) => k === 'new' ? costAt(t, 1) : costAt(t, b.l + 1); const tot = (x) => Object.values(cOf(x)).reduce((a, v) => a + v, 0);
      // urgent first (builder camp, housing, a full store), then the CHEAPEST wanted step
      const urgent = w.filter(([k, t, b]) => (t === 'builder_camp' && (k === 'new' || b.l < M.builderSlotLv)) || (k === 'new' && ( t === 'small_house' && S.monsters.length >= housing())) || (t === 'storehouse' && Math.max(S.wood, S.stone) > 0.85 * cap()));
      const rest = w.filter(x => !urgent.includes(x)).sort((a, b) => tot(a) - tot(b));
      if (w.some(([k, t]) => k === 'new' && t === 'builder_camp') && !has('builder_camp').length && !afford(costAt('builder_camp', 1)) && busySites() === 0) { waitedRes = true; break; }
      const pick = [...urgent, ...rest].find(x => afford(cOf(x)));
      if (!pick) { waitedRes = true; break; }
      startBuild(...pick); startedAny = true; if (toQueue) { const nb = pick[0] === 'new' ? S.bld[S.bld.length - 1] : pick[2]; nb.queued = true; nb.qh = nb.busyUntil - S.t; nb.busyUntil = Infinity; }
    }
  }
  S.t = t0;
  if (!startedAny) { if (waitedSlot) D.waitSlot++; else if (waitedRes) D.waitRes++; }
  // gold skip (style skip): finish a site whose remaining time runs past the next check-in, if gold allows
  if (STY.skip) for (const b of S.bld.filter(b => !done(b))) { const remH = b.busyUntil - S.t; const pr = skipPrice(remH);
    if (remH > 0.25 && S.gold >= pr && pr <= S.gold * 0.6) { S.gold -= pr; S.goldSkip += pr; S.skipH += remH; b.busyUntil = S.t; } }
  // post workers / trips
  // the trip crews: the 3 best gatherers per expedition slot stay OFF the posts
  const reserve = new Set(S.monsters.filter(m => !m.onTrip || true).sort((a, b) => st(b, 'g') - st(a, 'g')).slice(0, 3 * expSlots()));
  for (const m of S.monsters) if (m.post && reserve.has(m) && S.monsters.length > 1) { m.post.workers = m.post.workers.filter(x => x !== m); m.post = null; }
  const free = () => S.monsters.filter(m => !m.post && !m.onTrip);
  while (S.trips.length < expSlots()) { const g = free().sort((a, b) => st(b, 'g') - st(a, 'g')).slice(0, 3); if (!g.length) break;
    const r = (!has('small_quarry').length && !has('large_quarry').length) ? 'wood' : (S.stone + 1) / (S.wood + 1) < 0.8 ? 'stone' : 'wood';
    const rate = g.reduce((a, m) => a + st(m, 'g'), 0) * 3600 / 3000; const amt = Math.min(g.reduce((a, m) => a + st(m, 'c'), 0) * 20, S.spot[r]);
    if (amt < 10) break; S.spot[r] -= amt; g.forEach(m => m.onTrip = true); S.trips.push({ r, amt, g, end: S.t + amt / rate + 300 / 3600 }); }
  for (const m of free().filter(m => !reserve.has(m) || S.monsters.length === 1).sort((a, b) => st(b, 'p') - st(a, 'p'))) { const b = S.bld.find(b => (R[b.t].res) && b.workers.length < seatsOf(b)); if (!b) break; m.post = b; b.workers.push(m); }
}
S.t = 8;
for (let h = 8; h < 8 + DAYS * 24; h += 0.25) {
  S.t = h; const day = Math.floor((h - 8) / 24) + 1, hod = h % 24;
  const paused = STY.pause.includes(day);
  const ci = STY.checkins.findIndex(c => Math.abs(c - hod) < 0.01);
  if (ci >= 0 && !paused) {
    let steps = STY.steps * STY.share[ci], p = S.energy;
    if (p < 100) { const use = Math.min(steps, (100 - p) * 50); p += use / 50; steps -= use; }
    if (steps > 0 && p < 125) p = Math.min(125, p + steps * 0.005);
    S.energy = p; checkIn();
  }
  while (queued() && busySites() < buildSlots()) { const q = S.bld.find(b => b.queued); q.queued = false; q.busyUntil = S.t + q.qh; }
  // idle build-slot hours (a slot free while the target is unfinished)
  if (!S.fullDay) D.idleSlotH += Math.max(0, buildSlots() - busySites()) * 0.25;
  const em = Math.max(0, S.energy / 100); const r = rates(); const c = cap();
  const bg = M.baseGated ? em : 1;
  if (Math.max(S.wood, S.stone) >= c - 1) D.fullH += 0.25;
  for (const [k, base, wk] of [['wood', r.bw, r.ww], ['stone', r.bs, r.ws]]) {
    const add = (base * bg + wk * em) * 0.25; const room = Math.max(0, c - S[k]); const got = Math.min(add, room);
    S[k] += got; D.lost += add - got; S.lost += add - got; D[k === 'wood' ? 'pW' : 'pS'] += add; S.made[k === 'wood' ? 'pW' : 'pS'] += add;
    S.made[k === 'wood' ? 'baseW' : 'baseS'] += base * bg * 0.25;
  }
  S.fish = Math.min(500, S.fish + r.fish * 0.25); S.made.fishBase += r.fish * 0.25;
  D.eSum += S.energy; D.n++; S.energy = Math.max(0, S.energy - 100 / 24 * 0.25);
  for (const k of ['wood', 'stone']) S.spot[k] = Math.min(SPOT[k].cap, S.spot[k] + SPOT[k].regen * 0.25);
  S.gold += (1 + 0.25 * has('small_house').filter(done).length) * 0.25 * (M.baseGated ? em : 1);
  if (Math.abs(hod - 21.5) < 0.01 && !paused) S.gold += STY.tasksGold;
  { const tc = totalTargetCost(); if (!S.affordDay && S.made.pW + S.made.tripW + S.made.packW + 750 >= tc.wood && S.made.pS + S.made.tripS + S.made.packS + 300 >= tc.stone) S.affordDay = +((h - 8) / 24 + 1).toFixed(2); }
  if (!S.fullDay && targetState()) S.fullDay = +((h - 8) / 24 + 1).toFixed(2);
  if (Math.abs(hod - 7.75) < 0.01 && process.env.DBG) { const miss=[]; for (const [t,n,L] of TARGET){const bs=has(t); const ok=bs.filter(b=>b.l>=L&&done(b)).length; if(ok<n) miss.push(t+':'+bs.map(b=>b.l+(done(b)?'':'*')).join('/')+'<'+L);} console.log('day',day,'slots',buildSlots(),'busy',busySites(),'W',S.wood|0,'S',S.stone|0,'cap',cap()|0,'mons',S.monsters.length,'hous',housing(),'miss',miss.join(' ')); }
  if (Math.abs(hod - 7.75) < 0.01) {
    const rr = rates();
    DAYLOG.push({ day, ...Object.fromEntries(Object.entries(D).map(([k, v]) => [k, Math.round(v)])), energyAvg: Math.round(D.eSum / D.n),
      stockW: S.wood | 0, stockS: S.stone | 0, gold: S.gold | 0, fish: S.fish | 0, cap: cap() | 0, rateW: Math.round(rr.bw * (M.baseGated ? em : 1) + rr.ww * em), rateS: Math.round(rr.bs * (M.baseGated ? em : 1) + rr.ws * em),
      baseW: Math.round(rr.bw), workW: Math.round(rr.ww), fillH: +(cap() / Math.max(1, (rr.bw + rr.ww * em))).toFixed(1),
      bld: S.bld.length, lv: S.bld.reduce((a, b) => a + b.l, 0), mons: S.monsters.length, battles: S.battles, slots: buildSlots() });
    D = newDay();
  }
}
const WIN = Math.max(1, Math.min(7, Math.floor(S.fullDay || DAYS))); const W = DAYLOG.slice(0, WIN);
const passive = W.reduce((a, d) => a + d.pW + d.pS, 0), trips = W.reduce((a, d) => a + d.tW + d.tS, 0), packs = W.reduce((a, d) => a + d.kW + d.kS, 0); S.lost = W.reduce((a, d) => a + d.lost, 0); const DAYSW = WIN;
const idleDays = DAYLOG.filter(d => d.day <= (S.fullDay || DAYS) && d.builds + d.ups === 0 && !STY.pause.includes(d.day)).length;
const out = { model: MODEL_ARG, style: STYLE, seed: SEED, fullDay: S.fullDay, affordDay: S.affordDay, target: totalTargetCost(),
  passiveShareTrips: +(passive / (passive + trips)).toFixed(2), passiveShareAll: +(passive / (passive + trips + packs)).toFixed(2),
  passivePerDay: Math.round(passive / DAYSW), fullHperDay: +(W.reduce((a, d) => a + d.fullH, 0) / DAYSW).toFixed(1), lostShare: +(S.lost / (passive + trips + packs)).toFixed(2), tripsPerDay: Math.round(trips / DAYSW), lostPerDay: Math.round(S.lost / DAYSW),
  idleDays, goldEnd: S.gold | 0, goldSkip: S.goldSkip, skipH: +S.skipH.toFixed(1), fishBasePerDay: Math.round(S.made.fishBase / DAYS) };
console.log(JSON.stringify(out));
if (process.env.TABLE) console.table(DAYLOG.map(({ eSum, n, ...r }) => r));
fs.writeFileSync(__dirname + `/days_${MODELS[MODEL_ARG] ? MODEL_ARG : 'custom'}_${STYLE}_${SEED}.json`, JSON.stringify({ out, days: DAYLOG }));
