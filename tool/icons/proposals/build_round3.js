// node build_round3.js <out.html>
// Round 3 of the Era-1 icon review: the user's picks and removals are recorded, the open points get new drawings.
const fs = require('fs'), path = require('path');
const E = require('./engine.js');
const { cv, rp, ell, rect, poly, thick, minus, both, either, ring, star } = E;
const FILES = ['resources', 'combat', 'status', 'places', 'things', 'tools', 'more1', 'life', 'more2', 'ui', 'era1_extra'];
const CONCEPTS = FILES.flatMap((n) => require(`./designs_${n}.js`).CONCEPTS);
const ICON_DIR = path.resolve(__dirname, '../../../assets/images/icons');
const concept = (key) => CONCEPTS.find((k) => (k.key || k.family) === key);
const design = (key, i) => concept(key).designs[i - 1][2];
const picks = Object.fromEntries(fs.readFileSync(path.join(__dirname, 'picks.txt'), 'utf8').trim().split(' · ').map((s) => { const m = s.match(/^(.*): Nr\. (\d+)$/); return [m[1], +m[2]]; }));
const shipped = (key) => picks[concept(key).name] || 1;
const uri = (buf, mime = 'image/png') => `data:${mime};base64,${buf.toString('base64')}`;
const cur = (k) => (fs.existsSync(path.join(ICON_DIR, k + '.webp')) ? uri(fs.readFileSync(path.join(ICON_DIR, k + '.webp')), 'image/webp') : '');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

// Recolour into one ramp by luminance rank. th = share of pixels that fall into the darker tones (smaller = less dark area).
function tint(c, ramp, th = [0.2, 0.5, 0.8]) {
  const R_ = rp(ramp);
  const lum = (rgb) => 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2];
  const cells = [];
  for (const row of c.p) for (const cell of row) if (cell) cells.push(cell);
  if (!cells.length) return c;
  const ls = cells.map((cl) => lum(cl[0][cl[1]])).sort((x, y) => x - y);
  const q = (v) => { const r = ls.filter((x) => x < v).length / ls.length; return r < th[0] ? 1 : r < th[1] ? 2 : r < th[2] ? 3 : 4; };
  const tone = cells.map((cl) => q(lum(cl[0][cl[1]])));
  cells.forEach((cl, n) => { cl[0] = R_; cl[1] = tone[n]; });
  return c;
}
const LIGHT1 = [0.06, 0.28, 0.62], LIGHT2 = [0.02, 0.16, 0.48], LIGHT3 = [0, 0.08, 0.36];
const G = (fn, th) => (c, m) => { fn(c, m); tint(c, 'gold', th); };
const rotEll = (cx, cy, a, b, deg) => {
  const ca = Math.cos((deg * Math.PI) / 180), sa = Math.sin((deg * Math.PI) / 180);
  return (x, y) => { const dx = x - cx, dy = y - cy; return ((dx * ca + dy * sa) / a) ** 2 + ((-dx * sa + dy * ca) / b) ** 2 <= 1; };
};
function member(ckey, idx, mkey) {
  const k = concept(ckey);
  const outs = k.outs || (k.cols ? Object.entries(k.cols).map(([key, [, hex]]) => [key, '', hex]) : [[k.key]]);
  const o = outs.find((x) => x[0] === mkey) || outs[0];
  return (c) => { if (o[3]) o[3](c); k.designs[idx - 1][2](c, o[2]); if (o[4]) o[4](c); };
}

