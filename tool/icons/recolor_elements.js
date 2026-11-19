// Element icons for the Library rail (user 2026-11-17): fire in fire colours, the
// bolt lightning-yellow, the sprout's leaf tilted, drop + stone with more contrast.
// Patches the normalized icons AND the pre-normalize backup, so normalize_icons.js
// keeps the result.   node recolor_elements.js
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const fs = require('fs'), path = require('path');
const DIRS = [path.resolve(__dirname, '../../assets/images/icons'), path.resolve(__dirname, '_orig_before_normalize')];
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const ramp = (stops, l) => { // stops: [[pos,[r,g,b]]...]
  for (let i = 1; i < stops.length; i++) if (l <= stops[i][0]) {
    const [p0, c0] = stops[i - 1], [p1, c1] = stops[i];
    return lerp(c0, c1, (l - p0) / (p1 - p0 || 1));
  }
  return stops[stops.length - 1][1];
};
const lum = (r, g, b) => (0.299 * r + 0.587 * g + 0.114 * b) / 255;
const FIRE = [[0, hex('#4a0c06')], [0.25, hex('#a81e0c')], [0.5, hex('#e8401a')], [0.75, hex('#ff8a1f')], [1, hex('#ffe070')]];
const BOLT = [[0, hex('#5a4300')], [0.3, hex('#c79a08')], [0.6, hex('#f7d818')], [1, hex('#fffbc0')]];
const contrast = (v, k, add) => Math.max(0, Math.min(255, (v - 128) * k + 128 + add));

async function run(file, fn) {
  for (const dir of DIRS) {
    const p = path.join(dir, file + '.webp');
    if (!fs.existsSync(p)) continue;
    const img = await loadImage(p);
    const c = createCanvas(img.width, img.height), g = c.getContext('2d');
    g.drawImage(img, 0, 0);
    const id = g.getImageData(0, 0, c.width, c.height);
    fn(id, c, g);
    fs.writeFileSync(p, c.encodeSync('webp', 95));
    console.log('wrote', p);
  }
}
const mapPx = (id, f) => { const d = id.data; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 0) { const o = f(d[i], d[i + 1], d[i + 2], i); d[i] = o[0]; d[i + 1] = o[1]; d[i + 2] = o[2]; } };

(async () => {
  await run('flame', (id, c, g) => { mapPx(id, (r, gg, b) => ramp(FIRE, Math.pow(lum(r, gg, b), 0.9))); g.putImageData(id, 0, 0); });
  await run('bolt', (id, c, g) => { mapPx(id, (r, gg, b) => ramp(BOLT, lum(r, gg, b))); g.putImageData(id, 0, 0); });
  await run('drop', (id, c, g) => { mapPx(id, (r, gg, b) => [contrast(r, 1.45, 10), contrast(gg, 1.45, 14), contrast(b, 1.3, 14)]); g.putImageData(id, 0, 0); });
  await run('stone', (id, c, g) => { mapPx(id, (r, gg, b) => [contrast(r, 1.7, -4), contrast(gg, 1.7, -4), contrast(b, 1.7, -2)]); g.putImageData(id, 0, 0); });
  await run('sprout', (id, c, g) => {
    // tilt the whole picture 14 deg clockwise about its centre, nearest-neighbour (pixel art)
    const W = c.width, H = c.height, src = id.data, out = g.createImageData(W, H), a = 14 * Math.PI / 180;
    const cs = Math.cos(a), sn = Math.sin(a), cx = (W - 1) / 2, cy = (H - 1) / 2;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const dx = x - cx, dy = y - cy;
      const sx = Math.round(cs * dx + sn * dy + cx), sy = Math.round(-sn * dx + cs * dy + cy);
      if (sx < 0 || sy < 0 || sx >= W || sy >= H) continue;
      const si = (sy * W + sx) * 4, oi = (y * W + x) * 4;
      out.data[oi] = src[si]; out.data[oi + 1] = src[si + 1]; out.data[oi + 2] = src[si + 2]; out.data[oi + 3] = src[si + 3];
    }
    g.clearRect(0, 0, W, H); g.putImageData(out, 0, 0);
  });
})();
