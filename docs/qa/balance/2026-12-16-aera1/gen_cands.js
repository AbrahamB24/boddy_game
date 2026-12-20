// Candidate foe lists per node (type-balanced pairs/triples), for the 'cand' probe.
// node gen_cands.js > cands.json
const pairs = [
  ['stone', 'shadow'], ['stone', 'ice'], ['lightning', 'ice'], ['light', 'shadow'], ['light', 'lightning'],
];
const triples = [['fire', 'water', 'plant'], ['stone', 'shadow', 'ice'], ['lightning', 'ice', 'stone'], ['light', 'shadow', 'stone']];
const SP = {
  ice: { c: ['snowmote', 'frostpup'], u: ['glacielle'], r: [], e: ['permafrost'] },
  lightning: { c: ['sparkit', 'zappuppy'], u: [], r: ['voltglider'], e: ['thunderwake'] },
  stone: { c: ['pebblet'], u: ['cragmole'], r: [], e: ['monolith'] },
  shadow: { c: ['shadowmouse'], u: ['umbros'], r: ['nightblade'], e: [] },
  light: { c: ['glimmergnaw'], u: [], r: ['prismalynx'], e: [] },
  fire: { c: ['emberkit'], u: ['blazeling'], r: ['cinderhawk'], e: [] },
  water: { c: ['droplet'], u: ['waveshark'], r: ['tidewhisker'], e: [] },
  plant: { c: ['sprout'], u: ['mossgator'], r: ['thornwood'], e: [] },
};
// tier by node: commons early, uncommon/rare mid, rare/epic late
const tierFor = (n) => (n <= 7 ? ['c'] : n <= 11 ? ['u', 'c'] : n <= 15 ? ['r', 'u'] : ['r', 'e', 'u']);
const pick = (el, n, k) => { for (const t of tierFor(n)) { const xs = SP[el][t]; if (xs.length) return xs[k % xs.length]; } return SP[el].c[0]; };
const out = {};
const base = { 5: 6, 6: 7, 7: 7, 8: 8, 9: 8, 10: 9, 11: 9, 12: 10, 13: 10, 14: 11, 15: 11, 16: 11, 17: 11, 18: 12, 19: 12 };
for (let n = 5; n <= 19; n++) {
  const party = n > 15 ? 3 : n > 5 ? 2 : 1;
  const cands = [];
  const sets = party === 3 ? triples : pairs;
  sets.forEach((set, si) => {
    for (const d of [-1, 0, 1]) {
      const L = base[n] + d;
      cands.push(set.map((el, i) => `${pick(el, n, n + si)}:${Math.max(2, L - (i === set.length - 1 ? 1 : 0))}`).join('+'));
    }
  });
  if (n === 5) for (const s of ['nightblade:6', 'cragmole:8', 'voltglider:7', 'glacielle:8']) cands.push(s);
  out[n] = { party, cands };
}
console.log(JSON.stringify(out));
