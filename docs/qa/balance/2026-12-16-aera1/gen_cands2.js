// Candidates v2: per node a type-balanced foe set at several level offsets,
// measured as win curves (kit moves) over team level; pick by L50.
const SP = {
  ice: { c: ['snowmote', 'frostpup'], u: ['glacielle'], r: [], e: ['permafrost'] },
  lightning: { c: ['sparkit', 'zappuppy'], u: [], r: ['voltglider'], e: ['thunderwake'] },
  stone: { c: ['pebblet'], u: ['cragmole'], r: [], e: ['monolith'] },
  shadow: { c: ['shadowmouse'], u: ['umbros'], r: ['nightblade'], e: [] },
  light: { c: ['glimmergnaw'], u: [], r: ['prismalynx'], e: [] },
  fire: { c: ['emberkit'], u: ['blazeling'], r: ['cinderhawk'], e: [] },
  water: { c: ['droplet'], u: ['waveshark'], r: ['tidewhisker'], e: ['tidelord'] },
  plant: { c: ['sprout'], u: ['mossgator'], r: ['thornwood'], e: ['vineguard'] },
};
const tiers = (n) => (n <= 7 ? ['c', 'u'] : n <= 11 ? ['u', 'c', 'r'] : n <= 15 ? ['r', 'u'] : ['r', 'e', 'u']);
const pick = (el, n, k) => { const all = tiers(n).flatMap((t) => SP[el][t]); return all.length ? all[k % all.length] : SP[el].c[0]; };
const pairs = [['stone', 'shadow'], ['stone', 'ice'], ['lightning', 'ice'], ['light', 'shadow'], ['fire', 'water'], ['water', 'plant'], ['fire', 'plant']];
const triples = [['fire', 'water', 'plant'], ['stone', 'shadow', 'ice'], ['lightning', 'ice', 'stone'], ['light', 'shadow', 'stone']];
const base = { 5: 7, 6: 8, 7: 9, 8: 9, 9: 10, 10: 10, 11: 11, 12: 11, 13: 12, 14: 12, 15: 12, 16: 11, 17: 12, 18: 12, 19: 12 };
const lv = (n) => (n <= 8 ? [4, 5, 6, 7, 8, 9] : n <= 12 ? [6, 7, 8, 9, 10] : [8, 9, 10]);
const out = {};
for (let n = 5; n <= 19; n++) {
  const party = n > 15 ? 3 : n > 5 ? 2 : 1;
  const sets = party === 3 ? triples : pairs;
  const cands = [];
  sets.forEach((set, si) => {
    for (const d of party === 1 ? [-2, 0] : [-1, 1]) {
      const L = base[n] + d;
      cands.push(set.map((el, i) => `${pick(el, n, n + si + i)}:${Math.max(2, L - (i === set.length - 1 ? 1 : 0))}`).join('+'));
    }
  });
  out[n] = { party, cands: [...new Set(cands)], lvls: lv(n) };
}
console.log(JSON.stringify(out));
