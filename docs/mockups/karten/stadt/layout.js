// A PLANNED city on the real island map: street grid, districts, tidy rows.
//   node layout.js   (then layout_data.js is rewritten too)
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '../../../..');
const src = fs.readFileSync(path.join(ROOT, 'lib/features/settlement/data/water_cells.dart'), 'utf8');
const body = src.slice(src.indexOf('kWaterRuns = ['), src.indexOf('];'));
const runs = [...body.matchAll(/^\s*\[([^\]]*)\],?$/gm)].map(m => m[1].trim() ? m[1].split(',').map(Number) : []);
const COLS = 200, ROWS = 120;
const water = (x, y) => { if (x < 0 || y < 0 || x >= COLS || y >= ROWS) return true; const r = runs[y]; for (let i = 0; i < r.length; i += 2) if (x >= r[i] && x < r[i + 1]) return true; return false; };
const SIZE = {
  castle: [10, 10], storehouse: [5, 5], builder_camp: [5, 5], healing_hut: [7, 6], hatchery: [6, 5], gold_vault: [4, 5],
  trading_post: [6, 6], guild_hall: [5, 5], breeding_hut: [5, 5], combat_school: [5, 4], caravanserai: [4, 3],
  thinker_circle: [3, 3], training_grounds: [3, 3], scout_post: [2, 2], butcher_shop: [3, 3], fish_shop: [4, 4],
  small_wood_camp: [4, 4], small_quarry: [4, 4], small_house: [2, 2], large_house: [2, 5], refinery_e2: [4, 4],
};
const COL = 'c', key = (x, y) => y * COLS + x;
const occ = new Map(), roads = new Set(), blds = [], claimed = [];
const free = (x, y, w, h) => { for (let dx = 0; dx < w; dx++) for (let dy = 0; dy < h; dy++) if (water(x + dx, y + dy) || occ.has(key(x + dx, y + dy))) return false; return true; };
const place = (type, x, y) => { const [w, h] = SIZE[type]; if (!free(x, y, w, h)) return false; const i = blds.length; blds.push({ type, x, y, w, h }); for (let dx = 0; dx < w; dx++) for (let dy = 0; dy < h; dy++) occ.set(key(x + dx, y + dy), i); return true; };
const road = (x0, y0, x1, y1) => { for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) if (!water(x, y) && !occ.has(key(x, y))) { roads.add(key(x, y)); occ.set(key(x, y), 'road'); } };

place('castle', 27, 17);

// ── street grid ──
const HY = [12, 29, 44];
const VX = [22, 40, 56, 67, 83, 99, 115, 131];
road(32, 27, 32, 29);                       // castle gate
for (const y of HY) road(22, y, y === 44 ? 78 : 131, y);
for (const x of VX) road(x, 12, x, x === 67 ? 80 : (x === 83 || x === 99) ? 40 : 29);
road(22, 29, 22, 44); road(40, 29, 40, 44); road(56, 29, 56, 44);
road(83, 29, 83, 40); road(99, 29, 99, 40);
road(67, 76, 90, 76);                       // south-bank lane

// ── fill helpers ──
// shelf packing of a list inside rect, flush rows, 1-cell gaps, centred
function pack(rect, list, opts = {}) {
  const [x0, y0, x1, y1] = rect, W = x1 - x0 + 1, H = y1 - y0 + 1;
  const gap = opts.gap ?? 1;
  const rows = []; let cur = [], cw = 0;
  for (const t of list) {
    const [w] = SIZE[t];
    if (cur.length && cw + gap + w > W) { rows.push(cur); cur = []; cw = 0; }
    cw += (cur.length ? gap : 0) + w; cur.push(t);
  }
  if (cur.length) rows.push(cur);
  const rowH = rows.map(r => Math.max(...r.map(t => SIZE[t][1])));
  const total = rowH.reduce((a, b) => a + b, 0) + gap * (rows.length - 1);
  let y = y0 + Math.max(0, Math.floor((H - total) / 2));
  rows.forEach((r, i) => {
    if (y + rowH[i] - 1 > y1) return;
    const rw = r.reduce((a, t) => a + SIZE[t][0], 0) + gap * (r.length - 1);
    let x = x0 + Math.max(0, Math.floor((W - rw) / 2));
    for (const t of r) { place(t, x, y); x += SIZE[t][0] + gap; }
    y += rowH[i] + gap;
  });
  claimed.push(rect);
}
const rep = (t, n) => Array(n).fill(t);
// as many as fit
const estate = (rect, type) => { const [x0, y0, x1, y1] = rect; const [w, h] = SIZE[type]; const n = Math.ceil(((x1 - x0 + 1) / (w + 1)) * ((y1 - y0 + 1) / (h + 1))) + 4; pack(rect, rep(type, n)); };
function plaza(rect) { const [x0, y0, x1, y1] = rect; for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) road(x, y, x, y); claimed.push(rect); }