// ---------- people ----------
const PERSON = { skin: 'skin', shirt: 'blue' };
function bust(c, cx, hy, r, shirt = 'blue', bottom = 22) {
  c.shape(minus(ell(cx, hy + r * 2.7, r * 1.9, r * 1.75), rect(0, bottom, 24, 24)), shirt, 'diag');
  c.shape(ell(cx, hy, r, r * 1.05), 'skin', 'orb');
}
function hardHat(c, cx, hy, r, ramp = 'bolt') {
  c.shape(minus(ell(cx, hy - 0.4, r * 1.2, r * 1.15), rect(0, hy - 0.4, 24, 24)), ramp, 'orb');
  c.shape(rect(cx - r * 1.55, hy - 0.5, cx + r * 1.55, hy + 0.7), ramp, 'vert'); c.shape(rect(cx - 0.6, hy - r * 1.15 - 0.2, cx + 0.6, hy - 0.5), ramp, 'diag');
}
const person1 = (c) => bust(c, 12, 8, 3.8);
const person2 = (c) => {
  c.shape(ell(12, 4.6, 2.7, 2.8), 'skin', 'orb'); c.shape(rect(8.5, 8, 15.5, 15.5), 'blue', 'diag'); c.shape(rect(5.5, 8.5, 8, 15), 'blue', 'vert'); c.shape(rect(16, 8.5, 18.5, 15), 'blue', 'vert');
  c.shape(rect(9, 15.5, 11.8, 21), 'brown', 'vert'); c.shape(rect(12.2, 15.5, 15, 21), 'brown', 'vert');
};
const person3 = (c) => { c.shape(either(ell(12, 8, 6, 6.2), poly([[6.5, 12], [12, 1.5], [17.5, 12]])), 'blue', 'orb'); c.shape(ell(12, 9.6, 3.4, 3.5), 'skin', 'orb'); c.shape(minus(ell(12, 22, 8, 5), rect(0, 22, 24, 24)), 'blue', 'diag'); };
const person4 = (c) => { c.shape(ell(12, 12, 10, 10), 'iron', 'orb'); c.shape(ell(12, 12, 8.4, 8.4), 'ice', 'flat'); c.shape(both(minus(ell(12, 17.5, 6, 5.5), rect(0, 20, 24, 24)), ell(12, 12, 8.4, 8.4)), 'blue', 'diag'); c.shape(ell(12, 9, 3, 3.1), 'skin', 'orb'); };
const person5 = (c) => { c.shape(poly([[4, 3], [20, 3], [20, 13], [12, 22], [4, 13]]), 'iron', 'diag'); c.shape(poly([[5.6, 4.6], [18.4, 4.6], [18.4, 12.4], [12, 19.6], [5.6, 12.4]]), 'ice', 'flat'); c.shape(ell(12, 9.5, 2.6, 2.7), 'skin', 'orb'); c.shape(minus(ell(12, 17.5, 5, 4.2), rect(0, 17.6, 24, 24)), 'blue', 'diag'); };
const withPlus = (fn) => (c, m) => { fn(c, m); c.shape(ring(18, 17.5, 5.2, 0), 'ok', 'flat'); };
const plusBadge = (c) => { c.shape(ell(18.3, 17.3, 5, 5), 'green', 'orb'); c.shape(rect(17.7, 14.4, 18.9, 20.2), 'face', 'flat'); c.shape(rect(15.4, 16.7, 21.2, 17.9), 'face', 'flat'); };
const both2 = (fn) => (c, m) => (m === 'add' ? (fn(c), plusBadge(c)) : fn(c));

const group1 = (c) => { bust(c, 7.5, 9, 2.9, 'green', 21); bust(c, 16.5, 9, 2.9, 'red', 21); };
const group2 = (c) => { bust(c, 6.5, 11, 2.6, 'green', 22); bust(c, 17.5, 11, 2.6, 'red', 22); bust(c, 12, 7.5, 3.2, 'blue', 22); };
const group3 = (c) => { c.shape(ell(12, 12, 10, 10), 'iron', 'orb'); c.shape(ell(12, 12, 8.4, 8.4), 'ice', 'flat'); bust(c, 8.5, 9, 2.2, 'green', 19.5); bust(c, 15.5, 9, 2.2, 'red', 19.5); bust(c, 12, 7.5, 2.7, 'blue', 19.5); };
const group4 = (c) => { bust(c, 15.5, 7, 3, 'iron', 22); bust(c, 9, 9.5, 3.8, 'blue', 22); };
const group5 = (c) => { for (const [x, y, s] of [[5, 11, 2.3], [19, 11, 2.3], [9, 8, 2.8], [15, 8, 2.8]]) bust(c, x, y, s, s > 2.5 ? 'blue' : 'iron', 21.5); bust(c, 12, 9.5, 3.3, 'green', 22); };

const helm1 = (c) => { bust(c, 12, 9, 3.6); hardHat(c, 12, 8.2, 3.6); };
const helm2 = (c) => { bust(c, 12, 9, 3.6, 'orange'); hardHat(c, 12, 8.2, 3.6, 'orange'); c.shape(rect(8, 17, 9.4, 22), 'bolt', 'flat'); c.shape(rect(14.6, 17, 16, 22), 'bolt', 'flat'); };
const helm3 = (c) => { bust(c, 9, 9, 3.4, 'blue', 22); hardHat(c, 9, 8.3, 3.4); c.shape(thick(15, 21, 21, 9, 1.8), 'wood', 'diag'); c.shape(rect(17, 6.5, 22.5, 10), 'steel', 'vert'); };
const helm4 = (c) => {
  c.shape(ell(12, 6, 2.6, 2.7), 'skin', 'orb'); hardHat(c, 12, 5.4, 2.6); c.shape(rect(8.5, 9, 15.5, 16), 'orange', 'diag'); c.shape(rect(5.5, 9.4, 8, 15.6), 'orange', 'vert'); c.shape(rect(16, 9.4, 18.5, 15.6), 'orange', 'vert');
  c.shape(rect(9, 16, 11.8, 21.5), 'brown', 'vert'); c.shape(rect(12.2, 16, 15, 21.5), 'brown', 'vert');
};
const helm5 = (c) => { c.shape(minus(ell(12, 15, 9.5, 9), rect(0, 15, 24, 24)), 'bolt', 'orb'); c.shape(rect(1.5, 14.6, 22.5, 18), 'bolt', 'vert'); c.shape(rect(10.6, 4.8, 13.4, 9), 'bolt', 'diag'); c.px(7, 10, 'face', 4); c.px(8, 9, 'face', 4); };

