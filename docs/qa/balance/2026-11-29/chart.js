// Builds the before/after win-rate chart for the 20 Era-I path nodes.
const fs=require('fs');
const rd=f=>fs.readFileSync(f,'utf8').split('\n').filter((l,i)=>i>0&&i%2==1&&l.trim()).map(l=>{const m=l.match(/\|\s*(\d+)%.*hp (\d+)%/);return {w:+m[1],hp:+m[2]}});
const A=rd('before_fix/probe_A_path_nodes.txt'),B=rd('probe_A_path_nodes_wlive_tlive_flive_cno.txt'),C=rd('probe_A_path_nodes_wlive_tlive_fgated_c10.txt');
const W=880,H=380,L=50,T=40,PW=800,PH=280;const x=i=>L+i*(PW/19),y=v=>T+PH-v/100*PH;
const line=(d,c,k)=>`<polyline fill="none" stroke="${c}" stroke-width="2.5" points="${d.map((p,i)=>x(i)+','+y(p[k])).join(' ')}"/>`+d.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p[k])}" r="3" fill="${c}"/>`).join('');
let s=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>`;
s+=`<text x="${L}" y="22" font-size="15" font-weight="bold">Siegquote pro Pfadknoten Ära I (Live-Daten, Team auf Gegnerlevel, 240 Kämpfe)</text>`;
for(const v of [0,25,50,75,95,100]){s+=`<line x1="${L}" x2="${L+PW}" y1="${y(v)}" y2="${y(v)}" stroke="${v==95?'#2a9d8f':'#ddd'}" ${v==95?'stroke-dasharray="5,4"':''}/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v}%</text>`}
for(let i=0;i<20;i++)s+=`<text x="${x(i)}" y="${T+PH+16}" text-anchor="middle">${i+1}${i==19?'B':''}</text>`;
s+=line(A,'#c0392b','w')+line(B,'#e9a23b','w')+line(C,'#2266aa','w');
const lg=[['#c0392b','vorher (Live heute)'],['#e9a23b','+ 3 Code-Fixes'],['#2266aa','+ SQL Pfad (Gegnerzahl/Level-Kappe)'],['#2a9d8f','Ziel ≥ 95 %']];
lg.forEach((e,i)=>{s+=`<rect x="${L+i*205}" y="${H-22}" width="14" height="4" fill="${e[0]}"/><text x="${L+i*205+20}" y="${H-17}">${e[1]}</text>`});
s+='</svg>';fs.writeFileSync('siegquote_pfad_vorher_nachher.svg',s);
fs.writeFileSync('siegquote.html',`<html><body style="margin:0">${s}</body></html>`);
