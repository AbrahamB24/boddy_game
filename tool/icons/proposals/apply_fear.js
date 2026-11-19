// node apply_fear.js <out.webp>  — the fear icon: white person with a calm zigzag line left and right.
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, bust } = require('./build_round3.js');

function zig(c, cx, y0, y1, amp, step, ramp, tone = 4) {
  let px = null;
  for (let y = y0, k = 0; y <= y1; y += step, k++) {
    const x = cx + (k % 2 ? amp : -amp);
    if (px) c.line(px[0], px[1], x, y, ramp, tone);
    px = [x, y];
  }
}
const c = cv();
bust(c, 12, 8.5, 3.4, 'ice', 22);
for (const cx of [4.5, 19.5]) zig(c, cx, 6, 16, 1, 2.5, 'ice');
(async () => {
  const img = await loadImage(c.render());
  const cvs = createCanvas(48, 48), g = cvs.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
  fs.writeFileSync(process.argv[2], cvs.toBuffer('image/webp', 100));
})();
