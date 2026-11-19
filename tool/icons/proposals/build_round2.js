// node build_round2.js <out.html>
// Round 2 of the Era-1 icon review: the user's answers to the first page. New drawings, recolours, explanations.
const fs = require('fs'), path = require('path');
const E = require('./engine.js');
const { cv, rp, ell, rect, poly, thick, minus, both, either, ring, star } = E;
const FILES = ['resources', 'combat', 'status', 'places', 'things', 'tools', 'more1', 'life', 'more2', 'ui', 'era1_extra'];
const CONCEPTS = FILES.flatMap((n) => require(`./designs_${n}.js`).CONCEPTS);
const ICON_DIR = path.resolve(__dirname, '../../../assets/images/icons');
const concept = (key) => CONCEPTS.find((k) => (k.key || k.family) === key);
const design = (key, i) => concept(key).designs[i - 1][2];
const uri = (buf, mime = 'image/png') => `data:${mime};base64,${buf.toString('base64')}`;
const cur = (k) => (fs.existsSync(path.join(ICON_DIR, k + '.webp')) ? uri(fs.readFileSync(path.join(ICON_DIR, k + '.webp')), 'image/webp') : '');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

// Recolour a drawn icon into one ramp, keeping its light/shade structure (rank of luminance).
function tint(c, ramp) {
  const R_ = rp(ramp);
  const lum = (rgb) => 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2];
  const cells = [];
  for (const row of c.p) for (const cell of row) if (cell) cells.push(cell);
  if (!cells.length) return c;
  const ls = cells.map((cl) => lum(cl[0][cl[1]])).sort((x, y) => x - y);
  const q = (v) => { const r = ls.filter((x) => x < v).length / ls.length; return r < 0.2 ? 1 : r < 0.5 ? 2 : r < 0.8 ? 3 : 4; };
  const tone = cells.map((cl) => q(lum(cl[0][cl[1]])));
  cells.forEach((cl, n) => { cl[0] = R_; cl[1] = tone[n]; });
  return c;
}
const from = (key, i, ramp, hex) => (c) => { design(key, i)(c, hex); if (ramp) tint(c, ramp); };
const rotEll = (cx, cy, a, b, deg) => {
  const ca = Math.cos((deg * Math.PI) / 180), sa = Math.sin((deg * Math.PI) / 180);
  return (x, y) => { const dx = x - cx, dy = y - cy; return ((dx * ca + dy * sa) / a) ** 2 + ((-dx * sa + dy * ca) / b) ** 2 <= 1; };
};
const inCirc = (cx, cy, r) => (x, y) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r;
function mesh(c, inside, step, ramp, tone, off = 0) {
  for (let y = 0; y < 24; y++) for (let x = 0; x < 24; x++) {
    if (!inside(x + 0.5, y + 0.5)) continue;
    if ((x + y + off) % step === 0 || (x - y + 240 + off) % step === 0) c.px(x, y, ramp, tone);
  }
}

// ---------- flame, without the inner core ----------
const flameShape = (cx, top, bot, w) => either(ell(cx, bot - w * 0.95, w, w * 0.95), poly([[cx - w * 0.95, bot - w * 1.25], [cx, top], [cx + w * 0.95, bot - w * 1.25]]));
const flame1 = (r) => (c) => c.shape(flameShape(12, 2, 21, 6.5), r, 'diag');
const flame2 = (r) => (c) => { c.shape(flameShape(8, 8, 20, 4.4), r, 'diag'); c.shape(flameShape(15, 3, 21, 5.6), r, 'diag'); };
const flame3 = (r) => (c) => c.shape(either(ell(12, 15.5, 4.6, 5.6), poly([[7.4, 14], [12, 1], [16.6, 14]])), r, 'diag');
const flame4 = (r) => (c) => c.shape(poly([[13, 2], [16, 7], [19, 12], [18, 17], [14, 21], [9, 21], [5, 17], [5, 12], [8, 9], [9.5, 13], [11, 9]]), r, 'diag');
const flame5 = (r) => (c) => { c.shape(flameShape(6.5, 9, 20, 3.6), r, 'diag'); c.shape(flameShape(12, 2, 21, 4.4), r, 'diag'); c.shape(flameShape(17.5, 8, 20, 3.8), r, 'diag'); };

// ---------- a single drop (water blue / blood red) ----------
const d1 = (r) => (c) => c.shape(either(ell(12, 15, 6, 6), poly([[6.3, 13], [12, 2], [17.7, 13]])), r, 'orb');
const d2 = (r) => (c) => c.shape(either(ell(12, 16, 4.6, 5), poly([[7.7, 14.5], [12, 2], [16.3, 14.5]])), r, 'orb');
const d3 = (r) => (c) => c.shape(either(ell(12, 14.5, 7.5, 7), poly([[5, 12], [12, 3], [19, 12]])), r, 'orb');
const d4 = (r) => (c) => c.shape(poly([[12, 2], [18, 12], [15, 20], [9, 20], [6, 12]]), r, 'diag');
const d5 = (r) => (c) => { d1(r)(c); c.px(9, 15, 'face', 4); c.px(9, 16, 'face', 4); c.px(10, 17, 'face', 4); };

// ---------- target without an arrow ----------
const bullseye = (c) => { c.shape(ell(12, 12, 9.5, 9.5), 'red', 'orb'); c.shape(ell(12, 12, 6.8, 6.8), 'face', 'orb'); c.shape(ell(12, 12, 4.2, 4.2), 'red', 'orb'); c.shape(ell(12, 12, 1.8, 1.8), 'face', 'flat'); };

