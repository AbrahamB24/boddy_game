// Vorschlag 1 – Ären-Schablone: grobe Tagesrechnung je Ära (aktiver Spieler, ohne Gold-Skip).
// Annahmen (Phase-1-Entwurf, nicht gespielt):
//  - je Ära n_e Gebäude, die die 10 Stufen ihres Bandes durchlaufen (Familien bleiben, neue kommen dazu)
//  - Stufe i im Band (0..9): Kosten C0*Ec^(e-1)*R^i ; i=0 ist ab Ära II der "Ära-Umbau" (x U)
//  - Einkommen (alle Produzenten zusammen, Bandmitte) I0*Ei^(e-1)
//  - Bauzeit Stufe i: T0*Et^(e-1)*Rt^i ; Umbau x Ut ; Bauplätze s_e
const C0=200, R=1.30, U=3, Ec=1.72, I0=330, Ei=1.60;          // Wert = Holz-Äquivalent
const T0=0.10, Rt=1.75, Ut=8, Et=1.25;                         // Stunden
const n=(e)=>13+2*(e-1), slots=(e)=>Math.min(6,2+Math.floor(e/2)), passiv=0.45; // Anteil Einkommen passiv
const target=[6,9,11,13,15,17,19,21];
let tot=0; console.log('Ära  Gebäude Slots  Kosten/Band(Wert)  Einkommen/h  Tage(Ressourcen)  Tage(Bauzeit)  Ziel  längste Stufe');
for(let e=1;e<=8;e++){
  let cost=0,time=0,maxT=0;
  for(let i=0;i<7;i++){const um=(e>1&&i===0); const c=C0*Ec**(e-1)*R**i*(um?U:1); const t=T0*Et**(e-1)*Rt**i*(um?Ut:1); cost+=c; time+=t; maxT=Math.max(maxT,t);}
  cost*=n(e); time*=n(e);
  const inc=I0*Ei**(e-1); const dRes=cost/(inc*24); const dTime=time/slots(e)/24/0.85; // 85 % Slot-Auslastung
  tot+=Math.max(dRes,dTime);
  console.log(String(e).padEnd(5),String(n(e)).padEnd(7),String(slots(e)).padEnd(6),cost.toFixed(0).padStart(16),inc.toFixed(0).padStart(12),dRes.toFixed(1).padStart(16),dTime.toFixed(1).padStart(14),String(target[e-1]).padStart(6),(maxT).toFixed(1).padStart(10)+' h');
}
console.log('Summe bis Ära VIII fertig ≈',tot.toFixed(0),'Tage');
