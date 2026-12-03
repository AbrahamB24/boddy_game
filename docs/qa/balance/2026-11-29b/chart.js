// Starter-Fairness vorher/nachher (Infernoclaw ATK/DEF-Tausch), Werte aus S_starters_nodes_fixed_spd1_dw1.0_ref0_ds0.55.txt / S_after_reroll_fixedpath_boss12plus1.txt
const fs=require('fs');
const groups=[
 ['Spiegel Lv 1',[38,52,61],[46,50,55]],
 ['Spiegel Lv 5',[41,52,59],[48,50,52]],
 ['Spiegel Lv 10',[42,51,61],[49,50,52]],
 ['vs Commons Lv 10',[71,97,99],[91,99,100]],
 ['HP-Verlust vs Commons Lv 10',[60,18,17],[35,17,12]],
];
const names=['Infernoclaw','Tidelord','Vineguard'],cols=['#c0392b','#2266aa','#2a9d8f'];
const W=900,H=380,L=50,T=44,PW=820,PH=270,y=v=>T+PH-v/100*PH;
let s=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>`;
s+=`<text x="${L}" y="24" font-size="15" font-weight="bold">Starter-Fairness: vorher (blass) / nachher (kräftig) — alle Arten neu gewürfelt (Archetyp-Budgetfaktor)</text>`;
for(const v of [0,25,50,75,100]) s+=`<line x1="${L}" x2="${L+PW}" y1="${y(v)}" y2="${y(v)}" stroke="${v==50?'#999':'#e4e4e4'}"/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v}%</text>`;
const gw=PW/groups.length,bw=22;
groups.forEach((g,gi)=>{const x0=L+gi*gw+gw/2-3*bw;
 for(let k=0;k<3;k++){const xb=x0+k*2*bw;
  s+=`<rect x="${xb}" y="${y(g[1][k])}" width="${bw-2}" height="${PH-(y(g[1][k])-T)}" fill="${cols[k]}" opacity="0.3"/>`;
  s+=`<rect x="${xb+bw-2}" y="${y(g[2][k])}" width="${bw-2}" height="${PH-(y(g[2][k])-T)}" fill="${cols[k]}"/>`;
  s+=`<text x="${xb+bw-2}" y="${y(Math.max(g[1][k],g[2][k]))-4}" text-anchor="middle" font-size="10">${g[1][k]}→${g[2][k]}</text>`;}
 s+=`<text x="${L+gi*gw+gw/2}" y="${T+PH+18}" text-anchor="middle">${g[0]}</text>`;});
names.forEach((n,i)=>{s+=`<rect x="${L+i*150}" y="${H-24}" width="14" height="10" fill="${cols[i]}"/><text x="${L+i*150+20}" y="${H-15}">${n}</text>`});
s+='</svg>';fs.writeFileSync('starter_fairness_vorher_nachher.svg',s);
fs.writeFileSync('starter_fairness.html',`<html><body style="margin:0">${s}</body></html>`);
