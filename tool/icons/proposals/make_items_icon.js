// node make_items_icon.js — the Bag's "Items" drawer icon: a golden potion flask.
const fs = require('fs');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { cv, rect, poly, ell } = require('./engine.js');
(async () => {
  const c = cv();
  c.shape(ell(12, 15, 8.2, 7.6), 'gold', 'orb');          // belly
  c.shape(rect(9.5, 5, 13.5, 9), 'gold', 'vert');         // neck
  c.shape(rect(8.5, 4, 14.5, 5), 'goldl', 'vert');        // lip
  c.shape(rect(10, 1, 13, 3.4), 'wood', 'diag');          // cork
  c.shape(poly([[5, 15], [19, 15], [18, 19], [15, 21.5], [9, 21.5], [6, 19]]), 'orange', 'vert'); // liquid
  c.shape(ell(8.6, 12.6, 1.5, 2.2), 'goldl', 'flat', 0.3); // glint
  const im = await loadImage(c.render());
  const o = createCanvas(160, 160), g = o.getContext('2d');
  g.imageSmoothingEnabled = false;
  g.drawImage(im, 0, 0, 160, 160);
  fs.writeFileSync('../../../assets/images/icons/bag_items.webp', o.toBuffer('image/webp', 100));
})();