// ---------- chat (light bubble, dots always readable) ----------
const dots3 = (c, y = 11.5, ramp = 'black2') => { for (const x of [7.5, 12, 16.5]) c.shape(ell(x, y, 1.3, 1.3), ramp, 'flat'); };
const chat1 = (ramp) => (c) => { c.shape(poly([[3, 4], [21, 4], [21, 16], [12, 16], [7, 21], [8, 16], [3, 16]]), ramp, 'vert', 0.15); dots3(c, 10); };
const chat2 = (ramp) => (c) => { c.shape(either(ell(12, 11, 9.5, 7.5), poly([[6, 15], [4, 21], [11, 17.5]])), ramp, 'vert', 0.15); dots3(c, 11); };
const chat3 = (c) => { c.shape(either(ell(9, 9, 7, 5.6), poly([[4, 12], [3, 17], [8, 13.5]])), 'face', 'vert', 0.15); c.shape(either(ell(16, 14, 6.4, 5.2), poly([[19, 17], [21, 21], [15, 18.5]])), 'ice', 'vert', 0.1); for (const x of [6.5, 9, 11.5]) c.px(x, 8.6, 'black2', 1); for (const x of [13.5, 16, 18.5]) c.px(x, 13.6, 'black2', 1); };
const chat4 = (c) => { chat1('face')(c); };
const chat5 = (c) => { c.shape(minus(poly([[3, 3], [21, 3], [21, 17], [10, 17], [5, 21.5], [5.5, 17], [3, 17]]), rect(0, 0, 0, 0)), 'goldl', 'vert', 0.1); dots3(c, 10, 'leatherd'); };

// ---------- flag in white ----------
const whiteFlag = (i) => (c) => { design('flag', i)(c); tint(c, 'ice', [0.1, 0.35, 0.7]); };

// ---------- backpack ----------
const bp = (body, strap) => (c) => {
  c.shape(ring(12, 4.3, 3.2, 1.4), strap, 'orb'); c.shape(poly([[5, 8], [8, 4.6], [16, 4.6], [19, 8], [20, 20], [4, 20]]), body, 'diag');
  c.shape(poly([[5.2, 8.2], [18.8, 8.2], [19.4, 13], [4.6, 13]]), body, 'vert', -0.1); c.line(5, 13.4, 19, 13.4, strap, 1);
  c.shape(rect(10.6, 11.6, 13.4, 15.4), 'brass', 'orb'); c.shape(rect(6, 15.2, 18, 19.4), body, 'vert', 0.1); c.line(6, 15.2, 18, 15.2, strap, 1);
  c.shape(rect(2.4, 10, 4.6, 19), strap, 'vert'); c.shape(rect(19.4, 10, 21.6, 19), strap, 'vert');
};
const bpRoll = (c) => { bp('green', 'leatherd')(c); c.shape(rect(4.5, 1.5, 19.5, 4.6), 'leather', 'vert'); c.line(8, 1.5, 8, 4.6, 'leatherd', 1); c.line(16, 1.5, 16, 4.6, 'leatherd', 1); };
const bpSatchel = (c) => { c.shape(rect(3, 7, 21, 19), 'leather', 'diag'); c.shape(poly([[3, 7], [21, 7], [21, 13], [12, 16], [3, 13]]), 'leather', 'vert', -0.1); c.shape(rect(10.5, 12.6, 13.5, 16.6), 'brass', 'orb'); c.shape(rect(6, 3, 8, 7), 'leatherd', 'vert'); c.shape(rect(16, 3, 18, 7), 'leatherd', 'vert'); c.shape(rect(6, 2, 18, 3.6), 'leatherd', 'vert'); };
const bpRound = (c) => { c.shape(ring(12, 3.8, 2.8, 1.2), 'leatherd', 'orb'); c.shape(ell(12, 13, 8.2, 8.6), 'red', 'orb'); c.shape(rect(4, 12, 20, 13.2), 'redd' in E.R ? 'redd' : 'red', 'vert', 0.2); c.shape(ell(12, 17, 4.4, 2.6), 'red', 'vert', 0.12); c.line(8, 17, 16, 17, 'leatherd', 1); c.shape(rect(11, 8.6, 13, 10.6), 'brass', 'orb'); };
const bpFrame = (c) => { c.shape(poly([[7, 3], [17, 3], [18, 21], [6, 21]]), 'wood', 'diag'); c.shape(rect(8.4, 6, 15.6, 13), 'green', 'vert'); c.shape(rect(8.4, 14, 15.6, 19.4), 'green', 'vert', 0.1); c.line(8, 13.5, 16, 13.5, 'leatherd', 1); c.shape(rect(4, 5, 6.4, 17), 'leatherd', 'vert'); c.shape(rect(17.6, 5, 20, 17), 'leatherd', 'vert'); };