// ---------- warning with a brown exclamation mark ----------
const bang = (c, y0 = 8, y1 = 14, dot = 16.5) => { c.shape(rect(11, y0, 12.6, y1), 'leatherd', 'flat'); c.shape(rect(11, dot, 12.6, dot + 1.6), 'leatherd', 'flat'); };
const warn = (shape, ramp, y0, y1, dot) => (c) => { c.shape(shape, ramp, 'diag'); bang(c, y0, y1, dot); };

// ---------- fear symbols ----------
const ghost = (c) => {
  c.shape(either(ell(12, 10, 7, 7), rect(5, 10, 18.9, 19)), 'ice', 'orb');
  for (const x of [7.5, 12, 16.5]) c.shape(ell(x, 19, 2.4, 2.2), 'ice', 'vert');
  c.shape(ell(9, 10, 1.3, 1.8), 'black2', 'flat'); c.shape(ell(15, 10, 1.3, 1.8), 'black2', 'flat'); c.shape(ell(12, 14.5, 1.6, 2.1), 'black2', 'flat');
};
const darkEyes = (c) => { c.shape(ell(12, 12, 10, 9), 'black2', 'flat'); c.shape(ell(8.3, 12, 2.4, 3.2), 'face', 'orb'); c.shape(ell(15.7, 12, 2.4, 3.2), 'face', 'orb'); c.px(8, 12, 'black2', 1); c.px(15, 12, 'black2', 1); };
const sweat = (c) => { c.shape(either(ell(12, 15, 5, 5), poly([[7.4, 13.4], [12, 3], [16.6, 13.4]])), 'water', 'orb'); c.px(10, 14, 'face', 4); c.px(10, 15, 'face', 4); for (const [x, y] of [[4, 6], [20, 6], [3, 12], [21, 12]]) c.line(x, y, x + (x < 12 ? 2 : -2), y - 2, 'ice', 3); };
const shiver = (c) => { bang(c, 4, 15, 17.5); for (const x of [5, 19]) { c.line(x, 4, x + 1, 7, 'ice', 3); c.line(x + 1, 7, x, 10, 'ice', 3); c.line(x, 10, x + 1, 13, 'ice', 3); } c.shape(rect(11, 4, 12.6, 15), 'ice', 'flat'); c.shape(rect(11, 17.5, 12.6, 19.1), 'ice', 'flat'); };
const bat = (c) => {
  c.shape(poly([[11, 9], [2, 5], [4, 11], [3, 17], [8, 14], [11, 18]]), 'purple', 'diag'); c.shape(poly([[13, 9], [22, 5], [20, 11], [21, 17], [16, 14], [13, 18]]), 'purple', 'diag');
  c.shape(ell(12, 13, 3, 5), 'black', 'orb'); c.px(11, 11, 'red', 2); c.px(13, 11, 'red', 2);
};

// ---------- crossed-out eye ----------
const lens = (cx, cy, k = 1) => both(ell(cx, cy + 7 * k, 12 * k, 11 * k), ell(cx, cy - 7 * k, 12 * k, 11 * k));
const eyeOpen = (body, iris, slash) => (c) => { c.shape(lens(12, 12), body, 'vert'); c.shape(ell(12, 12, 3.4, 3.4), iris, 'orb'); c.shape(ell(12, 12, 1.6, 1.6), 'black2', 'flat'); c.shape(thick(4, 20, 20, 4, 2.6), slash, 'flat'); };
const eyeClosed = (c) => { c.shape(minus(ell(12, 10, 9.5, 6), ell(12, 7.5, 9.5, 6)), 'iron', 'flat'); for (const [x, y] of [[5, 14], [8, 16], [12, 17], [16, 16], [19, 14]]) c.line(x, y - 1, x + (x < 12 ? -1 : x > 12 ? 1 : 0), y + 2, 'iron', 2); c.shape(thick(4, 20, 20, 4, 2.6), 'red', 'flat'); };
const eyeBanned = (c) => { c.shape(ring(12, 12, 10.5, 8), 'red', 'orb'); c.shape(lens(12, 12, 0.62), 'face', 'vert'); c.shape(ell(12, 12, 2.2, 2.2), 'blue', 'orb'); c.shape(thick(5.5, 18.5, 18.5, 5.5, 2.2), 'red', 'flat'); };

