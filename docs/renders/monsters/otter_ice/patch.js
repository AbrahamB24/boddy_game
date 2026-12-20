const fs=require('fs');
const WH=`function whiskers(c,J,t){
 c.save();c.lineCap='round';
 J.whisk.forEach((w,i)=>{const sw=Math.sin(t*.0016+i*1.3)*2.4+Math.sin(t*.0043+i*2.1)*.9,tx=w.q[0]+sw*.5,ty=w.q[1]+sw,cx=w.c[0]+sw*.25,cy=w.c[1]+sw*.2;
  const g=c.createLinearGradient(w.p[0],w.p[1],tx,ty);g.addColorStop(0,'rgba(250,252,255,.95)');g.addColorStop(.7,'rgba(240,248,255,.8)');g.addColorStop(1,'rgba(235,246,255,.12)');
  c.strokeStyle='rgba(200,225,245,.22)';c.lineWidth=2.4;c.beginPath();c.moveTo(w.p[0],w.p[1]);c.quadraticCurveTo(cx,cy,tx,ty);c.stroke();
  c.strokeStyle=g;c.lineWidth=1.05;c.beginPath();c.moveTo(w.p[0],w.p[1]);c.quadraticCurveTo(cx,cy,tx,ty);c.stroke();});
 c.restore();}
`;
const SPLIT="for(const s of ['s1','s2']){const J=D[s].json;J.whisk=J.items.filter(i=>i.k=='w');J.items=J.items.filter(i=>i.k!='w');}\n";
// ice_mockup template
let t=fs.readFileSync('template.html','utf8');
t=t.replace("const W=660,H=540,R=Math.random;","const W=660,H=540,R=Math.random;\n"+SPLIT+WH);
t=t.replace("for(const it of J.items){for(const q of [it.p,it.q,it.a1,it.a2]){","for(const it of [...J.items,...J.whisk]){for(const q of [it.p,it.q,it.a1,it.a2]){");
t=t.replace(" cb.drawImage(nof,0,0);\n rime(cb,J,t);"," cb.drawImage(nof,0,0);\n whiskers(cb,J,t);\n rime(cb,J,t);");
fs.writeFileSync('template.html',t);
// alternatives template
let a=fs.readFileSync('alt_template.html','utf8');
a=a.replace("const W=440,H=360,R=Math.random;","const W=440,H=360,R=Math.random;\n"+SPLIT+WH);
a=a.replace("let x0=170,x1=520,y0=300,y1=560;for(const i of it){","let x0=170,x1=520,y0=300,y1=560;for(const i of [...it,...J.whisk]){");
a=a.replace(" crest.sort((a,b)=>a.x-b.x);"," crest.sort((a,b)=>a.x-b.x);crest.push({x:tp.x-14,y:tp.y});");
a=a.replace("c.drawImage(imgs[stage],0,0);k.s.draw(c,now,dt,k.st,A);","c.drawImage(imgs[stage],0,0);whiskers(c,D['s'+stage].json,now);k.s.draw(c,now,dt,k.st,A);");
fs.writeFileSync('alt_template.html',a);
