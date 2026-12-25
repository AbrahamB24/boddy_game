// Variante 3: Ec/Et frei, Teamtypen (Allrounder / Zweitstat / Spezialist), Lagerregel, Monsternachschub.
const BAND=10,LATE=0.18;
const lateExp=l=>Math.min(l,BAND)-1+LATE*Math.max(0,l-BAND), band=l=>Math.floor((l-1)/BAND)+1;
const seats=(L,p=0.6)=>Math.round(1+19*((L-1)/79)**p);
const idle=L=>4*1.3**lateExp(L), worker=(L,m)=>(20+0.7*m)*0.2*1.05**lateExp(L);
const P=(L,s=1)=>idle(L)+seats(L)*worker(L,band(L)*10)*s;
const Ec=+(process.argv[2]||2.0), Et=+(process.argv[3]||1.45), R=1.3,C0=100,AV=0.8,LV=7,fk=0.9,T0=0.10,Rt=1.75;
const D=[6,9,11,13,15,17,19,21]; let cum=0;
console.log(`Ec=${Ec} Et=${Et}\nÄra | Tage | Erzeuger Allr./Zweit/Spez. (gesamt, alle Waren) | Manuf. | Bauplätze | Lager nötig | Monster nötig/Nachschub`);
for(let e=1;e<=8;e++){
  const N=13+2*(e-1),Lk=e===1?7:10*(e-1)+7; cum+=D[e-1];
  let units=0,tt=0; for(let i=0;i<LV;i++){units+=C0*Ec**(e-1)*R**i; tt+=T0*Et**(e-1)*Rt**i;} units*=N; tt*=N;
  const B=e===1?0:units*0.5, direct=units-B, hrs=D[e-1]*24*AV;
  const cnt=s=>{let sum=0; for(let k=1;k<=e;k++){const need=B+(k===1?direct:0); sum+=need/(hrs*P(Lk,s)*fk**(k-1));} return sum;};
  const man=e===1?0:B/(hrs*P(Lk,1.8));
  const slots=tt/(D[e-1]*24*0.85);
  const top=C0*Ec**(e-1)*R**(LV-1)*(e===1?1:0.5), lager=Math.max(P(Lk,1.8)*fk**(e-1)*12, top*1.1);
  const nProd=Math.ceil(cnt(1.8)), nMan=Math.ceil(man);
  const mon=(nProd+nMan)*seats(Lk)+8*seats(Lk,1);
  const supply=10.8*cum;
  console.log(e,'|',String(cum).padStart(3),'|',cnt(1).toFixed(1).padStart(5),cnt(1.8).toFixed(1).padStart(5),cnt(3.3).toFixed(1).padStart(5),'|',man.toFixed(1),'|',slots.toFixed(1),'|',lager.toFixed(0).padStart(6),'|',mon,'/',supply.toFixed(0));
}