// ---------- petrified: things made of stone ----------
const rockFace = (c) => {
  c.shape(poly([[4, 18], [3, 11], [7, 5], [15, 4], [20, 9], [21, 17], [17, 20], [7, 20]]), 'stone', 'diag');
  c.line(12, 5, 11, 9, 'stone', 0); c.line(11, 9, 13, 12, 'stone', 0); c.line(5, 16, 8, 15, 'stone', 1);
  c.shape(ell(9, 12, 1.2, 1.6), 'black2', 'flat'); c.shape(ell(15.5, 12, 1.2, 1.6), 'black2', 'flat'); c.line(9, 16, 15, 16, 'stone', 0);
};
const statue = (c) => {
  c.shape(ell(12, 8, 4.6, 5), 'stone2', 'orb'); c.shape(poly([[3, 21], [5, 15], [10, 13.5], [14, 13.5], [19, 15], [21, 21]]), 'stone2', 'vert');
  c.line(11, 4, 12, 8, 'stone2', 0); c.line(12, 8, 11, 11, 'stone2', 0); c.line(15, 16, 17, 20, 'stone2', 0);
};
const stonePile = (c) => { c.shape(ell(8, 16, 5.5, 4.5), 'stone', 'orb'); c.shape(ell(16, 16, 5.5, 4.5), 'stone2', 'orb'); c.shape(ell(12, 9.5, 5.5, 4.5), 'stone', 'orb'); c.line(10, 8, 12, 10, 'stone', 0); };
const stoneFist = (c) => {
  c.shape(rect(6, 10, 18, 19), 'stone', 'diag'); for (const x of [8, 11, 14, 17]) c.shape(ell(x, 9.6, 1.9, 2.3), 'stone2', 'orb');
  c.shape(poly([[5, 13], [8, 13], [8, 19], [5, 17]]), 'stone2', 'vert'); c.line(11, 12, 12, 16, 'stone', 0); c.line(12, 16, 15, 17, 'stone', 0);
};
const halfStone = (c) => {
  c.shape(ell(12, 12, 8, 9), 'skin', 'orb'); c.shape(both(ell(12, 12, 8, 9), rect(12, 0, 24, 24)), 'stone', 'diag');
  c.shape(ell(8.5, 11, 1.2, 1.5), 'black2', 'flat'); c.shape(ell(15.5, 11, 1.2, 1.5), 'stone2', 'flat'); c.line(12, 3, 11, 8, 'stone', 0); c.line(11, 8, 13, 13, 'stone', 0); c.line(9, 16, 13, 16, 'leatherd', 2);
};

// ---------- slow ----------
const snailBody = (c) => {
  c.shape(either(rect(3, 15, 19, 19.9), ell(19.5, 14, 2.4, 4)), 'moss', 'vert'); c.shape(ell(10, 11, 6.8, 6.8), 'bark', 'orb');
  c.shape(ring(10, 11, 4, 2.6), 'ring', 'orb'); c.shape(ell(10, 11, 1.2, 1.2), 'ring', 'flat'); c.line(20, 10, 21, 6, 'moss', 2); c.line(22, 11, 23, 7, 'moss', 2); c.px(21, 5.5, 'black2', 1); c.px(23, 6.5, 'black2', 1);
};
const turtle = (c) => {
  c.shape(minus(ell(11, 16, 9, 8), rect(0, 16, 24, 24)), 'green', 'vert'); c.line(7, 12, 9, 15.5, 'green', 0); c.line(12, 9, 12, 15.5, 'green', 0); c.line(16, 12, 14, 15.5, 'green', 0);
  c.shape(ell(20.5, 14.5, 2.7, 2.5), 'leaf', 'orb'); c.px(21, 14, 'black2', 1); c.shape(rect(5, 16, 8.5, 19), 'leaf', 'vert'); c.shape(rect(13, 16, 16.5, 19), 'leaf', 'vert');
};
const ballChain = (c) => {
  for (const [x, y] of [[4, 4], [6.5, 7], [9, 10]]) c.shape(ring(x, y, 2, 0.8), 'steel', 'orb');
  c.shape(ell(15.5, 15.5, 6, 6), 'iron', 'orb'); c.px(13, 12, 'steel', 4); c.px(14, 12, 'steel', 4);
};
const anchor = (c) => {
  c.shape(rect(11, 5, 13, 18), 'iron', 'diag'); c.shape(ring(12, 4, 2.4, 1), 'iron', 'orb'); c.shape(rect(8, 7.5, 16, 9), 'iron', 'vert');
  c.shape(minus(ring(12, 13, 8, 6), rect(0, 0, 24, 13)), 'iron', 'vert'); c.shape(poly([[3, 12], [6.5, 12], [4, 16]]), 'steel', 'diag'); c.shape(poly([[17.5, 12], [21, 12], [20, 16]]), 'steel', 'diag');
};
const weight = (c) => { c.shape(poly([[8, 8], [16, 8], [20, 20], [4, 20]]), 'iron', 'vert'); c.shape(ring(12, 6, 3.6, 1.8), 'iron', 'orb'); c.px(9, 11, 'steel', 4); c.px(9, 12, 'steel', 4); c.line(8, 16, 16, 16, 'iron', 4); };

// ---------- nets (Falle, and the capture ball) ----------
const ROPE = 'leather', MESH = 'wall';
const netHand = (c) => {
  c.shape(thick(15, 15, 21, 21, 2.6), 'wood', 'diag'); c.shape(ring(10, 9, 8, 5.6), ROPE, 'orb'); mesh(c, inCirc(10, 9, 5.6), 3, MESH, 4);
};
const netThrown = (c) => {
  mesh(c, inCirc(12, 12, 9.2), 3, MESH, 4); mesh(c, inCirc(12, 12, 9.2), 3, MESH, 3, 1);
  for (const [x, y] of [[12, 2.6], [19, 5], [21.4, 12], [19, 19], [12, 21.4], [5, 19], [2.6, 12], [5, 5]]) c.shape(ell(x, y, 1.5, 1.5), 'iron', 'orb');
};
const netHung = (c) => {
  mesh(c, (x, y) => Math.abs(x - 12) + Math.abs(y - 12) <= 10, 3, MESH, 4); c.shape(rect(2, 1, 6, 4), ROPE, 'diag'); c.shape(rect(18, 1, 22, 4), ROPE, 'diag'); c.shape(rect(3, 2, 4, 22), 'wood', 'diag'); c.shape(rect(20, 2, 21, 22), 'wood', 'diag');
};
const netBag = (c) => {
  c.shape(minus(ell(12, 9, 9, 11), rect(0, 0, 24, 9)), 'wall', 'vert'); c.shape(rect(3, 8, 20, 9.6), ROPE, 'vert');
  mesh(c, (x, y) => y > 9.8 && ((x - 12) / 8.6) ** 2 + ((y - 9) / 10.4) ** 2 < 1, 4, 'leatherd', 2);
};
const netBall = (c) => { c.shape(ell(12, 13, 7, 7), 'red', 'orb'); c.shape(rect(5, 12, 19, 14), 'face', 'flat'); mesh(c, inCirc(12, 12.5, 10), 3, MESH, 4); };