// ---------- tools: smith hammer + wrench ----------
const hammerPart = (c, ox = 0) => { c.shape(thick(5 + ox, 21, 17 + ox, 9, 2.4), 'wood', 'diag'); c.shape(E.rrect(15.5 + ox, 7.5, 9, 5.4, 45), 'iron', 'orb'); c.shape(E.rrect(15.5 + ox, 7.5, 3, 5.4, 45), 'steel', 'orb'); };
const wrenchPart = (c, ox = 0) => {
  c.shape(thick(19 + ox, 21, 8 + ox, 10, 2.8), 'steel', 'diag'); c.shape(ring(7 + ox, 7, 4.6, 2.2), 'steel', 'orb');
  c.shape(poly([[6 + ox, 7], [3.5 + ox, 3], [6.5 + ox, 2.4]]), 'ground' in E.R ? 'ground' : 'iron', 'flat');
};
const tools1 = (c) => { wrenchPart(c); hammerPart(c); };
const tools2 = (c) => { hammerPart(c); wrenchPart(c, 0); };
const tools3 = (c) => { c.shape(thick(7, 21, 7, 8, 2.6), 'wood', 'diag'); c.shape(rect(3, 3, 11, 8.6), 'iron', 'orb'); c.shape(rect(3, 3, 11, 5), 'steel', 'orb'); c.shape(thick(17, 21, 17, 9, 2.8), 'steel', 'diag'); c.shape(ring(17, 6.5, 4.2, 1.9), 'steel', 'orb'); c.shape(rect(15.8, 2, 18.2, 5), 'iron', 'flat'); };
const tools4 = (c) => { c.shape(ring(12, 12, 10, 7.6), 'iron', 'orb'); hammerPart(c, -1); wrenchPart(c, 1); };
const tools5 = (c) => { hammerPart(c, -2); wrenchPart(c, 2); c.shape(ell(12, 12, 3, 3), 'brass', 'orb'); c.shape(ell(12, 12, 1.2, 1.2), 'iron', 'flat'); };

// ---------- open book in gold ----------
const book1 = (c) => { c.shape(poly([[2, 6], [11.5, 8], [11.5, 20], [2, 18]]), 'paper', 'diag'); c.shape(poly([[21, 6], [12.5, 8], [12.5, 20], [21, 18]]), 'face', 'diag'); c.shape(rect(11, 8, 13, 20), 'leather', 'vert'); for (const y of [10.5, 13, 15.5]) { c.line(4, y, 9.5, y + 1, 'leatherd', 2); c.line(14.5, y + 1, 20, y, 'leatherd', 2); } };
const book2 = (c) => { c.shape(poly([[1.5, 9], [11.5, 6], [11.5, 19], [1.5, 20]]), 'paper', 'diag'); c.shape(poly([[22.5, 9], [12.5, 6], [12.5, 19], [22.5, 20]]), 'face', 'diag'); c.shape(poly([[3, 20.5], [11.5, 19.5], [12.5, 19.5], [21, 20.5], [21, 22], [3, 22]]), 'leather', 'vert'); for (const y of [9.5, 12, 14.5]) { c.line(4, y + 0.6, 9.5, y - 0.6, 'leatherd', 2); c.line(14.5, y - 0.6, 20, y + 0.6, 'leatherd', 2); } };
const book3 = (c) => { book1(c); c.shape(rect(16, 8, 18, 16), 'red', 'vert'); c.px(16, 16, 'red', 2); c.px(17, 16, 'red', 2); };
const book4 = (c) => { c.shape(poly([[2, 5], [11.5, 7], [11.5, 21], [2, 19]]), 'leather', 'diag'); c.shape(poly([[21, 5], [12.5, 7], [12.5, 21], [21, 19]]), 'leather', 'diag'); c.shape(poly([[3.5, 6.6], [10.8, 8.2], [10.8, 19.4], [3.5, 17.8]]), 'paper', 'diag'); c.shape(poly([[20, 6.6], [13.2, 8.2], [13.2, 19.4], [20, 17.8]]), 'face', 'diag'); for (const y of [11, 13.5, 16]) { c.line(5, y, 9.5, y + 0.8, 'leatherd', 2); c.line(14.5, y + 0.8, 19, y, 'leatherd', 2); } };

// ---------- circular arrows ----------
function arcArrow(c, cx, cy, r, w, a0, a1, head, ramp) {
  const ang = (x, y) => { let a = (Math.atan2(y - cy, x - cx) * 180) / Math.PI; if (a < 0) a += 360; return a; };
  const inArc = (x, y) => { const d = Math.hypot(x - cx, y - cy); if (d < r - w / 2 || d > r + w / 2) return false; const a = ang(x, y); return a0 <= a1 ? a >= a0 && a <= a1 : a >= a0 || a <= a1; };
  c.shape(inArc, ramp, 'diag');
  const t = (a1 * Math.PI) / 180, px = cx + r * Math.cos(t), py = cy + r * Math.sin(t), tx = -Math.sin(t), ty = Math.cos(t), nx = Math.cos(t), ny = Math.sin(t);
  c.shape(poly([[px + tx * head * 1.1, py + ty * head * 1.1], [px + nx * head * 0.95, py + ny * head * 0.95], [px - nx * head * 0.95, py - ny * head * 0.95]]), ramp, 'diag');
}
const cyc = (w, head, r = 7) => (c, m) => {
  if (m === 'cycle') { arcArrow(c, 12, 12, r, w, 200, 330 - 0, head, 'gold'); arcArrow(c, 12, 12, r, w, 20, 150, head, 'gold'); }
  else arcArrow(c, 12, 12, r, w, 45, 320, head * 1.15, 'gold');
};
const cycRect = (c, m) => {
  const a = (x0, y0, x1, y1, hx, hy, dx, dy) => { c.shape(thick(x0, y0, x1, y1, 2.6), 'gold', 'diag'); c.shape(poly([[hx + dx * 3.2, hy + dy * 3.2], [hx - dy * 3.6, hy + dx * 3.6], [hx + dy * 3.6, hy - dx * 3.6]]), 'gold', 'diag'); };
  if (m === 'cycle') { c.shape(thick(4, 9, 4, 6, 0.1), 'gold', 'flat'); a(5, 7, 18, 7, 19, 7, 1, 0); a(19, 17, 6, 17, 5, 17, -1, 0); c.shape(thick(5, 7, 5, 11, 2.6), 'gold', 'diag'); c.shape(thick(19, 17, 19, 13, 2.6), 'gold', 'diag'); }
  else { c.shape(thick(17, 17, 6, 17, 2.6), 'gold', 'diag'); c.shape(thick(6, 17, 6, 7, 2.6), 'gold', 'diag'); c.shape(thick(6, 7, 17, 7, 2.6), 'gold', 'diag'); c.shape(poly([[17, 3], [21.5, 8], [12.5, 8]]), 'gold', 'diag'); c.shape(thick(17, 17, 17, 11, 2.6), 'gold', 'diag'); }
};

