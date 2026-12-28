// Era-II build-economy day model (balance-tester 2026-12-25).
// Costs, build seconds and idle rates per level come straight from the code
// (roster.json, dumped by test/zz_bt_probe_era2_test.dart). Path pace is a
// parameter (nodes/day), not a combat sim.
//
// node sim_aera2.js [overridesJSON]
//   { pace: nodes per day (2.5), startLevel: era-I building level at era II (6),
//     target: level every building should reach (17), checkins:[h...],
//     worker: share added on top of idle base by posted monsters (0.3),
//     slots: build slots (3), queue: queue places (2), days: 30,
//     refineries/camps: max wanted counts, frameStart: 0 }
const fs = require('fs');
const path = require('path');
const OVR = process.argv[2] ? JSON.parse(process.argv[2]) : {};
const R = JSON.parse(fs.readFileSync(OVR.roster || path.join(__dirname, 'roster.json'), 'utf8'));

const PACE = OVR.pace ?? 2.5;
const START_L = OVR.startLevel ?? 6;
const TARGET = OVR.target ?? 17; const T1 = OVR.t1 ?? TARGET, T2 = OVR.t2 ?? TARGET;
const tgt = (b) => (ERA1[b.id] && !b.extra ? T1 : T2);
const CHECK = OVR.checkins ?? [8, 12.5, 18, 21.5];
const WORKER = OVR.worker ?? 0.3;
const SLOTS = OVR.slots ?? 3, QUEUE = OVR.queue ?? 2;
const DAYS = OVR.days ?? 30;
const STEP = 0.25; // h
const WOOD_PER = OVR.woodPer ?? 1; // wood per Brick (goods_definitions frame.refinedFrom)
const EXTRA = OVR.extra ?? { small_wood_camp: 6, small_quarry: 3 }; // max counts a smart player builds
const MAXREF = OVR.maxRef ?? 2;

// The settlement at the end of era I (docs/balancing.md §13.4: Aktiv, Tag 7,
// most buildings L5–L7). Count per type.
const ERA1 = OVR.era1 ?? {
  small_wood_camp: 2, small_quarry: 2, fish_shop: 1, healing_hut: 1, scout_post: 1,
  builder_camp: 1, storehouse: 2, gold_vault: 1, small_house: 4, large_house: 1,
  hatchery: 1, breeding_hut: 1,
};
// What a full era-II settlement wants (phase1_5 §5: ~2 more producers per era).
const ERA2 = OVR.era2 ?? {
  clay_camp_e2: 2, refinery_e2: OVR.maxRef ?? 2, clay_works_e2: 1, pen_a_e2: 2, pen_b_e2: 1,
  trading_post: 1, workshop: 1, training_grounds: 1,
};
const unlockNode = (id) => (R[id].unlock > 0 ? R[id].unlock : 20); // un-gated era-II = at the boss

function storeRoom(L) { // Storehouse per building, docs/balancing.md §14.2 table
  if (L <= 0) return 0;
  if (L <= 10) return 500 * Math.pow(1.25, L - 1);
  return 3725 * Math.pow(5567 / 3725, (L - 10) / 10);
}

