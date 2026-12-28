// First-hour model (2026-12-26). Fight odds/HP loss come from the real
// CombatEngine (table_neu.json / table_alt.json), goal rewards are parsed from
// starter_goals.dart, costs/path rewards are the live rows. The player model,
// action times and the catch chance per bait are ASSUMPTIONS (see below).
//   node sim_stunde1.js <liveDir> [neu|alt] [runs]
const fs = require('fs');
const path = require('path');
const LIVE = process.argv[2];
const NEW = (process.argv[3] || 'neu') === 'neu';
const RUNS = +(process.argv[4] || 1000);
const D = __dirname;
const T = JSON.parse(fs.readFileSync(path.join(D, NEW ? 'table_neu.json' : 'table_alt.json')));
const NODES = JSON.parse(fs.readFileSync(path.join(LIVE, 'path_nodes.json')));
const src = fs.readFileSync(path.join(D, '../../../../lib/features/settlement/services/starter_goals.dart'), 'utf8');

const GOALS = src.split('StarterGoal(').slice(1).map((b) => {
  const id = (b.match(/id: '(\w+)'/) || [])[1];
  if (!id) return null;
  const map = (name) => {
    const m = b.match(new RegExp(name + ': \\{([^}]*)\\}'));
    const out = {};
    if (m) for (const x of m[1].matchAll(/'(\w+)': (\d+)/g)) out[x[1]] = +x[2];
    return out;
  };
  return { id, reward: map('reward'), items: NEW ? map('items') : {} };
}).filter(Boolean);

// ── assumptions ──
const TUTORIAL_MIN = 8; // a human; the scripted run took longer
const CATCH_PER_BAIT = 0.45; // start 5 % + skill up to 60 %
const CATCH_FIGHT_MIN = 2.5, FIGHT_MIN = 2, TAP_MIN = 0.4;

const BUILD = {
  small_wood_camp: [120, 80], small_quarry: [120, 80], fish_shop: [108, 72],
  scout_post: [84, 56], small_house: [84, 56], builder_camp: [144, 96],
  healing_hut: [72, 48], storehouse: [108, 72],
};
const BASE_S = { healing_hut: 120, small_wood_camp: 360, small_quarry: 360, fish_shop: 360, builder_camp: 480, scout_post: 300, small_house: 300, storehouse: 300 };
const CAPS = NEW ? [60, 120, 240, 420] : [60, 240, 648, 1166];
const seconds = (t, L) => (L <= 2 ? Math.min(BASE_S[t], CAPS[L - 1]) : NEW ? Math.min(BASE_S[t] * 1.8 ** (L - 2), CAPS[L - 1]) : BASE_S[t] * 1.8 ** (L - 2));
const cost = (t, L) => BUILD[t].map((c) => Math.round(c * 1.35 ** (L - 1)));
const healFactor = (L) => (NEW ? Math.max(0.06, Math.min(1, (L / 20) ** 2)) : 1);

