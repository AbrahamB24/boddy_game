const fs = require('fs');
let t = fs.readFileSync('template.html', 'utf8').replace(/\r\n/g, '\n');
const rep = (a, b) => { if (!t.includes(a)) throw new Error('missing ' + a.slice(0, 60)); t = t.replace(a, () => b); };
rep('layer:R()<.8?0:1,ember:false', 'layer:0,ember:false');
rep('sw:.05*pxu,layer:1,ember:true', 'sw:.05*pxu,layer:0,ember:true');
rep('function crestGlow(c,line,t){', 'function crestGlow(c,line,t,hd){');
rep("const g=c.createRadialGradient(p.x*SC,p.y*SC,0,p.x*SC,p.y*SC,r);",
    "let f=1;if(hd){const d=Math.hypot(p.x-hd.x,p.y-hd.y)/hd.r;f=Math.max(0,Math.min(1,(d-.85)/.9));f=f*f*(3-2*f);}\n  if(f<.02)continue;\n  const g=c.createRadialGradient(p.x*SC,p.y*SC,0,p.x*SC,p.y*SC,r);");
rep("g.addColorStop(0,PAL.gc[0]+ST.glow+')');", "g.addColorStop(0,PAL.gc[0]+(ST.glow*f)+')');");
rep('crestGlow(cb,ln,t);', "const hp=pt(a,b,m,'head_p'),hu=pt(a,b,m,'head_u'),hpx=Math.hypot(hu[0]-hp[0],hu[1]-hp[1])/.1;crestGlow(cb,ln,t,{x:hp[0],y:hp[1],r:(D.headR||.25)*hpx});");
fs.writeFileSync('template.html', t);
let b = fs.readFileSync('build_mockup.js', 'utf8');
b = b.replace('fire:[.45,.7,1][st]}', 'fire:[.45,.7,1][st],headR:[.27,.30,.24][st]}');
fs.writeFileSync('build_mockup.js', b);
