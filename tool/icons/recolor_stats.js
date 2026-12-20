// Stat-only colour variants (user 2026-12-05: "als Stat sind sie farbig, nicht golden").
// The gold UI icons (hammer, medical, crate, backpack, statSpeed, statTrade, statCatch)
// stay as they are everywhere else; the creature stat rows read statc_<stat>.webp.
//   node recolor_stats.js [previewPath]
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const fs = require('fs'), path = require('path');
const DIR = path.resolve(__dirname, '../../assets/images/icons');
// [source, output, hue shift deg, saturation x, lightness x]
const JOBS = [
  ['statSpeed', 'statc_speed', 160, 1.0, 1.0],     // gold chevrons -> cyan
  ['statCatch', 'statc_catch', 200, 1.3, 1.0],     // tan net -> purple-ish
  ['hammer', 'statc_construction', -20, 1.0, 1.0], // gold handle -> orange/brown
  ['medical', 'statc_medicine', -42, 1.25, 0.95],  // gold cross -> red
  ['statTrade', 'statc_trade', 215, 1.0, 1.0],     // gold scales -> blue
  ['crate', 'statc_logistics', -22, 0.55, 0.72], // gold chest -> wood brown
];
function rgb2hsl(r, g, b) { r/=255; g/=255; b/=255; const mx=Math.max(r,g,b), mn=Math.min(r,g,b); let h=0, s=0; const l=(mx+mn)/2;
  if (mx!==mn) { const d=mx-mn; s=l>0.5?d/(2-mx-mn):d/(mx+mn); h=mx===r?(g-b)/d+(g<b?6:0):mx===g?(b-r)/d+2:(r-g)/d+4; h*=60; } return [h,s,l]; }
function hsl2rgb(h, s, l) { h=((h%360)+360)%360/360; if (s===0) return [l*255,l*255,l*255];
  const q=l<0.5?l*(1+s):l+s-l*s, p=2*l-q; const f=(t)=>{ t=(t+1)%1; if(t<1/6)return p+(q-p)*6*t; if(t<1/2)return q; if(t<2/3)return p+(q-p)*(2/3-t)*6; return p; };
  return [f(h+1/3)*255, f(h)*255, f(h-1/3)*255]; }
(async () => {
  const sheet = createCanvas(JOBS.length * 200, 100), sg = sheet.getContext('2d');
  sg.fillStyle = '#2d6b4a'; sg.fillRect(0, 0, sheet.width, sheet.height); sg.imageSmoothingEnabled = false;
  let i = 0;
  for (const [src, out, dh, ds, dl] of JOBS) {
    const im = await loadImage(path.join(DIR, src + '.webp'));
    const c = createCanvas(im.width, im.height), g = c.getContext('2d'); g.drawImage(im, 0, 0);
    const id = g.getImageData(0, 0, c.width, c.height), d = id.data;
    for (let p = 0; p < d.length; p += 4) {
      if (d[p + 3] === 0) continue;
      const [h, s, l] = rgb2hsl(d[p], d[p + 1], d[p + 2]);
      if (s < 0.18) continue; // outlines / greys stay
      const [r, gg, b] = hsl2rgb(h + dh, Math.min(1, s * ds), Math.min(1, l * dl));
      d[p] = r; d[p + 1] = gg; d[p + 2] = b;
    }
    g.putImageData(id, 0, 0);
    fs.writeFileSync(path.join(DIR, out + '.webp'), c.toBuffer('image/webp', 100));
    sg.drawImage(await loadImage(path.join(DIR, src + '.webp')), i * 200 + 2, 2, 96, 96);
    sg.drawImage(c, i * 200 + 102, 2, 96, 96); i++;
  }
  if (process.argv[2]) fs.writeFileSync(process.argv[2], sheet.toBuffer('image/png'));
})();
