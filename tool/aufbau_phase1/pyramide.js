// Pyramiden-Modell (Mittelalter, 8 Ären): Baustoff_e = 1 Rohstoff_e + 1 Baustoff_(e-1)  => 1 Einheit Baustoff_e zieht je 1 Einheit Rohstoff 1..e
const BAND=10,LATE=0.18,IDLE_P=20,IDLE_G=0.3;
const lateExp=l=>Math.min(l,BAND)-1+LATE*Math.max(0,l-BAND);
const band=l=>Math.floor((l-1)/BAND)+1;
const seats=(L,p=0.6)=>Math.round(1+19*((L-1)/79)**p);
const idle=L=>IDLE_P*0.2*(1+IDLE_G)**lateExp(L);
const worker=(L,m)=>(20+0.7*m)*0.2*1.05**lateExp(L);
const P=L=>idle(L)+seats(L)*worker(L,band(L)*10);       // Ertrag/h eines vollen Erzeugers (Ist-Formel)
const arg=process.argv; const Ec=+(arg[2]||1.5), R=+(arg[3]||1.30), C0=+(arg[4]||200), share=+(arg[5]||0.5), fk=+(arg[6]||0.9);
const D=[6,9,11,13,15,17,19,21], LV=7, AV=0.8;
const names=['Holz+Stein','Lehm','Kalk','Eisenerz','Kohle','Sand','Marmor','Silber'];
const bn=['(Holz/Stein)','Ziegel','Mörtel','Eisenbeschlag','Stahl','Glas','Marmorwerk','Silberzier'];
console.log(`Parameter: Ec=${Ec} R=${R} C0=${C0} Baustoffanteil=${share} Raten-Faktor/Ära=${fk} | ${LV} von 10 Stufen/Ära, Auslastung ${AV}\n`);
let totDays=0;
for(let e=1;e<=8;e++){
  const N=13+2*(e-1);                       // Gebäude (inkl. je Ära +Erzeuger +Manufaktur)
  let units=0; for(let i=0;i<LV;i++) units+=C0*Ec**(e-1)*R**i; units*=N; // Kosten Band in Einheiten
  const B = e===1?0:units*share;           // Einheiten Baustoff_e
  const direct = units-B;                  // Holz/Stein direkt
  // Rohstoffbedarf: Rohstoff k (1..e) je B Einheiten; Holz+Stein zusätzlich direct (bzw. in Ära I alles)
  const need=[]; for(let k=1;k<=e;k++) need[k]=B + (k===1?direct:0);
  const days=D[e-1], hrs=days*24*AV;
  const Lk=e===1?7:10*(e-1)+7;             // Stufe der Erzeuger am Ära-Ende (alle Gebäude stehen im Band)
  const row=[]; let maxN=0;
  for(let k=1;k<=e;k++){
    const rate=P(Lk)*fk**(k-1);
    const n=need[k]/(hrs*rate);
    row.push(`${names[k-1]} ${n.toFixed(1)}`);
  }
  // Manufaktur e: Durchsatz = B/hrs, Rate P(Lk)
  const nm= e===1?0:B/(hrs*P(Lk));
  // Holz+Stein Anteil von Gesamt
  const holzShare=need[1]/need.slice(1).reduce((a,b)=>a+b,0);
  console.log(`Ära ${e}: ${N} Gebäude, ${N*LV} Stufen | Kosten ${units.toFixed(0)} E (Baustoff ${B.toFixed(0)}, Holz/Stein direkt ${direct.toFixed(0)}) | Erzeuger-Stufe ${Lk}: ${P(Lk).toFixed(0)}/h`);
  console.log(`   benötigte Erzeuger-Gebäude für ${days} Tage: ${row.join(' | ')} | Manufaktur ${bn[e-1]} ${nm.toFixed(1)} | Holz+Stein-Anteil am Rohbedarf ${(holzShare*100).toFixed(0)}%`);
}
