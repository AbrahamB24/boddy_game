// Stands the game's real baked monsters on the fountain bases (tool/blender/fountain_mockups.py), turned to stone.
//   node tool/icons/fountain_compose.js docs/renders/mockups/fountains
const {createCanvas, loadImage} = require('@napi-rs/canvas');
const fs = require('fs'), path = require('path');
const dir = process.argv[2] || '../../docs/renders/mockups/fountains';
const MON = path.join(__dirname, '..', '..', 'assets', 'images', 'monsters');
const meta = JSON.parse(fs.readFileSync(path.join(dir, 'slots.json'), 'utf8'));

async function sprite(mon, view) {
  const names = view === 'front' ? ['front_calm', 'front_idle'] : [view + '_calm', view + '_idle'];
  let file = null;
  for (const n of names) { const f = path.join(MON, mon, n + '.webp'); if (fs.existsSync(f)) { file = f; break; } }
  if (!file) throw new Error('no sprite ' + mon + ' ' + view);
  const im = await loadImage(file);
  const fw = im.width / 8, fh = im.height / (im.width > 3000 ? 5 : 4);      // frame 0 = top-left (calm sheets 8x5, idle sheets 8x4)
  const c = createCanvas(fw, fh); const g = c.getContext('2d'); g.drawImage(im, 0, 0, fw, fh, 0, 0, fw, fh);
  const d = g.getImageData(0, 0, fw, fh); const p = d.data;
  let x0 = fw, y0 = fh, x1 = 0, y1 = 0;
  for (let y = 0; y < fh; y++) for (let x = 0; x < fw; x++) {
    const i = (y * fw + x) * 4;
    if (p[i + 3] < 170) { p[i + 3] = 0; continue; }          // drop the baked shadow
    p[i + 3] = 255;
    // stone: luminance through a warm grey ramp, a little speckle, some extra contrast
    const l = (0.299 * p[i] + 0.587 * p[i + 1] + 0.114 * p[i + 2]) / 255;
    let t = Math.min(1, Math.max(0, (l - 0.5) * 1.25 + 0.5));
    const n = ((x * 7 + y * 13) % 11) / 11 - 0.5;            // fine speckle
    t = Math.min(1, Math.max(0, t + n * 0.07));
    p[i] = 92 + t * 138; p[i + 1] = 88 + t * 134; p[i + 2] = 80 + t * 124;
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  g.putImageData(d, 0, 0);
  return {c, x0, y0, w: x1 - x0 + 1, h: y1 - y0 + 1};
}

(async () => {
  const done = [];
  for (const n of Object.keys(meta).map(Number).sort((a, b) => a - b)) {
    const m = meta[n]; const base = await loadImage(path.join(dir, `base_${String(n).padStart(2, '0')}.png`));
    const c = createCanvas(base.width, base.height); const g = c.getContext('2d'); g.drawImage(base, 0, 0);
    const slots = m.slots.slice().sort((a, b) => a.foot[1] - b.foot[1]);
    for (const s of slots) {
      const sp = await sprite(s.mon, s.view);
      const H = s.height * s.px_per_h, sc = H / sp.h, W = sp.w * sc;
      const fx = s.foot[0], fy = s.foot[1];
      g.save(); g.fillStyle = 'rgba(0,0,0,0.16)'; g.beginPath(); g.ellipse(fx, fy, W * 0.3, W * 0.08, 0, 0, Math.PI * 2); g.fill(); g.restore();
      g.drawImage(sp.c, sp.x0, sp.y0, sp.w, sp.h, fx - W / 2, fy - H + H * 0.04, W, H);
    }
    const out = path.join(dir, `fountain_${String(n).padStart(2, '0')}.png`);
    fs.writeFileSync(out, c.toBuffer('image/png')); done.push([n, m.name, out, c.width, c.height]);
  }
  // overview 2 x 5, one common scale
  const cw = 420, ch = 400, f = 0.52;
  const o = createCanvas(cw * 5, ch * 2); const g = o.getContext('2d');
  g.fillStyle = '#cde2be'; g.fillRect(0, 0, o.width, o.height); g.font = 'bold 20px sans-serif'; g.fillStyle = '#000';
  for (const [n, name, out] of done) {
    const im = await loadImage(out); const i = n - 1; const x = (i % 5) * cw, y = Math.floor(i / 5) * ch;
    const w = im.width * f, h = im.height * f;
    g.drawImage(im, x + (cw - w) / 2, y + ch - h, w, h); g.fillText(`${n}  ${name}`, x + 8, y + 24);
  }
  fs.writeFileSync(path.join(dir, 'uebersicht.png'), o.toBuffer('image/png'));
  console.log('ok', done.length);
})();