// ---------- green leaf (sprout) ----------
const leafBase = (c, cx, cy, a, b, deg, r = 'leaf') => c.shape(rotEll(cx, cy, a, b, deg), r, 'diag');
const leaf1 = (c) => { leafBase(c, 12, 11, 10, 5.4, -45); c.line(6, 17, 17, 6, 'leaf', 4); c.line(5, 18, 3, 21, 'bark', 2); };
const leaf2 = (c) => { c.line(12, 21, 12, 11, 'bark', 2); leafBase(c, 7.5, 9, 6.5, 3.6, 35); leafBase(c, 16.5, 8, 6.5, 3.6, -35); };
const clover = (c) => { c.line(12, 22, 12, 14, 'bark', 2); c.shape(ell(8, 9, 3.9, 3.9), 'leaf', 'orb'); c.shape(ell(16, 9, 3.9, 3.9), 'leaf', 'orb'); c.shape(ell(12, 13, 3.9, 3.9), 'leaf', 'orb'); };
const roundLeaf = (c) => { c.shape(either(ell(12, 12, 7, 7), poly([[5.5, 10], [12, 1], [18.5, 10]])), 'leaf', 'orb'); c.line(12, 20, 12, 5, 'leaf', 4); c.line(12, 10, 8, 8, 'leaf', 4); c.line(12, 13, 16, 11, 'leaf', 4); c.line(12, 20, 12, 22, 'bark', 2); };
const leafDrop = (c) => { leaf1(c); c.shape(either(ell(18, 18, 2.2, 2.2), poly([[16.2, 17.4], [18, 13.5], [19.8, 17.4]])), 'water', 'orb'); };

// ---------- resource-building icon ideas (instead of the tree) ----------
const toolsCrossed = (c) => {
  c.shape(thick(5, 20, 18, 7, 2.4), 'wood', 'diag'); c.shape(thick(19, 20, 6, 7, 2.4), 'wood', 'diag');
  c.shape(poly([[14, 3], [21, 2], [22, 9], [16, 8]]), 'steel', 'diag'); c.shape(minus(ring(7, 8, 6, 3.4), rect(8, 0, 24, 24)), 'iron', 'diag'); c.shape(ell(4, 8, 1.6, 2.2), 'iron', 'diag');
};
const trio = (c) => {
  c.shape(rect(2, 14, 12, 19), 'bark', 'vert'); c.shape(ell(12, 16.5, 1.8, 2.8), 'ring', 'orb');
  c.shape(ell(18, 16, 4.4, 4), 'stone', 'orb'); c.shape(ell(10, 7, 5, 2.8), 'fish', 'orb'); c.shape(poly([[14.5, 7], [19, 3.8], [19, 10.2]]), 'fin', 'diag'); c.px(7.5, 6.5, 'black2', 1);
};
const barrow = (c) => {
  c.shape(poly([[4, 10], [19, 10], [16, 17], [7, 17]]), 'wood', 'vert'); c.shape(ring(18, 18, 3, 1.4), 'iron', 'orb'); c.shape(thick(2, 6, 7, 11, 1.8), 'woodl', 'diag');
  for (const x of [7, 11, 15]) c.shape(ell(x, 9, 2.2, 2), 'ring', 'orb'); c.shape(rect(6, 17, 8, 21), 'wood', 'diag');
};
const sack = (c) => { c.shape(either(ell(12, 15, 7.6, 6.2), poly([[9, 9], [15, 9], [17, 13], [7, 13]])), 'leather', 'orb'); c.shape(rect(9, 6, 15, 9), 'leather', 'vert'); c.shape(rect(8.5, 9, 15.5, 10.4), 'leatherd', 'flat'); c.shape(ell(12, 16, 2.4, 2.4), 'gold', 'orb'); };
const crateRes = (c) => {
  c.shape(rect(3, 12, 20, 20), 'wood', 'diag'); c.line(4, 15.5, 19, 15.5, 'wood', 1); c.line(4, 18, 19, 18, 'wood', 1);
  c.shape(ell(7.5, 11, 2.8, 2.5), 'ring', 'orb'); c.shape(ell(13.5, 10.4, 3.2, 2.6), 'stone', 'orb'); c.shape(poly([[17, 12], [21, 8], [21, 13]]), 'fin', 'diag');
};

// ---------- defense-down alternatives ----------
const shieldShape = poly([[4, 3], [20, 3], [20, 12], [12, 21], [4, 12]]);
const shieldSplit = (c) => { c.shape(shieldShape, 'steel', 'diag'); c.line(12, 3, 11, 8, 'iron', 0); c.line(11, 8, 13, 12, 'iron', 0); c.line(13, 12, 12, 21, 'iron', 0); c.line(11, 8, 8, 10, 'iron', 0); };
const shieldDown = (c) => { c.shape(shieldShape, 'steel', 'diag'); c.shape(poly([[12, 18], [7, 10], [10, 10], [10, 6], [14, 6], [14, 10], [17, 10]]), 'red', 'vert'); };

// ---------- the Fähigkeiten sparkle in the game's pixel style ----------
const spark = (big, small, extra) => (c) => { c.shape(star(10.5, 13, 9.5, 3.3, 4), big, 'orb'); c.shape(star(19.5, 5, 3.8, 1.2, 4), small, 'flat'); if (extra) extra(c); };

