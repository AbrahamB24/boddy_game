const fs = require('fs');
let t = fs.readFileSync('template.html', 'utf8');
const i = t.indexOf("{const box=document.getElementById('styles')");
const j = t.indexOf("sel('bw',", i);
const blk = t.slice(i, j);
t = t.slice(0, i) + t.slice(j);
const k = t.lastIndexOf('requestAnimationFrame(frame);');
t = t.slice(0, k) + blk + '\n' + t.slice(k);
fs.writeFileSync('template.html', t);
