// Builds tiger_fire_mockup.html: embeds the old voxel-fire frames, the fire-free frames and the per-frame anchors.
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const st=process.argv[2]===undefined?2:+process.argv[2];
const NF=st===2?'nofire':'nofire_s'+st, OLD=st===2?'vid':NF;
const TITLES=['Tiger Stufe 1 – Live-Feuer (Glut)','Tiger Stufe 2 – Live-Feuer (Glut)','Tiger Stufe 3 – Flammen als Live-Effekt statt Voxel'];
const NF0=process.argv[2]===undefined||+process.argv[2]===2?'nofire':'nofire_s'+process.argv[2];
const list=(pre,n)=>fs.readdirSync(path.join(__dirname,'..',NF0)).filter(f=>f.startsWith(pre+'_')&&f.endsWith('.png')).map(f=>f.slice(0,-4)).sort().slice(0,n);
const names=[...list('c_calm',32),...list('f_idle',16),...list('f_attack',12)];
const b64=f=>'data:image/png;base64,'+fs.readFileSync(f).toString('base64');
const anF=JSON.parse(fs.readFileSync(path.join(root,NF,'f_anchors.json'))),anC=JSON.parse(fs.readFileSync(path.join(root,NF,'c_anchors.json')));
const an={};for(const k in anC)an['c_'+k]=anC[k];for(const k in anF)an['f_'+k]=anF[k];
const D={w:392,h:313,names,old:names.map(n=>b64(path.join(root,NF,n+'.png'))),nofire:names.map(n=>b64(path.join(root,NF,n+'.png'))),anch:names.map(n=>an[n]),title:TITLES[st],left:'Körper ohne Feuer',stage:st,fire:[.45,.7,1][st],headR:[.36,.38,.31][st]};
const html=fs.readFileSync(path.join(__dirname,'template.html'),'utf8').replace('__DATA__',JSON.stringify(D));
fs.writeFileSync(path.join(__dirname,st===2?'tiger_fire_mockup.html':'tiger_fire_mockup_s'+st+'.html'),html);
console.log('ok',(html.length/1e6).toFixed(1)+' MB', names.every((n,i)=>D.anch[i]));