// ---------- crossed-out eye ----------
const lens = (cx, cy, k = 1) => both(ell(cx, cy + 7 * k, 12 * k, 11 * k), ell(cx, cy - 7 * k, 12 * k, 11 * k));
const eyeOpen = (body, iris, slash) => (c) => { c.shape(lens(12, 12), body, 'vert'); c.shape(ell(12, 12, 3.4, 3.4), iris, 'orb'); c.shape(ell(12, 12, 1.6, 1.6), 'black2', 'flat'); c.shape(thick(4, 20, 20, 4, 2.6), slash, 'flat'); };
const eyeClosed = (r1, r2) => (c) => { c.shape(minus(ell(12, 10, 9.5, 6), ell(12, 7.5, 9.5, 6)), r1, 'flat'); for (const [x, y] of [[5, 14], [8, 16], [12, 17], [16, 16], [19, 14]]) c.line(x, y - 1, x + (x < 12 ? -1 : x > 12 ? 1 : 0), y + 2, r1, 2); c.shape(thick(4, 20, 20, 4, 2.6), r2, 'flat'); };
const eyeBanned = (ringR, body) => (c) => { c.shape(ring(12, 12, 10.5, 8), ringR, 'orb'); c.shape(lens(12, 12, 0.62), body, 'vert'); c.shape(ell(12, 12, 2.2, 2.2), 'blue', 'orb'); c.shape(thick(5.5, 18.5, 18.5, 5.5, 2.2), ringR, 'flat'); };
const eyeBar = (c) => { c.shape(lens(12, 12), 'face', 'vert'); c.shape(ell(12, 12, 3.4, 3.4), 'blue', 'orb'); c.shape(ell(12, 12, 1.6, 1.6), 'black2', 'flat'); c.shape(rect(2, 11, 22, 13.2), 'red', 'flat'); };

