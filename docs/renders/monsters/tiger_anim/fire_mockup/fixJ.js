const fs = require('fs');
let b = fs.readFileSync('build_mockup.js', 'utf8');
b = b.replace(/const names=\[\];.*\n/, "const NF0=process.argv[2]===undefined||+process.argv[2]===2?'nofire':'nofire_s'+process.argv[2];\nconst list=(pre,n)=>fs.readdirSync(path.join(__dirname,'..',NF0)).filter(f=>f.startsWith(pre+'_')&&f.endsWith('.png')).map(f=>f.slice(0,-4)).sort().slice(0,n);\nconst names=[...list('c_calm',32),...list('f_idle',16),...list('f_attack',12)];\n");
fs.writeFileSync('build_mockup.js', b);
