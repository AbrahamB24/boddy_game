// Ergänzung zu pyramide.js: Bauzeit, Lager, Monster/Häuser, Fläche, Stat-Hebel. Parameter wie dort (Ec=1.8,R=1.3,C0=100).
const BAND=10,LATE=0.18;
const lateExp=l=>Math.min(l,BAND)-1+LATE*Math.max(0,l-BAND), band=l=>Math.floor((l-1)/BAND)+1;
const seats=(L,p=0.6)=>Math.round(1+19*((L-1)/79)**p);
const idle=L=>4*1.3**lateExp(L), worker=(L,m)=>(20+0.7*m)*0.2*1.05**lateExp(L);
const P=L=>idle(L)+seats(L)*worker(L,band(L)*10);
const Ec=1.8,R=1.3,C0=100,AV=0.8,LV=7,D=[6,9,11,13,15,17,19,21],fk=0.9;
const T0=0.10,Rt=1.75,Et=1.25;
console.log('Ära | Bauzeit-Summe h | längste Stufe h | Bauplätze nötig | Lager nötig (12 h, je Rohstoff) | teuerste Stufe (Baustoff) | Monster auf Plätzen | Fläche Zellen');
for(let e=1;e<=8;e++){
  const N=13+2*(e-1), Lk=e===1?7:10*(e-1)+7;
  let tt=0,mx=0; for(let i=0;i<LV;i++){const t=T0*Et**(e-1)*Rt**i; tt+=t; mx=Math.max(mx,t);} tt*=N;
  const slots=tt/(D[e-1]*24*0.85);
  const rate=P(Lk)*fk**(e-1);              // neueste Ware (langsamste)
  const lager12=rate*12;
  const topCost=C0*Ec**(e-1)*R**(LV-1)*(e===1?1:0.5);
  // Plätze: Erzeuger (p=.6) + Manufakturen, Dienstgebäude im Schnitt halb so viele Plätze
  const nProd = e===1?4:[4,7,9,11,13,15,17,19][e-1]; // Erzeuger inkl. Holz/Stein (gerundet aus pyramide.js)
  const nMan = Math.max(0,e-1)*1 + (e>=6?(e-5):0);
  const nServ=8;                           // Bauhütte, Hospital, Zucht, Brut, 2 Späher, Markt, Werkstatt (+Lager/Tresor ohne Monsterzahl)
  const mon = (nProd+nMan)*seats(Lk) + nServ*seats(Lk,1.0);
  const area = 100 + nProd*16 + nMan*25 + 424 + Math.ceil(mon/32)*9;   // Burg, Erzeuger 4x4, Manufaktur 5x5, Dienst+Lager (Ist-Summe), Large Houses (32 Plätze/9 Zellen)
  console.log(e,'|',tt.toFixed(0).padStart(6),'|',mx.toFixed(1).padStart(5),'|',slots.toFixed(1).padStart(4),'|',lager12.toFixed(0).padStart(8),'|',topCost.toFixed(0).padStart(7),'|',String(mon).padStart(4),'|',(area*1.4).toFixed(0).padStart(5));
}
// Stat-Hebel: Wirkung = cap * S/(S+Sref), Sref = Plätze * generalistischer Stat (=1.0); Spezialist 3.3, Fehlbesetzung 0.44 (aus kWorkPriorityWeights 3/1.8/1/0.4 bei 9 Stats)
console.log('\nStat-Hebel (Bauhütte/Hospital/Zucht: Zeitkürzung, cap 60 %):');
for(const [n,s] of [['Fehlbesetzt',0.44],['Allrounder',1.0],['Zweitstat',1.8],['Spezialist',3.3]]) console.log(n.padEnd(12),'Kürzung',(60*s/(s+1)).toFixed(0)+'%','→ Zeit x'+(1-0.6*s/(s+1)).toFixed(2));
console.log('\nProduktion (Ertrag/h voll besetzt) nach Team, Ära I (L7) und Ära VIII (L77):');
for(const L of [7,77]){const m=band(L)*10,id=idle(L),sw=seats(L)*worker(L,m);console.log('L'+L,[0.44,1,3.3].map(s=>(id+sw*s).toFixed(0)).join(' / '),'(fehl/allround/spezialist)');}
