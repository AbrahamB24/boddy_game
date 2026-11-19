// node apply_house.js <iconsDir> — rewrites house.webp (Fachwerk, only outer posts + door) and grass.webp (same in gold).
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv } = require('./engine.js');
const R3 = require('./build_round3.js');
const out = async (key, fn) => {
  const c = cv(); fn(c);
  const img = await loadImage(c.render());
  const cvs = createCanvas(48, 48), g = cvs.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
  fs.writeFileSync(path.join(process.argv[2], key + '.webp'), cvs.toBuffer('image/webp', 100));
};
(async () => {
  const d = R3.design('house', 2);
  await out('house', (c) => d(c));
  await out('grass', (c) => { d(c); R3.tint(c, 'gold', R3.LIGHT1); });
})();