// ---------- flasks with a liquid colour ----------
const cork = (c, x0, x1, y) => c.shape(rect(x0, y, x1, y + 2), 'bark', 'vert');
const erlen = (c, liq) => { c.shape(poly([[9, 3], [15, 3], [15, 9], [20, 20], [4, 20], [9, 9]]), 'ice', 'diag'); c.shape(poly([[7.4, 14], [16.6, 14], [20, 20], [4, 20]]), liq, 'vert'); cork(c, 9, 15, 1.2); };
const roundFl = (c, liq) => { c.shape(rect(10, 3, 14, 8), 'ice', 'diag'); c.shape(ell(12, 15, 7.8, 7.4), 'ice', 'orb'); c.shape(minus(ell(12, 15, 6.6, 6.2), rect(0, 0, 24, 14)), liq, 'vert'); cork(c, 9.6, 14.4, 1.2); };
const tallFl = (c, liq) => { c.shape(rect(10, 3, 14, 8), 'ice', 'diag'); c.shape(rect(7.5, 8, 16.5, 21), 'ice', 'diag'); c.shape(rect(8.8, 13, 15.2, 20), liq, 'vert'); cork(c, 9.6, 14.4, 1.2); };
const tube = (c, liq) => { c.shape(minus(rect(9, 3, 15, 21), rect(0, 0, 0, 0)), 'ice', 'diag'); c.shape(ell(12, 20, 3, 2.4), 'ice', 'orb'); c.shape(rect(10.2, 11, 13.8, 20), liq, 'vert'); c.shape(ell(12, 20, 1.8, 1.6), liq, 'orb'); };
const bubbly = (c, liq) => { roundFl(c, liq); c.px(10, 12, 'face', 4); c.px(14, 10, 'face', 4); c.px(12, 8, 'face', 4); };
// ---------- the rows ----------
const rows = [
  { cat: 'Menschen', name: 'Person (neue Ideen, mit «Person hinzufügen»)', keys: 'person, personAdd', want: 'Neue Ideen für die Person. Jede Karte zeigt links die Person, rechts dieselbe Person mit Plus als «Person hinzufügen».', now: ['person', 'personAdd'], ms: ['p', 'add'], cards: [
    ['Büste', 'Kopf und Schultern', both2(person1)], ['Ganze Figur', 'Stehend', both2(person2)], ['Mit Kapuze', 'Umhang', both2(person3)], ['Im Rund', 'Medaillon', both2(person4)], ['Im Wappen', 'Schild', both2(person5)]] },
  { cat: 'Menschen', name: 'Gruppe (neue Ideen)', keys: 'groups', want: 'Neue Ideen für die Gruppe.', now: ['groups'], cards: [
    ['Zwei', 'Zwei Köpfe', group1], ['Drei', 'Pyramide', group2], ['Im Rund', 'Medaillon mit dreien', group3], ['Zwei, einer vorn', 'Tiefe', group4], ['Menge', 'Fünf Personen', group5]] },
  { cat: 'Menschen', name: 'Arbeiter mit Helm', keys: 'worker', want: 'Neue Versionen mit Arbeiterhelm.', now: ['worker'], cards: [
    ['Büste, gelber Helm', 'Klassisch', helm1], ['Warnweste', 'Oranger Helm und Streifen', helm2], ['Mit Hammer', 'Büste und Hammer', helm3], ['Ganze Figur', 'Helm, Weste', helm4], ['Nur der Helm', 'Gelber Schutzhelm', helm5]] },
  { cat: 'Bedienelemente', name: 'Chat (helle Blase)', keys: 'chat', want: 'Helle Blase, damit alle drei Punkte lesbar sind.', now: ['chat'], cards: [
    ['Eckig · weiss', 'Drei dunkle Punkte', chat1('face')], ['Rund · weiss', 'Runde Blase', chat2('face')], ['Zwei Blasen', 'Dialog', chat3], ['Eckig · eisblau', 'Hell', chat1('ice')], ['Eckig · hellgold', 'Warm, helle Blase', chat5]] },
  { cat: 'Bedienelemente', name: 'Flagge (weiss)', keys: 'flag', want: 'Deine Wahl B, aber in Weiss. Dazu weitere weisse Formen.', now: ['flag'], cards: [
    ['Wimpel · weiss', 'Stange mit Fahne (B)', whiteFlag(1)], ['Wehende Fahne', 'Mit Welle', whiteFlag(2)], ['Schwalbenschwanz', 'Zweizipflig', whiteFlag(4)], ['Dreieckswimpel', 'Spitz', whiteFlag(7)], ['Banner', 'Hängend', whiteFlag(3)]] },
  { cat: 'Bedienelemente', name: 'Stern (weniger dunkle Fläche)', keys: 'star, starO', want: 'Der dunkle Bereich ist zu gross. Hier derselbe Stern mit immer weniger Dunkel.', now: ['star', 'starO'], cards: [
    ['Stern · etwas heller', 'Dunkel reduziert', G(design('star', 1), LIGHT1)], ['Stern · hell', 'Kaum noch dunkel', G(design('star', 1), LIGHT2)], ['Rund · hell', 'Dicke Spitzen', G(design('star', 2), LIGHT1)],
    ['Schlank · hell', 'Spitz', G(design('star', 9), LIGHT1)], ['Funkelnd · hell', 'Mit Funken', G(design('star', 3), LIGHT1)]] },
  { cat: 'Bedienelemente', name: 'Plus, Minus, Schliessen (weniger dunkle Fläche)', keys: 'plus, minus, x', want: 'Beim Schliessen-Kreuz ist der dunkle Bereich zu gross. Hier die Glyphen mit weniger Dunkel.', now: ['plus', 'minus', 'x'], ms: ['plus', 'minus', 'x'], xs: true, cards: [
    ['Gold · etwas heller', 'Dunkel reduziert', (c, m) => { member('plus', 2, m)(c); tint(c, 'gold', LIGHT1); }], ['Gold · hell', 'Kaum Dunkel', (c, m) => { member('plus', 2, m)(c); tint(c, 'gold', LIGHT2); }],
    ['Fett · hell', 'Dicke Striche', (c, m) => { member('plus', 7, m)(c); tint(c, 'gold', LIGHT1); }], ['Fein · hell', 'Dünne Striche', (c, m) => { member('plus', 6, m)(c); tint(c, 'gold', LIGHT1); }],
    ['Eisweiss · hell', 'Wie bisher, heller', (c, m) => { member('plus', 1, m)(c); tint(c, 'ice', LIGHT2); }]] },
  { cat: 'Orte & Dinge', name: 'Rucksack (besser definiert)', keys: 'backpack', want: 'Klarer erkennbar als Rucksack: Klappe, Riemen, Schnalle, Tasche.', now: ['backpack'], cards: [
    ['Wanderrucksack · Gold', 'Klappe, Schnalle, Tasche', (c) => { bp('leather', 'leatherd')(c); tint(c, 'gold', LIGHT1); }], ['Wanderrucksack', 'Braun mit Klappe', bp('leather', 'leatherd')], ['Mit Schlafrolle', 'Grün, Rolle oben', bpRoll],
    ['Satteltasche', 'Zwei Riemen', bpSatchel], ['Gestell', 'Holzgestell, Beutel', bpFrame]] },
  { cat: 'Orte & Dinge', name: 'Werkzeugset (Schmiedehammer und Schraubenschlüssel)', keys: 'tools', want: 'Der Hammer ist der Schmiedehammer, dazu der passende Schraubenschlüssel.', now: ['tools'], cards: [
    ['Gekreuzt · Gold', 'Hammer und Schlüssel', (c) => { tools1(c); tint(c, 'gold', LIGHT1); }], ['Gekreuzt', 'Stahl und Holz', tools1], ['Nebeneinander', 'Beide aufrecht', tools3], ['Im Ring', 'Gekreuzt im Kreis', tools4], ['Mit Mutter', 'Gekreuzt, Zierkopf', tools5]] },
  { cat: 'Orte & Dinge', name: 'Kolben (Farbe nach Inhalt)', keys: 'alembic, testtube', want: 'Die Flüssigkeit hat je nach Inhalt eine andere Farbe: Rot, Grün, Blau, Violett (jede Karte zeigt die vier Farben).', now: ['alembic', 'testtube'], ms: ['red', 'leaf', 'blue', 'purple'], xs: true, cards: [
    ['Erlenmeyerkolben', 'Spitz zulaufend', (c, m) => erlen(c, m)], ['Rundkolben', 'Mit Hals', (c, m) => roundFl(c, m)], ['Hohe Flasche', 'Gerade', (c, m) => tallFl(c, m)], ['Reagenzglas', 'Schmal', (c, m) => tube(c, m)], ['Rundkolben mit Blasen', 'Brodelt', (c, m) => bubbly(c, m)]] },
  { cat: 'Orte & Dinge', name: 'Buch (aufgeklappt, Gold)', keys: 'book', want: 'Aufgeklapptes Buch in Gold.', now: ['book'], cards: [
    ['Offenes Buch', 'Zwei Seiten', G(book1, LIGHT1)], ['Offen, Ansicht von vorn', 'Mit Einband', G(book2, LIGHT1)], ['Mit Lesebändchen', 'Rotes Band', book3], ['Mit Einband · Gold', 'Dicker Rand', G(book4, LIGHT1)], ['Offen mit Funken', 'Magisch', G(design('book', 7), LIGHT1)]] },
  { cat: 'Bedienelemente', name: 'Kreislauf und Neu laden (deutlichere Pfeile)', keys: 'cycle, refresh', want: 'Die Pfeilspitzen deutlicher machen. Jede Karte zeigt Kreislauf (zwei Pfeile) und Neu laden (ein Pfeil).', now: ['cycle', 'refresh'], ms: ['cycle', 'refresh'], cards: [
    ['Dicke Köpfe', 'Rund, grosse Spitzen', cyc(3, 3.4)], ['Sehr dicke Köpfe', 'Kräftig', cyc(3.4, 4.2)], ['Fein', 'Dünn, grosse Spitzen', cyc(2.2, 3.6)], ['Kleiner Kreis', 'Eng', cyc(3, 3.4, 5.6)], ['Eckig', 'Gerade Pfeile', cycRect]] },
  { cat: 'Bedienelemente', name: 'Auge aus (UI, Gold)', keys: 'eyeOff', want: 'Das durchgestrichene Auge als goldenes UI-Icon.', now: ['eyeOff'], cards: [
    ['Offen, Strich', 'Klassisch', G(eyeOpen('face', 'blue', 'red'), LIGHT1)], ['Geschlossen', 'Lid mit Wimpern', G(eyeClosed('iron', 'red'), LIGHT1)], ['Im Ring', 'Verbotsring', G(eyeBanned('red', 'face'), LIGHT1)],
    ['Mit Balken', 'Waagrechter Strich', G(eyeBar, LIGHT1)], ['Dunkel', 'Grau, heller Strich', G(eyeOpen('steel', 'iron', 'face'), LIGHT1)]] },
  { cat: 'Kampf & Zustände', name: 'Blind (Effekt, weiss und farbig)', keys: 'eye', want: 'Das durchgestrichene Auge für den Blind-Effekt: weisses Auge, farbig.', now: ['eye'], cards: [
    ['Weiss, blaue Iris', 'Roter Strich', eyeOpen('face', 'blue', 'red')], ['Weiss, grüne Iris', 'Roter Strich', eyeOpen('face', 'leaf', 'red')], ['Im roten Ring', 'Verbotsring', eyeBanned('red', 'face')],
    ['Geschlossen', 'Wimpern, roter Strich', eyeClosed('face', 'red')], ['Mit Balken', 'Roter Balken', eyeBar]] },
];