function run() {
  const bld = [];
  for (const [id, n] of Object.entries(ERA1)) for (let i = 0; i < n; i++) bld.push({ id, L: START_L, busy: false });
  const res = { wood: OVR.startWood ?? 1500, stone: OVR.startStone ?? 1200, clay: 0, frame: OVR.frameStart ?? 0 };
  const log = { idleSlotH: 0, capH: { wood: 0, stone: 0, clay: 0, frame: 0 }, frameStarvedH: 0, woodToFrame: 0 };
  const queue = []; // {b, L, left}
  const running = [];
  const cap = () => {
    const st = bld.filter((b) => b.id === 'storehouse').reduce((s, b) => s + storeRoom(b.L), 0);
    return 500 + st;
  };
  const rates = () => {
    const r = { wood: 20, stone: 20, clay: 0, frameMax: 0 };
    for (const b of bld) {
      if (b.L <= 0) continue;
      const p = R[b.id].lv[Math.min(20, b.L) - 1].p;
      for (const [k, v] of Object.entries(p)) {
        const x = v * (1 + WORKER);
        if (k === 'frame') r.frameMax += x; else r[k] = (r[k] || 0) + x;
      }
    }
    return r;
  };
  const cost = (b, L) => R[b.id].lv[L - 1].c;
  const secs = (b, L) => R[b.id].lv[L - 1].s * (OVR.timeMult ?? 1);
  const afford = (c) => Object.entries(c).every(([k, v]) => (res[k] || 0) >= v);
  const pay = (c) => { for (const [k, v] of Object.entries(c)) res[k] -= v; };
  let nodes = 20, doneDay = null, era1Done = null, era2Built = null;
  const want = () => {
    const out = [];
    for (const b of bld) if (!b.busy && b.L < tgt(b)) out.push({ b, L: b.L + 1 });
    for (const [id, n] of Object.entries(ERA2)) {
      if (nodes < unlockNode(id)) continue;
      const have = bld.filter((x) => x.id === id).length;
      if (have < n) out.push({ b: { id, L: 0, busy: false, fresh: true }, L: 1 });
    }
    for (const [id, n] of Object.entries(EXTRA)) {
      const have = bld.filter((x) => x.id === id).length;
      if (have < n) out.push({ b: { id, L: 0, busy: false, fresh: true, extra: true }, L: 1 });
    }
    return out;
  };
  const score = (w, r) => { // hours of production the step costs; producers first
    const c = cost(w.b, w.L);
    let h = 0;
    for (const [k, v] of Object.entries(c)) {
      const rate = k === 'frame' ? Math.max(1, r.frameMax) : Math.max(1, r[k] || 1);
      h = Math.max(h, v / rate);
    }
    const prod = Object.keys(R[w.b.id].lv[0].p).length > 0 || w.b.id === 'storehouse';
    const woodShort = r.frameMax * WOOD_PER > r.wood * 0.8;
    const boost = w.b.id === 'small_wood_camp' && woodShort ? 0.2 : w.b.extra ? 3 : 1;
    return h * (prod ? 0.6 : 1) * (w.b.fresh ? 0.5 : 1) * boost;
  };
  for (let t = 0; t < DAYS * 24; t += STEP) {
    const day = Math.floor(t / 24), hod = t % 24;
    nodes = Math.min(38, 20 + Math.floor(t / 24 * PACE));
    // production
    const r = rates();
    const C = cap();
    log.woodMade = (log.woodMade||0) + r.wood*STEP;
    for (const k of ['wood', 'stone', 'clay']) {
      res[k] += (r[k] || 0) * STEP;
    }
    const f = Math.min(r.frameMax * STEP, res.clay, res.wood / WOOD_PER);
    if (f < r.frameMax * STEP * 0.99 && r.frameMax > 0) log.frameStarvedH += STEP;
    res.clay -= f; res.wood -= f * WOOD_PER; res.frame += f; log.woodToFrame += f * WOOD_PER;
    for (const k of ['wood', 'stone', 'clay', 'frame']) if (res[k] >= C) { res[k] = C; log.capH[k] += STEP; }
    // builds
    for (const j of running) j.left -= STEP * 3600;
    for (let i = running.length - 1; i >= 0; i--) {
      if (running[i].left <= 0) { const j = running[i]; j.b.L = j.L; j.b.busy = false; running.splice(i, 1); }
    }
    while (running.length < SLOTS && queue.length) { const j = queue.shift(); running.push(j); }
    // check-in: plan
    if (CHECK.some((c) => Math.abs(c - hod) < STEP / 2)) {
      let guard = 0;
      while (running.length + queue.length < SLOTS + QUEUE && guard++ < 30) {
        const opts = want().filter((w) => afford(cost(w.b, w.L)));
        if (!opts.length) break;
        opts.sort((a, b) => score(a, r) - score(b, r));
        const w = opts[0];
        pay(cost(w.b, w.L)); const cw=cost(w.b,w.L).wood||0; if (ERA1[w.b.id] && !w.b.extra) log.woodEra1=(log.woodEra1||0)+cw; else if (w.b.extra) log.woodExtra=(log.woodExtra||0)+cw; else log.woodEra2=(log.woodEra2||0)+cw;
        if (w.b.fresh) { delete w.b.fresh; bld.push(w.b); }
        w.b.busy = true;
        const job = { b: w.b, L: w.L, left: secs(w.b, w.L) };
        if (running.length < SLOTS) running.push(job); else queue.push(job);
      }
      if (running.length < SLOTS) log.idleSlotH += 0; // counted below
    }
    if (running.length < SLOTS) log.idleSlotH += STEP * (SLOTS - running.length) / SLOTS;
    const e2types = Object.keys(ERA2);
    if (!era2Built && e2types.every((id) => bld.filter((x) => x.id === id).length >= ERA2[id])) era2Built = t / 24;
    if (!doneDay && nodes >= 38 && bld.filter((b) => !b.extra).every((b) => b.L >= tgt(b)) && era2Built) doneDay = t / 24;
    if (!era1Done && bld.filter((b) => ERA1[b.id]).every((b) => b.L >= 10)) era1Done = t / 24;
    if (OVR.trace && hod === 22) {
      const lv = bld.map((b) => b.L);
      console.log(`d${day + 1} nodes ${nodes} wood ${res.wood | 0} stone ${res.stone | 0} clay ${res.clay | 0} frame ${res.frame | 0} | rates w ${r.wood.toFixed(0)} s ${r.stone.toFixed(0)} clay ${r.clay.toFixed(0)} frameMax ${r.frameMax.toFixed(0)} | bld ${bld.length} Lmin ${Math.min(...lv)} Lavg ${(lv.reduce((a, b) => a + b, 0) / lv.length).toFixed(1)} cap ${C | 0}`);
    }
  }
  return { doneDay, era2Built, era1L10: era1Done, ...log, buildings: bld.length, levels: bld.map((b) => `${b.id}:${b.L}`).join(' ') };
}

const out = run();
console.log(JSON.stringify(out, (k, v) => (typeof v === 'number' ? +v.toFixed(2) : v), 1));
