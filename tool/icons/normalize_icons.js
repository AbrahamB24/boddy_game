// Brings every icon in assets/images/icons onto one grid, one visual weight and one light.
//   node normalize_icons.js            reads _orig_before_normalize/*.webp, writes assets/images/icons/*.webp
//   node normalize_icons.js --check    only prints the measurements (no writes)
//
// 1. WEIGHT (user 2026-11-17: "quadratische Icons wirken grösser als längliche"). The
//    measure is E = ½·√(bbox area) + ½·√(painted area), in 24-grid units: a block that
//    fills its box scores high, a thin stick low. Icons above TARGET shrink to it, thin
//    ones grow towards it (never past the grid or MAX_UP), so a square, a circle and a
//    long tool all carry the same weight.
// 2. GRID. Afterwards the figure's box is centred on the canvas (whole pixels).
// 3. LIGHT. Every figure is lit from the top left and falls dark to the bottom right:
//    where the diagonal brightness ramp is weaker than LIGHT_CORR, one is added.
//
// The source is always the untouched backup, so running it again gives the same result.
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const fs = require('fs');
const path = require('path');

const SRC = path.resolve(__dirname, '_orig_before_normalize');
const OUT = path.resolve(__dirname, '../../assets/images/icons');
const N = 48; // canvas; the art is a 24-grid drawn at 2x
const TARGET = 18; // E every icon is scaled towards (24-grid units)
const MIN_K = 0.8, MAX_UP = 1.15;
const MAX_SIDE = 23; // the longest side never exceeds this (24-grid units)
const LIGHT_CORR = -0.30; // brightness vs. top-left→bottom-right position

const check = process.argv.includes('--check');

function stats(d) {
  let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1, a = 0;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    if (d[(y * N + x) * 4 + 3] > 128) { a++; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  }
  const u = 24 / N;
  const w = (x1 - x0 + 1) * u, h = (y1 - y0 + 1) * u, area = a * u * u;
  return { x0, y0, x1, y1, w, h, area, E: 0.5 * Math.sqrt(w * h) + 0.5 * Math.sqrt(area) };
}

function corr(d) {
  const pts = []; let sx = 0, sy = 0;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = (y * N + x) * 4;
    if (d[i + 3] > 128) { pts.push([x, y, 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]]); sx += x; sy += y; }
  }
  const cx = sx / pts.length, cy = sy / pts.length;
  const ps = pts.map(([x, y, l]) => [(x - cx + y - cy) / Math.SQRT2, l]);
  const md = ps.reduce((s, p) => s + p[0], 0) / ps.length, ml = ps.reduce((s, p) => s + p[1], 0) / ps.length;
  let c = 0, vd = 0, vl = 0;
  for (const [dd, l] of ps) { c += (dd - md) * (l - ml); vd += (dd - md) ** 2; vl += (l - ml) ** 2; }
  return { r: c / Math.sqrt(vd * vl || 1), cx, cy };
}

function shade(d, g, cx, cy) {
  let m = 0;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) if (d[(y * N + x) * 4 + 3] > 128) m = Math.max(m, Math.abs(x - cx + y - cy) / Math.SQRT2);
  const out = new Uint8ClampedArray(d);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = (y * N + x) * 4;
    if (d[i + 3] === 0) continue;
    const l = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    if (l < 60) continue; // the dark outline stays as drawn
    const f = -g * ((x - cx + y - cy) / Math.SQRT2 / (m || 1)); // + at the top left
    for (let k = 0; k < 3; k++) out[i + k] = f >= 0 ? d[i + k] + (255 - d[i + k]) * f : d[i + k] * (1 + f);
  }
  return out;
}

(async () => {
  const files = fs.readdirSync(SRC).filter((f) => f.endsWith('.webp')).sort();
  const report = [];
  for (const f of files) {
    const img = await loadImage(path.join(SRC, f));
    const c0 = createCanvas(N, N), g0 = c0.getContext('2d');
    g0.drawImage(img, 0, 0, N, N);
    const d0 = g0.getImageData(0, 0, N, N).data;
    const s = stats(d0);
    const longest = Math.max(s.w, s.h);
    let k = Math.max(MIN_K, Math.min(Math.min(MAX_UP, MAX_SIDE / longest), TARGET / s.E));
    if (Math.abs(k - 1) < 0.04) k = 1;

    // resample the figure's box, centre it
    const bw = s.x1 - s.x0 + 1, bh = s.y1 - s.y0 + 1;
    const tw = Math.max(1, Math.round(bw * k)), th = Math.max(1, Math.round(bh * k));
    const c1 = createCanvas(N, N), g1 = c1.getContext('2d');
    g1.imageSmoothingEnabled = k !== 1 ? true : false;
    g1.imageSmoothingQuality = 'high';
    g1.drawImage(c0, s.x0, s.y0, bw, bh, Math.round((N - tw) / 2), Math.round((N - th) / 2), tw, th);
    let d1 = g1.getImageData(0, 0, N, N).data;

    // light from the top left
    const L = corr(d1);
    let lit = 0;
    if (L.r > LIGHT_CORR) {
      let lo = 0, hi = 0.9;
      for (let it = 0; it < 14; it++) {
        const mid = (lo + hi) / 2;
        if (corr(shade(d1, mid, L.cx, L.cy)).r > LIGHT_CORR) lo = mid; else hi = mid;
      }
      lit = hi;
      d1 = shade(d1, lit, L.cx, L.cy);
    }
    const after = stats(d1);
    report.push({ f, k, lit, before: s.E, after: after.E, rb: L.r, ra: corr(d1).r });
    if (!check) {
      const im = g1.createImageData(N, N); im.data.set(d1); g1.putImageData(im, 0, 0);
      fs.writeFileSync(path.join(OUT, f), c1.toBuffer('image/webp', 100));
    }
  }
  const sd = (a) => { const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length); };
  console.log('E spread  before', sd(report.map((r) => r.before)).toFixed(2), ' after', sd(report.map((r) => r.after)).toFixed(2));
  console.log('light r   before', report.filter((r) => r.rb > LIGHT_CORR).length, 'icons too flat; after', report.filter((r) => r.ra > LIGHT_CORR + 0.03).length);
  console.log('scaled', report.filter((r) => r.k !== 1).length, 'of', report.length, check ? '(check only)' : '(written)');
})();