// ---------- rows ----------
const EGG_TYPES = [['Feuer', '#E25822'], ['Wasser', '#018ABE'], ['Pflanze', '#3BAE78'], ['Blitz', '#6C63FF'], ['Stein', '#9B8365'], ['Eis', '#8ED8F0'], ['Licht', '#E9B44C'], ['Schatten', '#6B5B95'], ['Neutral', '#8B95A5']];
const G = (fn) => (c) => { fn(c); tint(c, 'gold'); };
const RED = '#d6452f';

const rows = [
  { cat: 'Kampf & Zustände', name: 'Flamme (ohne Kern)', keys: 'flame', want: 'Flamme ohne inneren Kern: eine einfarbige Fläche mit Licht und Schatten.', now: ['flame'], cards: [
    ['Klassisch · Gold', 'Eine Zunge, ohne Kern', G(flame1('orange'))], ['Klassisch · farbig', 'Eine Zunge, ohne Kern', flame1('orange')], ['Zwei Zungen', 'Eine hohe, eine kleine', flame2('orange')],
    ['Kerzenflamme', 'Schlank, spitz', flame3('red')], ['Dreier-Flamme', 'Drei Zungen nebeneinander', flame5('orange')]] },
  { cat: 'Kampf & Zustände', name: 'Tropfen & Blut (nur ein Tropfen)', keys: 'drop, blood', want: 'Ein einzelner Tropfen. Wasser blau, Blut rot (zwei Bilder pro Karte).', now: ['drop', 'blood'], ms: ['water', 'red'], cards: [
    ['Klassisch · Gold', 'Ein Tropfen', (c) => G(d1('gold'))(c), ['gold']], ['Klassisch · farbig', 'Ein Tropfen', (c, m) => d1(m)(c)], ['Schlank', 'Hoher Tropfen', (c, m) => d2(m)(c)],
    ['Facettiert', 'Eckig geschliffen', (c, m) => d4(m)(c)], ['Mit Glanz', 'Glanzpunkt links', (c, m) => d5(m)(c)]] },
  { cat: 'Kampf & Zustände', name: 'Herz (alle rot)', keys: 'heart, heartPink, heartGreen', want: 'Alle drei Herzen gleich und rot, kein Farbunterschied. Fünf rote Zeichnungen.', now: ['heart', 'heartPink', 'heartGreen'], cards: [
    ['Klassisch', 'Einfaches Herz', (c) => { design('heart', 1)(c, RED); tint(c, 'red'); }], ['Mit Glanz', 'Hellere Mitte', (c) => { design('heart', 2)(c, RED); tint(c, 'red'); }],
    ['Mit Kreuz', 'Heilendes Herz', (c) => { design('heart', 3)(c, RED); tint(c, 'red'); }], ['Kristall', 'Facettiert', (c) => { design('heart', 7)(c, RED); tint(c, 'red'); }],
    ['Mit Flügeln', 'Geflügeltes Herz', (c) => { design('heart', 5)(c, RED); tint(c, 'red'); }]] },
  { cat: 'Kampf & Zustände', name: 'Wut (in Rottönen)', keys: 'anger', want: 'Rottöne statt Gold.', now: ['anger'], cards: [
    ['Zornmarke', 'Vier Bögen', from('anger', 1, 'red')], ['Wütendes Gesicht', 'Mit Brauen', from('anger', 2, 'red')], ['Zacken-Rufzeichen', 'Stern mit !', from('anger', 5, 'red')],
    ['Faust', 'Geballt', from('anger', 4, 'red')], ['Teufelchen', 'Kopf mit Hörnern', from('anger', 7, 'red')]] },
  { cat: 'Kampf & Zustände', name: 'Schwindel (nicht Gold)', keys: 'dizzy', want: 'Andere Farbe als Gold: Violett, Blau, Rosa.', now: ['dizzy'], cards: [
    ['Sternenkranz · violett', 'Fünf Sterne im Kreis', from('dizzy', 1, 'purple')], ['Spirale · blau', 'Hypnose-Wirbel', from('dizzy', 2, 'blue')], ['Drei Sterne · rosa', 'Um den Kopf', from('dizzy', 3, 'pink')],
    ['Kometen · violett', 'Kreisende Schweife', from('dizzy', 8, 'purple')], ['Kreuzaugen', 'Zwei X-Augen', from('dizzy', 5)]] },
  { cat: 'Kampf & Zustände', name: 'Schlaf (Weisstöne)', keys: 'zzz', want: 'In Weisstönen. Dieses Icon ersetzt auch das schlafende Gesicht.', now: ['zzz', 'faceSleep'], cards: [
    ['Z-Folge', 'Drei wachsende Z', from('zzz', 1, 'ice')], ['Sprechblase', 'Z in Blase', from('zzz', 2, 'ice')], ['Mond und Z', 'Mondsichel', from('zzz', 3, 'ice')],
    ['Grosses Z', 'Ein Z mit Glanz', from('zzz', 7, 'ice')], ['Nachtwolke', 'Wolke mit Z', from('zzz', 10, 'ice')]] },
  { cat: 'Kampf & Zustände', name: 'Schnee (Weisstöne)', keys: 'snow', want: 'In Weisstönen. Dieses Icon ersetzt auch das frierende Gesicht.', now: ['snow', 'faceCold'], cards: [
    ['Schneeflocke', 'Sechsarmig', from('snow', 1, 'ice')], ['Eiskristall', 'Sechseck', from('snow', 2, 'ice')], ['Zarte Flocke', 'Dünner Stern', from('snow', 6, 'ice')],
    ['Eissplitter', 'Zackiger Block', from('snow', 4, 'ice')], ['Eissäule', 'Hoher Kristall', from('snow', 9, 'ice')]] },
  { cat: 'Kampf & Zustände', name: 'Wind (Weisstöne wie bisher)', keys: 'wind', want: 'In Weisstönen wie bisher.', now: ['wind'], cards: [
    ['Drei Böen', 'Geschwungene Linien', from('wind', 1, 'ice')], ['Wirbel', 'Spirale', from('wind', 2, 'ice')], ['Windhose', 'Trichter', from('wind', 3, 'ice')],
    ['Drei Pfeile', 'Windpfeile', from('wind', 5, 'ice')], ['Windrad', 'Vierblatt', from('wind', 10, 'ice')]] },
  { cat: 'Kampf & Zustände', name: 'Ziel (ohne Pfeil)', keys: 'target', want: 'Zielscheibe ohne Pfeil.', now: ['target'], cards: [
    ['Ringe · Gold', 'Drei Ringe', G(design('target', 2))], ['Zielscheibe', 'Rot-weiss', bullseye], ['Fadenkreuz', 'Zielfernrohr', design('target', 3)],
    ['Goldener Ring', 'Mit Mitte', design('target', 5)], ['Kompass-Ziel', 'Kreis mit Spitzen', design('target', 8)]] },
  { cat: 'Kampf & Zustände', name: 'Warnung (Ausrufezeichen braun)', keys: 'warning', want: 'Das Ausrufezeichen in Braun, das Zeichen drumherum gelb oder gold.', now: ['warning'], cards: [
    ['Dreieck · Gold', 'Klassisch', warn(poly([[12, 3], [21, 19], [3, 19]]), 'gold', 9, 14.4, 16.2)], ['Dreieck · gelb', 'Klassisch', warn(poly([[12, 3], [21, 19], [3, 19]]), 'bolt', 9, 14.4, 16.2)],
    ['Raute', 'Gelbe Raute', warn(poly([[12, 2], [22, 12], [12, 22], [2, 12]]), 'bolt', 6, 13.5, 15.6)], ['Kreis', 'Rund', warn(ell(12, 12, 9.5, 9.5), 'bolt', 6, 13.5, 15.6)],
    ['Wappen', 'Schild', warn(poly([[4, 4], [20, 4], [20, 13], [12, 21], [4, 13]]), 'orange', 6.5, 12.5, 14.6)]] },
  { cat: 'Kampf & Zustände', name: 'Angst (statt Gesicht)', keys: 'faceFear', want: 'Die Gesichter fallen weg. Frieren und Schlafen nehmen Schneeflocke und zzz. Für Angst fünf neue Symbole.', now: ['faceFear'], cards: [
    ['Geist', 'Weisser Geist', ghost], ['Augen im Dunkeln', 'Zwei grosse Augen', darkEyes], ['Kalter Schweiss', 'Tropfen, Zitterstriche', sweat], ['Zitter-Ausrufezeichen', 'Zittert', shiver], ['Fledermaus', 'Dunkle Flügel', bat]] },
  { cat: 'Kampf & Zustände', name: 'Auge durchgestrichen', keys: 'eye, eyeOff', want: 'Ein durchgestrichenes Auge (Blind).', now: ['eye', 'eyeOff'], cards: [
    ['Klassisch · Gold', 'Auge mit Schrägstrich', G(eyeOpen('face', 'blue', 'red'))], ['Klassisch · farbig', 'Weiss, blaue Iris, roter Strich', eyeOpen('face', 'blue', 'red')], ['Geschlossen', 'Lid mit Wimpern', eyeClosed],
    ['Verbotsring', 'Auge im roten Ring', eyeBanned], ['Dunkel', 'Grau mit hellem Strich', eyeOpen('steel', 'iron', 'face')]] },
  { cat: 'Kampf & Zustände', name: 'Versteinert (mit Steinen)', keys: 'moai', want: 'Etwas mit Steinen statt der Moai-Statue.', now: ['moai'], cards: [
    ['Fels mit Gesicht', 'Rissiger Brocken', rockFace], ['Statue', 'Büste mit Riss', statue], ['Steinhaufen', 'Drei Steine', stonePile], ['Steinfaust', 'Grau mit Rissen', stoneFist], ['Halber Kopf', 'Haut und Stein', halfStone]] },
  { cat: 'Kampf & Zustände', name: 'Langsam (statt Schnecke)', keys: 'snail', want: 'Neue Ideen für «langsam».', now: ['snail'], cards: [
    ['Schnecke', 'Mit Haus, ganzer Körper', snailBody], ['Schildkröte', 'Panzer, Kopf', turtle], ['Kugel mit Kette', 'Fussfessel', ballChain], ['Anker', 'Hält fest', anchor], ['Bleigewicht', 'Schwer', weight]] },
  { cat: 'Kampf & Zustände', name: 'Falle / Fangnetz (auch für den Ball)', keys: 'trap, ball', want: 'Neue Varianten des Netzes. Der Fangball wird später dasselbe Netz-Icon.', now: ['trap', 'ball'], cards: [
    ['Kescher · Gold', 'Ring mit Stiel', G(netHand)], ['Kescher', 'Ring, Netz, Stiel', netHand], ['Wurfnetz', 'Rund mit Gewichten', netThrown], ['Hängendes Netz', 'Zwischen zwei Pfosten', netHung], ['Netz über Ball', 'Fängt den Ball', netBall]] },
  { cat: 'Typen & Natur', name: 'Funken (violett)', keys: 'sparkles', want: 'In Violetttönen.', now: ['sparkles'], cards: [
    ['Drei Funken', 'Gross, mittel, klein', from('sparkles', 1, 'purple')], ['Sterne', 'Fünfzackig', from('sparkles', 3, 'purple')], ['Funkenregen', 'Viele kleine', from('sparkles', 6, 'purple')],
    ['Kreuzfunke', 'Ein grosser', from('sparkles', 9, 'purple')], ['Zauber', 'Rosa Funken', from('sparkles', 5, 'purple')]] },
  { cat: 'Monster, Zucht & Tiere', name: 'Fähigkeiten (Reiter) im Spielstil', keys: 'sparkle', want: 'Das heutige Motiv behalten, aber im richtigen Pixelstil.', now: ['sparkle'], cards: [
    ['Gold', 'Wie bisher', spark('gold', 'goldl')], ['Gold + Mini', 'Mit kleinen Funken', spark('gold', 'goldl', (c) => { c.px(3, 4, 'goldl', 4); c.px(20, 17, 'goldl', 4); })],
    ['Violett', 'Passt zu den Funken', spark('purple', 'pink')], ['Weiss-Gold', 'Heller Kern', spark('face', 'gold')], ['Blau', 'Kristall', spark('crystal', 'cyan')]] },
  { cat: 'Typen & Natur', name: 'Setzling: ein grünes Blatt', keys: 'sprout', want: 'Ein grünes Blatt statt des Setzlings.', now: ['sprout'], cards: [
    ['Blatt', 'Ein Blatt mit Mittelrippe', leaf1], ['Zwei Blätter', 'Auf einem Stiel', leaf2], ['Kleeblatt', 'Drei Blätter', clover], ['Rundes Blatt', 'Mit Rippen', roundLeaf], ['Blatt mit Tropfen', 'Tau', leafDrop]] },
  { cat: 'Typen & Natur', name: 'Eis (Eisfarben)', keys: 'ice', want: 'Variante A, aber in Eisfarben.', now: ['ice'], cards: [
    ['Würfel · eisblau', 'Wie A', from('ice', 1, 'cyan')], ['Würfel · eisweiss', 'Wie A, heller', from('ice', 1, 'ice')], ['Zwei Würfel', 'Eisblau', from('ice', 2, 'cyan')], ['Splitter', 'Eisblau', from('ice', 3, 'cyan')], ['Tiefblau', 'Natürlich gefärbt', design('ice', 5)]] },
  { cat: 'Typen & Natur', name: 'Mond (Weiss und Grau)', keys: 'moon', want: 'In Weiss- und Grautönen.', now: ['moon'], cards: [
    ['Mondsichel · grau', 'Klassisch', from('moon', 1, 'silver')], ['Vollmond · weiss', 'Mit Kratern', from('moon', 2, 'ice')], ['Mond und Stern', 'Weiss-grau', from('moon', 3, 'silver')],
    ['Sichel und Sterne', 'Weiss', from('moon', 8, 'ice')], ['Dicker Mond', 'Fast voll', from('moon', 9, 'silver')]] },
  { cat: 'Typen & Natur', name: 'Ei (in der Farbe des Typs)', keys: 'egg', want: 'Das Ei bekommt die Farbe des Typs: Feuer, Wasser, Pflanze, Blitz, Stein, Eis, Licht, Schatten, Neutral (in dieser Reihenfolge, 3 × 3).', now: ['egg'], ms: EGG_TYPES.map((t) => t[1]), mnames: EGG_TYPES.map((t) => t[0]), xs: true, cards: [
    ['Hell', 'Einfaches Ei', (c, m) => { design('egg', 1)(c); tint(c, m); }], ['Gefleckt', 'Mit Flecken', (c, m) => { design('egg', 2)(c); tint(c, m); }], ['Gerissen', 'Schlüpft', (c, m) => { design('egg', 3)(c); tint(c, m); }],
    ['Im Nest', 'Auf Stroh', (c, m) => { design('egg', 5)(c); tint(c, m); }], ['Gestreift', 'Mit Streifen', (c, m) => { design('egg', 9)(c); tint(c, m); }]] },
  { cat: 'Rohstoff-Gebäude', name: 'Rohstoff-Icon für Ressourcengebäude', keys: 'tree', want: 'Statt des Baums (Kategorie «Produktion») ein Icon, das für Rohstoff-Gebäude steht. Fünf Vorschläge.', now: ['tree'], cards: [
    ['Axt und Spitzhacke', 'Gekreuzt', toolsCrossed], ['Holz, Stein, Fisch', 'Die drei Rohstoffe', trio], ['Schubkarre', 'Mit Holz', barrow], ['Sack', 'Mit Goldmünze', sack], ['Kiste', 'Holz, Stein, Fisch', crateRes]] },
  { cat: 'Rückfragen', name: 'Axt (Verteidigung gesenkt)', keys: 'axe', want: 'Du wolltest wissen, was gemeint ist. Die Axt steht im Kampf für den Status «Exposed» (Verteidigung gesenkt): Der Treffer spaltet die Rüstung. Sie kommt nur in den Fähigkeits- und Status-Texten vor, nicht als Holzfäller-Werkzeug (meine erste Beschreibung dazu war ungenau). Falls dir die Axt nicht passt, hier Alternativen.', now: ['axe'], cards: [
    ['Axt behalten', 'Wie heute', null, 'axe'], ['Gespaltener Schild', 'Schild mit Riss', shieldSplit], ['Schild mit Pfeil runter', 'Verteidigung sinkt', shieldDown]] },
  { cat: 'Rückfragen', name: 'Wiedergabe-Symbole', keys: 'play, playBack, forward, rewind, pause', want: 'Was damit gemeint ist: Es sind fünf Symbole. ▶ und ◀ sind die beiden Steuerflächen im Fang-Balken (Marker nach rechts / links). ▶ «Play» ist der Knopf in der Expeditionsliste, der eine fertige Fang-Expedition startet. ⏸ steht bei pausierten Gebäuden und Arbeitsposten. ⏪ ist der Status «Regression» (Rückschritt). ⏩ kommt nur in Dev-Werkzeugen vor («Ausflüge beenden»). Sag mir, welche du wirklich im Spiel willst. Dann zeichne ich sie neu.', now: ['play', 'playBack', 'forward', 'rewind', 'pause'], cards: [] },
];
const decided = [
  ['Krone', 'Variante A (Gold), schlichte Krone', design('crown', 2), true, 'crown'],
  ['Spitzhacke', 'Form von B (Doppelspitze), golden wie A', G(design('pickaxe', 2)), true, 'pickaxe'],
];
const notes = [
  ['Welle', 'entfällt (nicht mehr gebraucht).'], ['Küken', 'entfällt (nicht mehr gebraucht).'],
  ['Gras', 'wird das Haus-Icon (Kategorie «Habitate»). Dazu muss nichts neu gezeichnet werden.'],
  ['Ball', 'wird das Netz-Icon. Siehe Zeile «Falle / Fangnetz».'],
  ['Gesichter (Angst, Schlaf, Kälte)', 'Schlaf nimmt das zzz, Kälte die Schneeflocke, Angst bekommt neue Symbole (siehe oben).'],
];

