const fs=require('fs');let t=fs.readFileSync('template.html','utf8').replace(/\r\n/g,'\n');
const rep=(a,b)=>{if(!t.includes(a))throw new Error('missing '+a.slice(0,60));t=t.replace(a,()=>b)};
// styles
const ORA={pc:[[255,225,130,.55],[255,140,35,.5],[190,45,12]],sc:['rgba(240,60,10,.5)','rgba(255,135,30,.62)','rgba(255,215,110,.66)','rgba(255,248,205,.5)'],tc:['rgba(240,60,10,.5)','rgba(255,140,30,.62)','rgba(255,225,130,.7)'],gc:['rgba(255,170,60,','rgba(255,80,10,0)']};
const BLU={pc:[[215,240,255,.6],[80,160,255,.5],[30,55,200]],sc:['rgba(30,60,220,.5)','rgba(70,140,255,.62)','rgba(160,215,255,.66)','rgba(235,248,255,.5)'],tc:['rgba(30,60,220,.5)','rgba(80,150,255,.62)','rgba(200,235,255,.7)'],gc:['rgba(110,170,255,','rgba(30,60,200,0)']};
const RED={pc:[[255,205,100,.6],[255,95,25,.55],[140,20,5]],sc:ORA.sc,tc:ORA.tc,gc:['rgba(255,110,30,','rgba(200,30,5,0)']};
const S=`const STYLES={
 mix:{n:'Mischung',sheetA:.7,sheetH:.36,soft:true,rate:1,psize:1,rise:1,tailA:.75,tailRate:1,glow:.38,${'pal'}:0},
 glut:{n:'Glut',sheetA:0,sheetH:.3,soft:true,rate:2.4,psize:.62,rise:.6,tailA:0,tailRate:1.8,glow:.62,pal:2},
 lod:{n:'Lodernd',sheetA:.95,sheetH:.62,soft:true,rate:.45,psize:1,rise:1,tailA:1,tailRate:.4,glow:.3,pal:0},
 zung:{n:'Zungen',sheetA:.9,sheetH:.52,soft:false,rate:.5,psize:.8,rise:1,tailA:.9,tailRate:.5,glow:.3,pal:0},
 blau:{n:'Blaues Feuer',sheetA:.7,sheetH:.36,soft:true,rate:1,psize:1,rise:1,tailA:.75,tailRate:1,glow:.38,pal:1},
 spur:{n:'Funkenregen',sheetA:.35,sheetH:.22,soft:true,rate:1.3,psize:.45,rise:1.5,tailA:.35,tailRate:1.6,glow:.45,pal:0}};
const PALS=${JSON.stringify([ORA,BLU,RED])};
let ST=STYLES.mix, PAL=PALS[0];
`;
rep("let SOFT=true,SHEETH=.36;","let SOFT=true,SHEETH=.36;\n"+S);
// parametrise
rep("const lay=SOFT?[[1.0,'rgba(240,60,10,.5)',4.2,.55,.75,0],[.78,'rgba(255,135,30,.62)',5.6,.8,.7,.3],[.52,'rgba(255,215,110,.66)',7.0,1.1,.65,.6],[.28,'rgba(255,248,205,.5)',8.5,1.4,.6,.15]]",
"if(ST.sheetA<=0)return;SOFT=ST.soft;SHEETH=ST.sheetH;\n const lay=SOFT?[[1.0,PAL.sc[0],4.2,.55,.75,0],[.78,PAL.sc[1],5.6,.8,.7,.3],[.52,PAL.sc[2],7.0,1.1,.65,.6],[.28,PAL.sc[3],8.5,1.4,.6,.15]]");
rep("c.globalAlpha=.7; c.filter='blur(2.6px)';","c.globalAlpha=ST.sheetA; c.filter='blur(2.6px)';");
rep("let col; if(a<.25){col=[255,225,130,.55]}else if(a<.55){col=[255,140,35,.5]}else{col=[190,45,12,.4*(1-a)*2.2]}",
"let col; if(a<.25){col=PAL.pc[0]}else if(a<.55){col=PAL.pc[1]}else{col=[PAL.pc[2][0],PAL.pc[2][1],PAL.pc[2][2],.4*(1-a)*2.2]}");
rep("g.addColorStop(0,'rgba(255,170,60,.38)');g.addColorStop(1,'rgba(255,80,10,0)');","g.addColorStop(0,PAL.gc[0]+ST.glow+')');g.addColorStop(1,PAL.gc[1]);");
rep("c.globalAlpha=.75;c.filter='blur(2px)';\n const lay=[[1,1,'rgba(240,60,10,.5)',0],[.76,.7,'rgba(255,140,30,.62)',.4],[.5,.45,'rgba(255,225,130,.7)',.9]];",
"if(ST.tailA<=0)return;c.globalAlpha=ST.tailA;c.filter='blur(2px)';\n const lay=[[1,1,PAL.tc[0],0],[.76,.7,PAL.tc[1],.4],[.5,.45,PAL.tc[2],.9]];");
rep("let n=dt*60*7.5*(1+boostv*.9);","let n=dt*60*7.5*ST.rate*(1+boostv*.9);");
rep("vy:(.38+R()*.55)*(.8+.4*swell)*pxu*(1+boostv*.5),r:(.045+R()*.05)*pxu","vy:(.38+R()*.55)*(.8+.4*swell)*pxu*ST.rise*(1+boostv*.5),r:(.045+R()*.05)*pxu*ST.psize");
rep("let n=rate*dt*60*heavy*.7;","let n=rate*dt*60*heavy*.7*(k==='tail'?ST.tailRate:1);");
// UI
rep("<button id=\"bw\">Wind</button>","<button id=\"bw\">Wind</button><br><span id=\"styles\"></span>");
rep("sel('bw',",`{const box=document.getElementById('styles');for(const k of Object.keys(STYLES)){const b=document.createElement('button');b.textContent=STYLES[k].n;if(k==='mix')b.className='on';b.onclick=()=>{ST=STYLES[k];PAL=PALS[ST.pal];parts.length=0;for(const x of box.children)x.classList.remove('on');b.classList.add('on');};box.appendChild(b);}}
sel('bw',`);
fs.writeFileSync('template.html',t);
