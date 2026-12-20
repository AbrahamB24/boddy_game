// node tool/frog_nature/build_mockup.js <dir with frog_s*_{view}.png + frog_s*_nature.json>
// -> <dir>/nature_mockup.html : voxel body + realistic live-drawn nature layer (leaves, moss, flowers, crystals, vines)
const fs = require('fs'), path = require('path');
const dir = process.argv[2];
const views = ['front', 'q', 'side', 'back'];
const data = {};
for (let st = 0; st < 3; st++) {
  const j = JSON.parse(fs.readFileSync(path.join(dir, `frog_s${st}_nature.json`)));
  data[st] = { size: j.size, views: {} };
  for (const v of views) {
    const png = fs.readFileSync(path.join(dir, `frog_s${st}_${v}.png`)).toString('base64');
    data[st].views[v] = { img: 'data:image/png;base64,' + png, els: j.views[v] };
  }
}
const tpl = fs.readFileSync(path.join(__dirname, 'template.html'), 'utf8');
fs.writeFileSync(path.join(dir, 'nature_mockup.html'), tpl.replace('/*DATA*/', 'const DATA=' + JSON.stringify(data) + ';'));
console.log('wrote', path.join(dir, 'nature_mockup.html'));