module.exports = { rows, tint, G, design, concept, flameShape, d1, EGG_TYPES };
if (require.main === module) {
function renderCard(draw, ms, xs, mnames) {
  const list = ms && ms.length ? ms : [null];
  return list.map((m, n) => { const c = cv(); draw(c, m); return `<img class="px ${xs ? 'xs' : 'sm'}" src="${uri(c.render())}" alt="${esc(mnames ? mnames[n] : '')}" title="${esc(mnames ? mnames[n] : '')}" width="56" height="56">`; }).join('');
}
const secs = [];
let lastCat = '';
for (const r of rows) {
  if (r.cat !== lastCat) { lastCat = r.cat; secs.push(`<h2>${esc(r.cat)}</h2>`); }
  const nowImgs = r.now.map((k) => `<figure><img class="px" src="${cur(k)}" alt="${k}" width="72" height="72"><figcaption>${k}</figcaption></figure>`).join('');
  const cards = r.cards.map(([label, desc, draw, extra]) => {
    const curKey = typeof extra === 'string' ? extra : null; const j = r.cards.findIndex((x) => x[0] === label);
    const art = curKey ? `<img class="px sm" src="${cur(curKey)}" alt="${curKey}" width="56" height="56">` : renderCard(draw, Array.isArray(extra) ? extra : r.ms, r.xs, r.mnames);
    return `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${art}</span><b>${esc(label)}</b><small>${esc(desc)}</small></button>`;
  }).join('');
  secs.push(`<section class="concept" data-name="${esc(r.name)}" data-keys="${r.keys.replace(/, /g, ' ')}"><div class="info"><h3>${esc(r.name)}</h3><p class="want">${esc(r.want)}</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs">${nowImgs}</div></div>${cards ? `<div class="cards">${cards}</div>` : ''}</div></section>`);
}
const dec = decided.map(([n, t, fn]) => { const c = cv(); fn(c); return `<li><img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="${n}"><span><b>${esc(n)}:</b> ${esc(t)}</span></li>`; }).join('')
  + notes.map(([n, t]) => `<li class="txt"><span><b>${esc(n)}:</b> ${esc(t)}</span></li>`).join('');

let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
html = html.replace('<title>Icons Ära 1</title>', '<title>Icons Ära 1, Runde 2</title>')
  .replace('<h1>Icons Ära 1</h1>', '<h1>Icons Ära 1, Runde 2</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Deine Antworten sind eingearbeitet. Oben steht, was ich als entschieden übernommen habe, darunter neue Vorschläge zu den Punkten, die du offen gelassen hast. Alles ist anwählbar. «Auswahl kopieren» und im Chat einfügen.</p>')
  .replace(/<div class="stats">[\s\S]*?<\/div>/, `<div class="stats"><span><b>${rows.length}</b> Zeilen zur Auswahl</span><span><b>${decided.length + notes.length}</b> Entscheidungen übernommen</span></div>`)
  .replace('{{BODY}}', `<h2>Übernommen</h2><ul class="dec">${dec}</ul>${secs.join('')}`)
  .replace(/<footer>[\s\S]*?<\/footer>/, '<footer><p>Gold-Varianten sind das gezeichnete Motiv in Gold umgefärbt. Umfärbungen (Rot, Weiss, Violett) erhalten Licht und Schatten des Motivs.</p></footer>')
  .replace('</style>', '.px.xs{width:36px;height:36px}.want{margin:.5rem 0 0;max-width:62ch}.dec{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}.dec li{display:flex;align-items:center;gap:.8rem}.dec li:not(.txt) .px{background:var(--ground);border-radius:4px;padding:.2rem}\n</style>');
fs.writeFileSync(process.argv[2], html);
console.error('rows', rows.length, 'bytes', html.length);

}
