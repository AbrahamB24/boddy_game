// Ist-Kurven aus dem Code (building_definitions.dart, level_curve.dart, Dials) nachgerechnet.
const COST_G=1.35, TIME_G=1.8, BAND=10, LATE=0.18, BAND_T=1.25, SAME=1.4, IDLE_P=20, IDLE_G=0.3;
const lateExp=(l)=>{const e=Math.min(l,BAND)-1, la=Math.max(0,l-BAND); return e+LATE*la;};
const band=(l)=>Math.floor((l-1)/BAND)+1;
// elements: raw-units per element of era N (wood+stone+raws), doubling chain
const elemRaw=(era)=>{ if(era<2) return 0; let r=4; for(let e=3;e<=era;e++) r=2*r+2; return r; };
// small_wood_camp costPerEra k=1: wood 120*1.4^(e-1), stone 80*1.4^(e-1), element max(4,20*0.9^(e-2)), raw max(2,10*0.9^(e-2))
const base=(e)=>({w:Math.round(120*1.4**(e-1)), s:Math.round(80*1.4**(e-1)), el: e>=2?Math.max(4,Math.round(20*0.9**(e-2))):0, raw:e>=2?Math.max(2,Math.round(10*0.9**(e-2))):0});
const cost=(L)=>{const b=band(L), st=(b-1)*BAND+1, f=COST_G**(L-st), c=base(b); return {w:c.w*f, s:c.s*f, el:c.el*f, raw:c.raw*f, era:b};};
const timeH=(L,min=6)=>{ if(L<=1) return Math.min(min*60,60)/3600; if(L==2) return Math.min(min*60,240)/3600; const b=band(L); if(b==1) return min/60*TIME_G**(L-2); const idx=L-((b-1)*BAND+1); return min/60*BAND_T**(b-1)*TIME_G**Math.max(0,idx-1);};
// idle: points*mult*slots(1)*growth * (0.1/0.1)
const idle=(L)=>IDLE_P*0.2*(1+IDLE_G)**lateExp(L);
// seats early curve p=0.6
const seats=(L,p=0.6)=>Math.round(1+19*((L-1)/79)**p);
// worker: stat*mult(0.2)*1.05^lateExp ; avg monster production stat grows ~ 20 + 0.67*lvl (assume)
const worker=(L,mlv)=>{const stat=20+0.7*mlv; return stat*0.2*1.05**lateExp(L);};
console.log('L  era  wood    stone  elem raw | elemRawEq  totalRawEq | buildH | idle/h  seats  voll/h(Monster Lv=cap) | Amort.h (RawEq / dProd)');
let prevProd=0;
for(const L of [1,2,3,5,8,10,11,12,13,15,18,20,21,25,30,31,40,41,50,51,60,61,70,71,80]){
  const c=cost(L); const er=elemRaw(c.era); const tot=c.w+c.s+c.el*er+c.raw;
  const cap=band(L)*10; const prod=idle(L)+seats(L)*worker(L,cap);
  const prodPrev=idle(L-1||1)+seats(Math.max(1,L-1))*worker(Math.max(1,L-1),cap);
  const d=prod-prodPrev;
  console.log(String(L).padEnd(3),String(c.era).padEnd(4),c.w.toFixed(0).padStart(6),c.s.toFixed(0).padStart(6),c.el.toFixed(0).padStart(5),c.raw.toFixed(0).padStart(4),'|',(c.el*er).toFixed(0).padStart(8),tot.toFixed(0).padStart(10),'|',timeH(L).toFixed(2).padStart(6),'|',idle(L).toFixed(1).padStart(6),String(seats(L)).padStart(5),prod.toFixed(0).padStart(8),'|',(L>1? (tot/Math.max(0.01,d)).toFixed(0):'-').padStart(8));
}
console.log('\nElement-Kette Rohstoff-Äquivalent je Element:', [2,3,4,5,6,7,8].map(e=>`Ä${e}:${elemRaw(e)}`).join(' '));
