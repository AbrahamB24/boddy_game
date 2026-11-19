// node apply_globe_crate.js — writes globe (variant A) and crate (variant C), gold, as 48x48 webp.
const path = require('path'), fs = require('fs'), os = require('os');
process.argv[2] = path.join(os.tmpdir(), 'globe_crate_unused.html'); process.argv[3] = '';
const { gA, cC } = require('./build_round7.js');
const { cv } = require('./build_round3.js');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const OUT = path.resolve(__dirname, '../../../assets/images/icons');
(async () => {
  for (const [key, fn] of [['globe', gA], ['crate', cC]]) {
    const c = cv(); fn('gold')(c);
    const img = await loadImage(c.render());
    const cvs = createCanvas(48, 48), g = cvs.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
    fs.writeFileSync(path.join(OUT, key + '.webp'), cvs.toBuffer('image/webp', 100));
  }
  console.log('done');
})();