// ── districts ──
// north strip (y 6..11): a single tidy row of houses along the coast road
estate([41, 6, 130, 11], 'small_house'); estate([23, 6, 39, 11], 'small_house');
// R0 (y 13..28)
pack([41, 13, 55, 28], ['healing_hut', 'gold_vault', 'guild_hall', 'breeding_hut', 'hatchery']);     // civic quarter
plaza([57, 13, 66, 28]);                                                                                // market square
place('trading_post', 58, 14); place('thinker_circle', 61, 22); place('training_grounds', 58, 22);
estate([68, 13, 82, 28], 'large_house');
estate([84, 13, 98, 28], 'small_house');
pack([100, 13, 114, 28], ['storehouse', 'storehouse', 'builder_camp', 'storehouse', 'caravanserai', 'combat_school', 'scout_post', 'butcher_shop', 'storehouse']); // craft
estate([116, 13, 130, 28], 'large_house');
// R1 (y 30..43)
estate([23, 30, 39, 43], 'small_house');
pack([41, 30, 55, 43], ['builder_camp', 'storehouse', 'small_wood_camp', 'small_quarry', 'refinery_e2', 'combat_school', 'caravanserai']);
claimed.push([57, 30, 66, 43]);                                                                         // PARK: left unclaimed on purpose
claimed.pop();
estate([68, 30, 82, 43], 'small_house');
estate([84, 30, 98, 40], 'large_house');
estate([100, 30, 130, 40], 'small_house');
// harbour + south bank
place('fish_shop', 84, 41); place('fish_shop', 90, 41);
pack([60, 70, 66, 75], ['small_wood_camp', 'small_quarry']);
pack([68, 70, 75, 75], ['small_house', 'small_house', 'small_house', 'small_house']);

// ── plots (5x5 lattice) touched by anything built; the park stays wild ──
const plots = new Set();
const mark = (x, y, w, h) => { for (let bx = Math.floor(x / 5); bx <= Math.floor((x + w - 1) / 5); bx++) for (let by = Math.floor(y / 5); by <= Math.floor((y + h - 1) / 5); by++) plots.add(bx + ',' + by); };
for (const b of blds) mark(b.x, b.y, b.w, b.h);
for (const k of roads) mark(k % COLS, Math.floor(k / COLS), 1, 1);
const park = new Set(); for (let x = 57; x <= 66; x++) for (let y = 30; y <= 43; y++) park.add(Math.floor(x / 5) + ',' + Math.floor(y / 5));
// park plots: only keep those that a building or road actually touches
const touched = new Set(); for (const b of blds) for (let dx = 0; dx < b.w; dx++) for (let dy = 0; dy < b.h; dy++) touched.add(Math.floor((b.x + dx) / 5) + ',' + Math.floor((b.y + dy) / 5));
for (const p of [...plots]) if (park.has(p) && ![...roads].some(k => (Math.floor((k % COLS) / 5) + ',' + Math.floor(Math.floor(k / COLS) / 5)) === p) && !touched.has(p)) plots.delete(p);
const plus = new Set(plots);
for (const p of plots) { const [bx, by] = p.split(',').map(Number); for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1]]) { const q = (bx + dx) + ',' + (by + dy); if (!park.has(q)) plus.add(q); } }
const out = { buildings: blds, roads: [...roads].map(k => [k % COLS, Math.floor(k / COLS)]), plots: [...plus].map(p => p.split(',').map(n => n * 5)) };
fs.writeFileSync(path.join(__dirname, 'layout.json'), JSON.stringify(out));
fs.writeFileSync(path.join(__dirname, 'layout_data.js'), 'window.LAYOUT=' + JSON.stringify(out) + ';');
const count = {}; for (const b of blds) count[b.type] = (count[b.type] || 0) + 1;
console.log(blds.length, 'buildings', roads.size, 'road cells', plus.size, 'plots', JSON.stringify(count));
