// Gold-Tagessimulation Era I (Balance-Lauf Systeme 2, 2026-11-30).
// Quellen/Senken ausserhalb des Baus, Werte = Live NACH balance_aufbau_kurven +
// balance_pfad (Scout Post auf Knoten 2, Boss Lv 12). node goldsim.js
// Variablen: Skip-Kurve 10*min^k (k=0.75 unbestaetigt, Variante 1.0 = alt linear 600/h).
const DAYS = 7, SEEDS = 5;
function rng(seed){let s=seed>>>0;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296;};}
const TASK_GOLD = d => d <= 1 ? 42.7 : 40.6;           // probe_E (mean gold of the 3 tasks)
const CHEST = [25,25,40,25,60,25,150];                  // streak day 1..7
const STAR_GOLD = {2:20,3:40};
function run(seed, {policy, cap0, capVault, battlesPerDay, survival, skipK}) {
  const r = rng(seed);
  let gold = 0, node = 0, streak = 0, houses = 0;
  const out = [];
  for (let day = 1; day <= DAYS; day++) {
    const d = {day, earned:0, lost:0, spent:0, skipMin:0, src:{tasks:0,chest:0,stars:0,boss:0,houses:0,trips:0,survival:0}};
    const cap = node >= 5 ? capVault : cap0;
    const grant = (src, g) => { d.src[src]+=g; d.earned += g; const room = Math.max(0, cap - gold); const take = Math.min(room, g); gold += take; d.lost += g - take; };
    const spend = () => { if (policy !== 'spender' || gold < 10) return; const min = Math.pow(gold/10, 1/skipK); d.skipMin += min; d.spent += gold; gold = 0; };
    // 4 check-ins; battles, tasks, passive spread over them
    let allTasks = true;
    for (let ci = 0; ci < 4; ci++) {
      // passive: houses 0.25/h each, 6h per check-in window
      grant('houses', houses * 0.25 * 6);
      for (let b = 0; b < battlesPerDay/4; b++) {
        if (node >= 20) break;
        node++;
        if (node === 3 || node === 9) houses += 1;     // first house each
        const u = r(); const stars = u < 0.7 ? 3 : u < 0.9 ? 2 : 1;
        let g = 0; for (let s = 2; s <= stars; s++) g += STAR_GOLD[s];
        if (g) grant('stars', g);
        if (node === 20) grant('boss', 60);
      }
      if (ci === 1) { for (let t = 0; t < 3; t++) { if (r() < 0.9) grant('tasks', TASK_GOLD(day)/3); else allTasks = false; } }
      if (ci === 2 && node >= 2) grant('trips', 8);    // one gold trip (carry 8)
      spend();
    }
    if (houses < 6 && day >= 2) houses++;              // + one house per day (Bau)
    if (allTasks) { streak++; grant('chest', CHEST[(streak-1)%7]); } else streak = 0;
    if (survival && day === 3) grant('survival', 15*45);          // 3x Lv5 median 9 floors
    if (survival && day === 6) grant('survival', 15*(190-45));    // 6x Lv10 median 19 floors
    spend();
    d.bank = gold; out.push(d);
  }
  return out;
}
function avg(cfg){
  const acc = [];
  for (let s = 1; s <= SEEDS; s++) run(s*977, cfg).forEach((d,i)=>{ const a = acc[i] ||= {earned:0,lost:0,spent:0,skipMin:0,src:{}}; a.earned+=d.earned/SEEDS; a.lost+=d.lost/SEEDS; a.spent+=d.spent/SEEDS; a.skipMin+=d.skipMin/SEEDS; for (const k in d.src) a.src[k]=(a.src[k]||0)+d.src[k]/SEEDS; });
  return acc;
}
const base = {policy:'spender', cap0:100, capVault:200, battlesPerDay:3, survival:false, skipK:0.75};
const cfgs = {
  'aktiv, gibt aus (Skip 0,75)': base,
  'aktiv, hortet (Kappe 100/200)': {...base, policy:'hoarder'},
  'aktiv, hortet, Vault mit Lager-Arbeiter (Kappe 520)': {...base, policy:'hoarder', capVault:520},
  'aktiv + Survival-Rekordläufe, gibt aus': {...base, survival:true},
  'aktiv + Survival, hortet': {...base, survival:true, policy:'hoarder'},
  'Skip linear (k=1, alt 600/h), gibt aus': {...base, skipK:1.0},
};
const lines = [];
for (const [name, cfg] of Object.entries(cfgs)) {
  const a = avg(cfg);
  lines.push(`\n## ${name}`);
  lines.push('Tag | verdient | verloren (Kappe) | ausgegeben | Skip-Min | Aufgaben/Truhe/Sterne/Boss/Häuser/Trips/Survival');
  let E=0,L=0,M=0;
  a.forEach((d,i)=>{ E+=d.earned; L+=d.lost; M+=d.skipMin; const s=d.src; lines.push(`${i+1} | ${d.earned.toFixed(0)} | ${d.lost.toFixed(0)} | ${d.spent.toFixed(0)} | ${d.skipMin.toFixed(0)} | ${[s.tasks,s.chest,s.stars,s.boss,s.houses,s.trips,s.survival].map(x=>x.toFixed(0)).join('/')}`); });
  lines.push(`Ø/Tag: verdient ${(E/DAYS).toFixed(0)}, verloren ${(L/DAYS).toFixed(0)}, Skip ${(M/DAYS).toFixed(0)} min`);
}
const txt = lines.join('\n');
require('fs').writeFileSync(__dirname + '/goldsim_out.txt', txt);
console.log(txt);