const decided = [
  ['Haus (Baumenü Unterkünfte)', 'Haus B (Fachwerk) in Gold', G(design('house', 2), LIGHT1)],
  ['Aufgabenliste', 'wie das Klemmbrett (Gold)', G(design('clipboard', shipped('clipboard')), LIGHT1)],
  ['Bank', 'Icon für zivile Gebäude (Säulenhaus)', design('bank', shipped('bank'))],
  ['Zahnrad', 'steht für Einstellungen', G(design('gear', shipped('gear')), LIGHT1)],
];
const notes = [
  ['Entfallen', 'Biber, Fuchs, Pferd, Kamel, Kämpfer, Burg, Zelt, Fabrik, Kran, Tür, Stethoskop, Mikroskop, Hantel, Zauberstab, Sonnenbrille, Korb, Kerze, Schwamm, Lesezeichen, Preisschild, Waage, Stiefel, Schuh, Tor, Feier.'],
  ['Person hinzufügen', 'wird die gewählte Person mit Plus (siehe Karten).'],
  ['Deine Wahl aus der ersten Seite', 'ist gespeichert (Holz B, Stein B, Münze A, Fisch B, Schwert A usw.). Gesetzt werden die Icons erst, wenn du es sagst.'],
];

module.exports = { rows, E, cv, rp, ell, rect, poly, thick, minus, both, either, ring, star, concept, design, shipped, uri, cur, esc, tint, G, LIGHT1, LIGHT2, LIGHT3, bust, hardHat, rotEll, eyeOpen, eyeClosed, eyeBanned, eyeBar, lens, dots3, cork, erlen, roundFl, tallFl, tube, bubbly, hammerPart, wrenchPart, bp, bpSatchel, book2, arcArrow, cyc, helm5, picks };
if (require.main === module) {
function renderCard(draw, ms, xs, mnames) {
  const list = ms && ms.length ? ms : [null];
  return list.map((m) => { const c = cv(); draw(c, m); return `<img class="px ${xs ? 'xs' : 'sm'}" src="${uri(c.render())}" alt="" width="56" height="56">`; }).join('');
}
// flask cards: every design in the four liquid colours, alembic and test tube
function flaskArt(idx, cols) {
  const k = concept('flask');
  return ['alembic', 'testtube'].map((mk) => cols.map((hex) => {
    const o = k.outs.find((x) => x[0] === mk); const c = cv(); if (o[3]) o[3](c); k.designs[idx - 1][2](c, hex); if (o[4]) o[4](c); return `<img class="px xs" src="${uri(c.render())}" alt="" width="36" height="36">`;
  }).join('')).join('');
}
const secs = [];
let lastCat = '';
for (const r of rows) {
  if (r.cat !== lastCat) { lastCat = r.cat; secs.push(`<h2>${esc(r.cat)}</h2>`); }
  const nowImgs = r.now.map((k) => `<figure><img class="px" src="${cur(k)}" alt="${k}" width="72" height="72"><figcaption>${k}</figcaption></figure>`).join('');
  let cards;
  if (r.flask) {
    cards = [5, 1, 4, 6, 8].map((i, j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art fl">${flaskArt(i, r.ms)}</span><b>${esc(concept('flask').designs[i - 1][0])}</b><small>${esc(concept('flask').designs[i - 1][1])}</small></button>`).join('');
  } else {
    cards = r.cards.map(([label, desc, draw], j) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${renderCard(draw, r.ms, r.xs)}</span><b>${esc(label)}</b><small>${esc(desc)}</small></button>`).join('');
  }
  secs.push(`<section class="concept" data-name="${esc(r.name)}" data-keys="${r.keys.replace(/, /g, ' ')}"><div class="info"><h3>${esc(r.name)}</h3><p class="want">${esc(r.want)}</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs">${nowImgs}</div></div><div class="cards">${cards}</div></div></section>`);
}
const dec = decided.map(([n, t, fn]) => { const c = cv(); fn(c); return `<li><img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="${n}"><span><b>${esc(n)}:</b> ${esc(t)}</span></li>`; }).join('')
  + notes.map(([n, t]) => `<li class="txt"><span><b>${esc(n)}:</b> ${esc(t)}</span></li>`).join('');

let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
html = html.replace('<title>Icons Ära 1</title>', '<title>Icons Ära 1, Runde 3</title>')
  .replace('<h1>Icons Ära 1</h1>', '<h1>Icons Ära 1, Runde 3</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Deine Wahl und die Streichungen sind übernommen. Hier stehen nur noch die Punkte, die offen sind oder die du geändert haben wolltest. Alles ist anwählbar, «Auswahl kopieren» und im Chat einfügen.</p>')
  .replace(/<div class="stats">[\s\S]*?<\/div>/, `<div class="stats"><span><b>${rows.length}</b> Zeilen zur Auswahl</span><span><b>${decided.length}</b> Entscheidungen mit Bild</span></div>`)
  .replace('{{BODY}}', `<h2>Übernommen</h2><ul class="dec">${dec}</ul>${secs.join('')}`)
  .replace(/<footer>[\s\S]*?<\/footer>/, '<footer><p>Gold-Varianten sind das gezeichnete Motiv in Gold umgefärbt, mit wenig Dunkel.</p></footer>')
  .replace('</style>', '.px.xs{width:36px;height:36px}.want{margin:.5rem 0 0;max-width:62ch}.dec{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}.dec li{display:flex;align-items:center;gap:.8rem}.dec li:not(.txt) .px{background:var(--ground);border-radius:4px;padding:.2rem}.art.fl{max-width:84px}\n</style>');
fs.writeFileSync(process.argv[2], html);
console.error('rows', rows.length, 'bytes', html.length);

}
