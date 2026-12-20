// Lays out an advanced city on the real island map (water_cells.dart) and writes layout.json.
//   node layout.js
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '../../../..');
const src = fs.readFileSync(path.join(ROOT, 'lib/features/settlement/data/water_cells.dart'), 'utf8');
const body = src.slice(src.indexOf('kWaterRuns = ['), src.indexOf('];'));
const runs = [...body.matchAll(/^\s*\[([^\]]*)\],?$/gm)].map(m => m[1].trim() ? m[1].split(',').map(Number) : []);
const COLS = 200, ROWS = 120;
const water = (x, y) => { if (x < 0 || y < 0 || x >= COLS || y >= ROWS) return true; const r = runs[y]; for (let i = 0; i < r.length; i += 2) if (x >= r[i] && x < r[i + 1]) return true; return false; };

const SIZE = { // footprints (kModelFootprint / defs)
  castle: [10, 10], storehouse: [5, 5], builder_camp: [5, 5], healing_hut: [7, 6], hatchery: [6, 5], gold_vault: [4, 5],
  trading_post: [6, 6], guild_hall: [5, 5], breeding_hut: [5, 5], combat_school: [5, 4], caravanserai: [4, 3],
  thinker_circle: [3, 3], training_grounds: [3, 3], scout_post: [2, 2], butcher_shop: [3, 3], fish_shop: [4, 4],
  small_wood_camp: [4, 4], small_quarry: [4, 4], small_house: [2, 2], large_house: [2, 5], refinery_e2: [4, 4],
};
const occ = new Map(); // key -> 'road' | building index
const key = (x, y) => y * COLS + x;
const roads = new Set(), blds = [];
const free = (x, y, w, h) => { for (let dx = 0; dx < w; dx++) for (let dy = 0; dy < h; dy++) { if (water(x + dx, y + dy) || occ.has(key(x + dx, y + dy))) return false; } return true; };
const place = (type, x, y) => { const [w, h] = SIZE[type]; if (!free(x, y, w, h)) return false; const i = blds.length; blds.push({ type, x, y, w, h }); for (let dx = 0; dx < w; dx++) for (let dy = 0; dy < h; dy++) occ.set(key(x + dx, y + dy), i); return true; };
const road = (x0, y0, x1, y1) => { for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) if (!water(x, y) && !occ.has(key(x, y))) { roads.add(key(x, y)); occ.set(key(x, y), 'road'); } };

place('castle', 27, 17);
// roads
const HY = [36, 14, 25]; // boulevard + north lane (25: east of castle only)
road(32, 27, 32, 36);
road(22, 36, 134, 36);
road(40, 14, 130, 14);
road(40, 25, 130, 25);
const VX = [46, 66, 80, 94, 108, 122];
for (const x of VX) road(x, 14, x, 36);
for (const x of [46, 66, 80, 94]) road(x, 36, x, x === 66 ? 80 : x === 94 ? 40 : 50);   // 66 crosses the ford
road(22, 36, 22, 14);
road(22, 14, 31, 14);
// south bank loop beyond the ford
road(66, 76, 88, 76); road(88, 76, 88, 66);

const q = ['trading_post', 'healing_hut', 'guild_hall', 'storehouse', 'builder_camp', 'hatchery', 'gold_vault', 'breeding_hut',
  'combat_school', 'caravanserai', 'thinker_circle', 'training_grounds', 'scout_post', 'butcher_shop', 'fish_shop', 'storehouse', 'refinery_e2'];
const mix = ['small_house', 'small_house', 'large_house', 'small_house', 'training_grounds', 'small_house', 'large_house', 'thinker_circle', 'small_house', 'butcher_shop', 'small_house', 'large_house', 'storehouse', 'small_house', 'scout_post', 'small_house', 'combat_school', 'large_house', 'small_house', 'caravanserai', 'small_house', 'fish_shop'];
let mi = 0;
const next = () => q.length ? q.shift() : mix[mi++ % mix.length];

// frontage pass: along each road line, both sides
const lines = [];
for (const x of [32, ...VX]) lines.push(['v', x, 14, 36]);
lines.push(['v', 66, 37, 80]); lines.push(['v', 46, 37, 50]); lines.push(['v', 80, 37, 50]); lines.push(['v', 94, 37, 40]);
lines.push(['h', 36, 22, 134], ['h', 14, 22, 130], ['h', 25, 40, 130]);
lines.push(['h', 76, 66, 88]);
for (const [dir, r, a, b] of lines) {
  for (const side of [1, -1]) {
    let t = a;
    let guard = 0;
    while (t < b && guard++ < 400) {
      let type = q.length ? q[0] : mix[mi % mix.length];
      if (!q.length && !['small_house','large_house'].includes(type) && blds.filter(b => b.type === type).length >= 3) type = 'small_house';
      const [w, h] = SIZE[type];
      let ok = false;
      if (dir === 'v') { const x = side > 0 ? r + 1 : r - w; ok = place(type, x, t); if (ok) t += h; }
      else { const y = side > 0 ? r + 1 : r - h; ok = place(type, t, y); if (ok) t += w; }
      if (ok) { if (q.length) q.shift(); else mi++; t += (t * 7 + r) % 4 === 0 ? 2 : (t % 3 === 0 ? 1 : 0); } else t++;
    }
  }
}
// second rank: fill remaining pockets near roads with small houses / large houses
const near = (x, y) => { for (let dx = -7; dx <= 7; dx++) for (let dy = -7; dy <= 7; dy++) if (roads.has(key(x + dx, y + dy))) return true; return false; };
for (let y = 8; y < 90; y += 2) for (let x = 18; x < 140; x += 2) { if ((x * 5 + y * 11) % 7 < 2 && !occ.has(key(x, y)) && near(x, y) && !water(x, y)) { const t = (x * 7 + y * 13) % 5 === 0 ? 'large_house' : 'small_house'; place(t, x, y); } }
// production on the south bank + riverside
place('small_wood_camp', 70, 80); place('small_quarry', 60, 78); place('fish_shop', 84, 68); place('small_house', 90, 72);
// plots (5x5 lattice blocks) touched by anything
const plots = new Set();
const mark = (x, y, w, h) => { for (let bx = Math.floor(x / 5); bx <= Math.floor((x + w - 1) / 5); bx++) for (let by = Math.floor(y / 5); by <= Math.floor((y + h - 1) / 5); by++) plots.add(bx + ',' + by); };
for (const b of blds) mark(b.x, b.y, b.w, b.h);
for (const k of roads) mark(k % COLS, Math.floor(k / COLS), 1, 1);
// plus a margin ring of one block so trees keep a little off
const plus = new Set(plots);
for (const p of plots) { const [bx, by] = p.split(',').map(Number); for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1]]) plus.add((bx + dx) + ',' + (by + dy)); }
fs.writeFileSync(path.join(__dirname, 'layout.json'), JSON.stringify({
  buildings: blds,
  roads: [...roads].map(k => [k % COLS, Math.floor(k / COLS)]),
  plots: [...plus].map(p => p.split(',').map(n => n * 5)),
}));
const count = {}; for (const b of blds) count[b.type] = (count[b.type] || 0) + 1;
console.log(blds.length, 'buildings', roads.size, 'road cells', plus.size, 'plots', JSON.stringify(count));
