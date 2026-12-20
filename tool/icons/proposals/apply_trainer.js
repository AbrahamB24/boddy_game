// node apply_trainer.js — the Trainer stat's whistle -> assets/images/icons/statTrainer.webp
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, ell, rect, poly, minus, ring, thick } = require('./engine.js');
const c = cv();
c.shape(rect(2.5, 9, 13, 14.5), 'gold', 'vert');                 // mouthpiece tube
c.shape(ell(15, 14, 6.4, 6.2), 'gold', 'orb');                   // round chamber
c.shape(ell(15, 14.4, 2.2, 2.2), 'black', 'flat');               // sound hole
c.shape(rect(11, 7.4, 15, 9.4), 'goldl', 'flat');                // top slot lip
c.shape(ring(19.5, 7, 2.8, 1.2), 'steel', 'orb');                // lanyard ring
c.shape(thick(2.5, 9, 13, 9, 1.4), 'goldl', 'flat');
(async () => {
  const img = await loadImage(c.render());
  const o = createCanvas(48, 48), g = o.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
  fs.writeFileSync(path.resolve(__dirname, '../../../assets/images/icons/statTrainer.webp'), o.toBuffer('image/webp', 95));
  const p = createCanvas(120, 120), pg = p.getContext('2d'); pg.fillStyle = '#4a3f9a'; pg.fillRect(0, 0, 120, 120); pg.imageSmoothingEnabled = false; pg.drawImage(o, 10, 10, 100, 100);
  fs.writeFileSync('C:/Users/hirschi/AppData/Local/Temp/claude/s/663750711686/scratchpad/trainer.png', p.toBuffer('image/png'));
})();