function run(seed, starter) {
  let s = seed;
  const rnd = () => ((s = (s * 48271) % 2147483647) / 2147483647);
  const P = { wood: 678, stone: 258, gold: 107, fish: NEW ? 18 : 0, lure: 5, steps: 1, potion: 0 };
  const b = [{ t: 'healing_hut', L: 1 }];
  const jobs = [];
  const claimed = new Set();
  let node = 2, xp = 92, hp = 0.22, mons = 2, healUntil = 0, busyUntil = TUTORIAL_MIN;
  let hunts = [], healWait = 0, idle = 0, fightsLost = 0;
  const level = () => { let L = 1, rest = xp; while (rest >= Math.round(6 * L ** 2.5)) { rest -= Math.round(6 * L ** 2.5); L++; } return L; };
  const maxHp = () => 83 + 2.4 * (level() - 1);
  const built = (t) => b.filter((x) => x.t === t && x.L >= 1).length;
  const maxL = (t) => Math.max(0, ...b.filter((x) => !t || x.t === t).map((x) => x.L));
  const add = (o) => {
    for (const [k, v] of Object.entries(o)) {
      if (k === 'catch_lure') P.lure += v;
      else if (k === 'pack_steps_500') P.steps += v;
      else if (k === 'pack_fish_10') P.fish += 10 * v;
      else if (k.startsWith('pack_wood_')) P.wood += +k.split('_')[2] * v;
      else if (k.startsWith('pack_stone_')) P.stone += +k.split('_')[2] * v;
      else if (k.includes('potion')) P.potion += v;
      else if (k in P) P[k] += v;
    }
  };
  const done = {
    build_wood_camp: () => built('small_wood_camp') >= 1, build_stone_camp: () => built('small_quarry') >= 1,
    build_fish_shop: () => built('fish_shop') >= 1, roads_10: () => b.length >= 5, first_worker: () => built('small_wood_camp') >= 1,
    wood_camp_l2: () => maxL('small_wood_camp') >= 2, stone_camp_l2: () => maxL('small_quarry') >= 2,
    fish_shop_l2: () => maxL('fish_shop') >= 2, hospital_l2: () => maxL('healing_hut') >= 2,
    build_builder_camp: () => built('builder_camp') >= 1, win_3: () => node >= 3, build_scout_post: () => built('scout_post') >= 1,
    houses_2: () => built('small_house') >= 2, monsters_3: () => mons >= 3, upgrade_2: () => maxL() >= 2,
    workers_3: () => mons >= 3 && built('small_quarry') >= 1, wood_camp_l3: () => maxL('small_wood_camp') >= 3,
    stone_camp_l3: () => maxL('small_quarry') >= 3, buildings_5: () => b.filter((x) => x.L).length >= 5,
    buildings_8: () => b.filter((x) => x.L).length >= 8, win_8: () => node >= 8, monsters_6: () => mons >= 6,
    upgrade_3: () => maxL() >= 3, upgrade_4: () => maxL() >= 4, level3_x4: () => b.filter((x) => x.L >= 3).length >= 4,
  };
  const unlocked = (t) => t === 'healing_hut' || (node >= 2 && ['small_wood_camp', 'small_quarry', 'fish_shop', 'scout_post'].includes(t)) || (node >= 3 && t === 'small_house') || (node >= 4 && t === 'builder_camp') || (node >= 5 && t === 'storehouse');
  const WANT = ['small_wood_camp', 'small_quarry', 'fish_shop', 'scout_post', 'small_house', 'small_house', 'builder_camp', 'storehouse'];
  const startJob = (now) => {
    const slots = built('builder_camp') ? 3 : 2;
    if (jobs.length >= slots) return false;
    const count = {};
    for (const t of WANT) {
      count[t] = (count[t] || 0) + 1;
      if (b.filter((x) => x.t === t).length >= count[t] || !unlocked(t)) continue;
      const [w, st] = cost(t, 1);
      if (P.wood < w || P.stone < st) continue;
      P.wood -= w; P.stone -= st;
      const nb = { t, L: 0 };
      b.push(nb);
      jobs.push({ nb, end: now + seconds(t, 1) / 60 });
      return true;
    }
    const prio = ['small_wood_camp', 'small_quarry', 'fish_shop', 'healing_hut'];
    const up = b.filter((x) => prio.includes(x.t) && x.L >= 1 && x.L < 4 && !jobs.some((j) => j.nb === x)).sort((a, c) => a.L - c.L || prio.indexOf(a.t) - prio.indexOf(c.t))[0];
    if (!up) return false;
    const [w, st] = cost(up.t, up.L + 1);
    if (P.wood < w || P.stone < st) return false;
    P.wood -= w; P.stone -= st;
    jobs.push({ nb: up, end: now + seconds(up.t, up.L + 1) / 60 });
    return true;
  };

  for (let now = TUTORIAL_MIN; now < 60; now += 0.2) {
    P.wood += (20 * 0.2) / 60; P.stone += (20 * 0.2) / 60;
    for (let i = jobs.length - 1; i >= 0; i--) if (jobs[i].end <= now) { jobs[i].nb.L++; jobs.splice(i, 1); }
    if (healUntil && now >= healUntil) { hp = 1; healUntil = 0; }
    if (healUntil) healWait += 0.2;
    if (now < busyUntil) continue;
    // 1 claim goals (the dialog shows four at a time)
    const g = GOALS.filter((x) => !claimed.has(x.id)).slice(0, 4).find((x) => done[x.id] && done[x.id]());
    if (g) { claimed.add(g.id); add(g.reward); add(g.items); busyUntil = now + TAP_MIN; continue; }
    // 2 build
    if (startJob(now)) { busyUntil = now + TAP_MIN; continue; }
    // 3 heal (needs the fish up front)
    if (hp < 0.65 && !healUntil) {
      const miss = (1 - hp) * maxHp();
      const fish = Math.ceil(miss * 0.35 * healFactor(level()));
      if (P.fish >= fish) { P.fish -= fish; healUntil = now + (miss * 55 * healFactor(level())) / 60; busyUntil = now + TAP_MIN; continue; }
      if (P.potion > 0) { P.potion--; hp = Math.min(1, hp + 40 / maxHp()); busyUntil = now + TAP_MIN; continue; }
    }
    // 4 finished hunt: fight and catch
    if (hunts.length && hunts[0] >= 500 && P.lure > 0) {
      hunts.shift();
      let caught = false;
      while (!caught && P.lure > 0) { P.lure--; caught = rnd() < CATCH_PER_BAIT; }
      if (caught) mons++;
      busyUntil = now + CATCH_FIGHT_MIN; continue;
    }
    // 5 campaign (a player fights before sending the next hunt)
    if (!healUntil && hp >= 0.6 && node < 9) {
      const L = Math.min(14, Math.max(2, level()));
      const r = T.find((x) => x.moves === 'kit' && x.starter === starter && x.node === node + 1 && x.lv === L);
      if (r) {
        if (rnd() < r.win * hp ** 0.5) { node++; xp += r.xp * 1.3; hp = Math.max(0.05, hp - r.hpWin); add((NODES.find((n) => n.node_order === node).rewards || {}).items || {}); }
        else { hp = 0.05; fightsLost++; xp += r.xp * 0.2; }
        busyUntil = now + FIGHT_MIN; continue;
      }
    }
    // 6 send hunts (scout post: two slots), open a step pack
    const cap = 5 + 2 * built('small_house');
    if (built('scout_post') && hunts.length < 2 && mons + hunts.length < Math.min(cap, 10)) { hunts.push(0); busyUntil = now + TAP_MIN; continue; }
    if (hunts.some((h) => h < 500) && P.steps > 0) { P.steps--; hunts = hunts.map((h) => h + 500); busyUntil = now + TAP_MIN; continue; }
    idle += 0.2;
  }
  return { monsters: mons, lv4: b.filter((x) => x.L >= 4).length, lv3: b.filter((x) => x.L >= 3).length, buildings: b.filter((x) => x.L).length, node, starterLv: level(), lost: fightsLost, healWait, idle, fish: P.fish, lure: P.lure, steps: P.steps, wood: P.wood, stone: P.stone };
}

for (const starter of ['infernoclaw', 'tidelord', 'vineguard']) {
  const rs = Array.from({ length: RUNS }, (_, i) => run(i * 977 + 13, starter));
  if (process.env.DIAG) { const n = rs.map((r) => r.node); console.log(starter, 'node share', [2,3,4,5,6,7,8,9].map((k) => k + ':' + Math.round(n.filter((x) => x === k).length / RUNS * 100)).join(' ')); }
  const q = (k, p) => rs.map((r) => r[k]).sort((a, b) => a - b)[Math.floor(p * (RUNS - 1))];
  console.log(starter.padEnd(12), Object.keys(rs[0]).map((k) => `${k} ${Math.round(q(k, 0.5))} (${Math.round(q(k, 0.1))}-${Math.round(q(k, 0.9))})`).join(' | '));
}
