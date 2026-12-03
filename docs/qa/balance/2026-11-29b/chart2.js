// Archetyp-Rundlauf vorher/nachher (G_before_Lv10.txt / G_after_Lv10.txt)
const fs=require('fs');
const rd=f=>fs.readFileSync(f,'utf8').split('\n').filter(l=>l.includes('avg')).map(l=>[l.trim().split(/\s+/)[0],+l.match(/avg (\d+)%/)[1]]);
const B=rd('G_before_Lv10.txt'),A=rd('G_after_Lv10.txt');
const W=900,H=380,L=50,T=44,PW=820,PH=270,y=v=>T+PH-v/100*PH;
let s=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="sans-serif" font-size="12"><rect width="100%" height="100%" fill="#fff"/>`;
s+=`<text x="${L}" y="24" font-size="15" font-weight="bold">Archetyp-Rundlauf 1v1 Lv 10 (Siegquote): vorher (grau) / nachher mit Budgetfaktor (blau)</text>`;
s+=`<rect x="${L}" y="${y(65)}" width="${PW}" height="${y(35)-y(65)}" fill="#2a9d8f" opacity="0.12"/>`;
for(const v of [0,25,50,75,100]) s+=`<line x1="${L}" x2="${L+PW}" y1="${y(v)}" y2="${y(v)}" stroke="#e4e4e4"/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v}%</text>`;
const gw=PW/B.length,bw=26;
B.forEach((b,i)=>{const x0=L+i*gw+gw/2-bw;const a=A[i][1];
 s+=`<rect x="${x0}" y="${y(b[1])}" width="${bw-2}" height="${PH-(y(b[1])-T)}" fill="#bbb"/>`;
 s+=`<rect x="${x0+bw}" y="${y(a)}" width="${bw-2}" height="${PH-(y(a)-T)}" fill="#2266aa"/>`;
 s+=`<text x="${x0+bw}" y="${y(Math.max(b[1],a))-4}" text-anchor="middle" font-size="10">${b[1]}→${a}</text>`;
 s+=`<text x="${L+i*gw+gw/2}" y="${T+PH+18}" text-anchor="middle">${b[0]}</text>`;});
s+=`<text x="${L}" y="${H-14}">Grünes Band = Ziel 35–65 %. Anker (3v1 Lv 5: 5 Aktionen, 4 % HP) unverändert.</text>`;
s+='</svg>';fs.writeFileSync('archetypen_vorher_nachher.svg',s);fs.writeFileSync('archetypen.html',`<html><body style="margin:0">${s}</body></html>`);
