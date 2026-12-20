// node apply_carry.js — the Carry stat's leather backpack -> assets/images/icons/statc_carry.webp
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, minus, ring, thick } = require('./engine.js');
const c = cv();
c.shape(ell(12, 15, 7.6, 7.4), 'leather', 'orb');                 // body
c.shape(minus(ring(12, 5.2, 3.6, 1.9), rect(0, 5.2, 24, 24)), 'leatherd', 'orb'); // top handle
c.shape(rect(6, 7.5, 18, 10.5), 'leather', 'vert');                // flap
c.shape(rect(6, 10, 18, 11.2), 'leatherd', 'flat');
c.shape(rect(8, 14.5, 16, 20), 'leatherd', 'vert');                // front pocket
c.shape(rect(8, 14.5, 16, 15.6), 'leather', 'flat');
c.px(12, 12.5, 'gold', 3); c.px(11, 12.5, 'gold', 3);              // buckle
c.shape(thick(5.5, 12, 5.5, 19, 1.8), 'leatherd', 'vert');         // side straps
c.shape(thick(18.5, 12, 18.5, 19, 1.8), 'leatherd', 'vert');
(async () => {
  const img = await loadImage(c.render());
  const o = createCanvas(48, 48), g = o.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
  const dest = path.resolve(__dirname, '../../../assets/images/icons/statc_carry.webp');
  fs.writeFileSync(dest, o.toBuffer('image/webp', 95));
  const p = createCanvas(120, 120), pg = p.getContext('2d'); pg.fillStyle = '#4a3f9a'; pg.fillRect(0, 0, 120, 120); pg.imageSmoothingEnabled = false; pg.drawImage(o, 10, 10, 100, 100);
  fs.writeFileSync('C:/Users/hirschi/AppData/Local/Temp/claude/s/663750711686/scratchpad/pack2.png', p.toBuffer('image/png'));
})();
