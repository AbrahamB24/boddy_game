const fs = require('fs');
let t = fs.readFileSync('template.html', 'utf8').replace(/\r\n/g, '\n');
const cut = (from, to, repl) => { const a = t.indexOf(from), b = t.indexOf(to, a); if (a < 0 || b < 0) throw new Error('cut ' + from.slice(0, 40)); t = t.slice(0, a) + repl + t.slice(b); };
const rep = (a, b) => { if (!t.includes(a)) throw new Error('missing ' + a.slice(0, 60)); t = t.replace(a, () => b); };
rep('<button id="bi" class="on">Ruhe / Brüllen</button><button id="ba">Angriff</button><button id="bl" class="on">Wechselnd</button>',
    '<button id="bc">Grundbewegung</button><button id="bi">Spezial (Idle)</button><button id="ba">Angriff</button><button id="bl" class="on">Wie im Spiel</button>');
cut("const names=D.names, NI=16, NA=12;", "function anc(fi,k)", `const names=D.names; let mode='loop', wind=false, fireOn=true;
const sel=(id,fn)=>document.getElementById(id).onclick=fn;
const MB={calm:'bc',idle:'bi',attack:'ba',loop:'bl'};
function setm(m){mode=m;for(const k in MB)document.getElementById(MB[k]).classList.remove('on');document.getElementById(MB[m]).classList.add('on');}
sel('bc',()=>setm('calm'));sel('bi',()=>setm('idle'));sel('ba',()=>setm('attack'));sel('bl',()=>setm('loop'));
sel('bf',e=>{fireOn=!fireOn;e.target.classList.toggle('on',fireOn)});sel('bw',e=>{wind=!wind;e.target.classList.toggle('on',wind)});
// clips: [frames, ms per frame, first global index]. calm = constant soft base loop, idle = the special that plays now and then
const CLIPS={calm:[32,104,0],idle:[16,140,32],attack:[12,83,48]};
let clip='calm', cs=0, nCalm=2, lastMode='';
function seq(t){
 if(lastMode!==mode){lastMode=mode;cs=t;clip=mode==='loop'?'calm':mode;nCalm=2+Math.floor(Math.random()*2);}
 let [n,ms,off]=CLIPS[clip]; let f=(t-cs)/ms;
 if(f>=n){cs+=n*ms;f-=n;
  if(mode==='loop'){if(clip==='calm'){if(--nCalm<=0)clip='idle';}else{clip='calm';nCalm=2+Math.floor(Math.random()*2);}}
  [n,ms,off]=CLIPS[clip];if(f>=n)f=0;}
 const i=Math.floor(f),m=f-i;
 return [i+off,(i+1<n?i+1:0)+off,m,clip,i];}
`);
rep("function frame2(now){", "let CL='calm',CI=0;\nfunction frame2(now){");
rep("const [a,b,m]=seq(t);", "const [a,b,m,cl,ci]=seq(t);CL=cl;CI=ci;");
cut(" const fi=a%NI, ra=", " boost+=", " const ra=(cl==='idle'&&D.stage===2&&ci>=4&&ci<=10)||(cl==='attack'&&ci>=3&&ci<=8)?1:0;\n");
fs.writeFileSync('template.html', t);
let b = fs.readFileSync('build_mockup.js', 'utf8');
b = b.replace(/const names=\[\];.*\n/, "const names=[];for(let i=0;i<32;i++)names.push('c_calm_'+(i/32).toFixed(4));for(let i=0;i<16;i++)names.push('f_idle_'+(i/16).toFixed(4));for(let i=0;i<12;i++)names.push('f_attack_'+(i/12).toFixed(4));\n");
b = b.replace(/const an=JSON\.parse\([^\n]*\n/, "const anF=JSON.parse(fs.readFileSync(path.join(root,NF,'f_anchors.json'))),anC=JSON.parse(fs.readFileSync(path.join(root,NF,'c_anchors.json')));\nconst an={};for(const k in anC)an['c_'+k]=anC[k];for(const k in anF)an['f_'+k]=anF[k];\n");
b = b.replace("path.join(root,OLD,'f_'+n+'.png')", "path.join(root,NF,n+'.png')").replace("path.join(root,NF,'f_'+n+'.png')", "path.join(root,NF,n+'.png')");
b = b.replace("left:st===2?'Jetzt: Voxel-Flammen':'Körper ohne Feuer'", "left:'Körper ohne Feuer',stage:st");
fs.writeFileSync('build_mockup.js', b);
