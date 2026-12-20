// Builds player_fire.html: baked tiger sheets + live "Glut" fire (JS port used in fire_mockup) driven by bake3_s*/fire.json
const fs=require('fs');
const tpl=fs.readFileSync('fire_mockup/template.html','utf8').replace(/\r\n/g,'\n');
const a=tpl.indexOf('// emitters:'), b=tpl.indexOf('let tprev=performance.now()');
const lib=tpl.slice(a,b);
const FIRE={};for(const s of [0,1,2])FIRE[s]=JSON.parse(fs.readFileSync(`bake3_s${s}/fire.json`,'utf8'));
const html=`<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Tiger – Player mit Live-Feuer</title>
<style>body{margin:0;background:#17110e;color:#e9d9c4;font:14px system-ui,sans-serif;text-align:center}
canvas{background:radial-gradient(ellipse at 50% 85%,#3a2a22,#1a120f 70%);border-radius:10px;margin-top:8px}
button{background:#3a2a22;color:#e9d9c4;border:1px solid #6b4d3c;border-radius:6px;padding:7px 12px;margin:3px;cursor:pointer}button.on{background:#b4561e}#st{opacity:.7;margin:6px}</style></head><body>
<div id="st"></div><canvas id="b" width="840" height="672"></canvas><div id="r1"></div><div id="r2"></div><div id="r3"></div>
<script>
const FIRE=${JSON.stringify(FIRE)};
const DIR={0:'bake3_s0',1:'bake3_s1',2:'bake3_s2'};
const CL={calm:[40,12,true],idle:[40,12,false],attack:[26,16,false],hurt:[10,14,false]};
const INT=[.45,.7,1.0],HR=[.36,.38,.31];
const SC=1.5,FW=560,FH=448;
const D={anch:[],fire:1,headR:.31,stage:2,w:FW,h:FH};
let stage=2,view='front',clip='calm',t0=performance.now(),nextSpecial=0,wind=false,fireOn=true,cache={};
const cb=document.getElementById('b').getContext('2d');
const img=(s,v,c)=>{const k=s+v+c;if(!cache[k]){cache[k]=new Image();cache[k].src=DIR[s]+'/'+v+'_'+c+'.webp';}return cache[k];};
function setAnch(){const fr=FIRE[stage].views[view][clip];D.anch=fr.map(f=>{const o={};['c0','c1','c2','c3','c4','c5','c6','tail','head'].forEach((k,i)=>{const x=f[i*4],y=f[i*4+1];o[k+'_p']=[x,y];o[k+'_u']=[x+f[i*4+2],y+f[i*4+3]];});return o;});D.stage=stage;D.fire=INT[stage];D.headR=HR[stage];}
function set(c){clip=c;t0=performance.now();setAnch();}
function pt(a,b,m,k){const p=D.anch[a][k],q=D.anch[b][k];return [p[0]+(q[0]-p[0])*m,p[1]+(q[1]-p[1])*m];}
const gap=n=>n+3000+Math.random()*6000;
${lib}
let tprev=performance.now(),tt=0;
function frame(now){
 const dt=Math.min(.05,(now-tprev)/1000);tprev=now;tt+=dt*1000;
 const [n,fps,loop]=CL[clip];const im=img(stage,view,clip);
 if(im.complete&&im.naturalWidth){
  if(!nextSpecial)nextSpecial=gap(now);
  let f=(now-t0)*fps/1000;
  if(loop&&clip==='calm'&&f>=n){f-=n;t0+=n*1000/fps;if(now>=nextSpecial){set('idle');nextSpecial=gap(now);f=0;}}
  else if(!loop&&f>=n){set('calm');f=0;}
  const i=Math.floor(f)%n,m=f-Math.floor(f),j=(i+1<n)?i+1:(loop?0:i);
  const ci=Math.floor(f);
  const ra=(clip==='idle'&&stage===2&&ci>=4&&ci<=10)||(clip==='attack'&&ci>=3&&ci<=8)?1:0;
  boost+=(ra-boost)*Math.min(1,dt*8);
  cb.clearRect(0,0,840,672);
  if(fireOn){
   for(const p of parts)p.age+=dt;
   emit(dt,tt,i,j,m);
   for(let k=parts.length-1;k>=0;k--)if(parts[k].age>=parts[k].life)parts.splice(k,1);
   const line=crestLine(i,j,m);crestParticles(dt,line,tt,boost);drawCrest(cb,line,tt);drawTail(cb,i,j,m,tt);draw(cb,0,tt);
  }
  cb.drawImage(im,(i%8)*FW,Math.floor(i/8)*FH,FW,FH,0,0,840,672);
  if(fireOn){const ln=crestLine(i,j,m);const hp=pt(i,j,m,'head_p'),hu=pt(i,j,m,'head_u'),hpx=Math.hypot(hu[0]-hp[0],hu[1]-hp[1])/.1;crestGlow(cb,ln,tt,{x:hp[0],y:hp[1],r:D.headR*hpx});crestEmbers(dt,ln,boost);draw(cb,1,tt);}
  document.getElementById('st').textContent='Stufe '+(stage+1)+' · '+view+' · '+clip+' · Bild '+(i+1);
 }
 requestAnimationFrame(frame);
}
function row(id,items){const d=document.getElementById(id);d.innerHTML='';items.forEach(([l,fn,on])=>{const b=document.createElement('button');b.textContent=l;b.className=on?'on':'';b.onclick=()=>{fn();ui();};d.appendChild(b);});}
function ui(){
 row('r1',[0,1,2].map(s=>['Stufe '+(s+1),()=>{stage=s;parts.length=0;set('calm');},stage===s]));
 row('r2',[['Vorne',()=>{view='front';parts.length=0;set('calm');},view==='front'],['Hinten',()=>{view='back';parts.length=0;set('calm');},view==='back'],['Feuer '+(fireOn?'an':'aus'),()=>{fireOn=!fireOn;},fireOn],['Wind',()=>{wind=!wind;},wind]]);
 row('r3',[['Angriff',()=>set('attack'),0],['Treffer',()=>set('hurt'),0],['Spezial jetzt',()=>set('idle'),0]]);
}
ui();set('calm');requestAnimationFrame(frame);
</script></body></html>`;
fs.writeFileSync('player_fire.html',html);console.log(html.length);
