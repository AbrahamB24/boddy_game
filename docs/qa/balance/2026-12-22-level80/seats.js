// Gerechnet, nicht gespielt: Arbeitsplatz-Kurven und Effekt-Leitern für 80 Level.
// node seats.js  → Tabellen auf stdout
const P = { frueh: 0.6, gleich: 1.0, spaet: 1.4 };
function curve(p, top = 20, start = 1) {
  const out = [0];
  let prev = start;
  for (let L = 1; L <= 80; L++) {
    let v = Math.round(start + (top - start) * Math.pow((L - 1) / 79, p));
    v = Math.max(prev, Math.min(prev + 1, v));
    if (L === 1) v = start;
    out.push(v); prev = v;
  }
  return out;
}
const C = { frueh: curve(P.frueh), gleich: curve(P.gleich), spaet: curve(P.spaet) };
const ladder = (base, steps) => { const o = [0]; let v = base; for (let L = 1; L <= 80; L++) { if (L > 1) v += steps[L] || 0; o.push(v); } return o; };

console.log('## Plätze je Kurve an Level 1/5/10/20/30/40/50/60/70/80');
for (const [k, c] of Object.entries(C)) console.log(k.padEnd(7), [1, 2, 3, 5, 10, 20, 30, 40, 50, 60, 70, 80].map((l) => `L${l}:${c[l]}`).join(' '));

// Typ-Zuordnung (Variante A = Auftrag-Vorschlag, B = gewählt)
const TYPES_A = { small_wood_camp: 'frueh', small_quarry: 'frueh', fish_shop: 'frueh', builder_camp: 'frueh', scout_post: 'frueh', healing_hut: 'gleich', breeding_hut: 'gleich', hatchery: 'gleich', storehouse: 'spaet', gold_vault: 'spaet' };
const TYPES_B = { ...TYPES_A, builder_camp: 'gleich', scout_post: 'gleich' };

// Ära-I-Endstand aus sim_aera1.js (Aktiv, Tag 7, docs/qa/balance/2026-12-16-aera1/daylog_v2a.txt)
const E1 = [['healing_hut', 7], ['scout_post', 10], ['fish_shop', 6], ['small_wood_camp', 6], ['small_wood_camp', 6], ['builder_camp', 5], ['small_quarry', 6], ['small_quarry', 6], ['gold_vault', 7], ['storehouse', 6], ['storehouse', 6], ['hatchery', 6], ['breeding_hut', 6]];
// Zwischenstände Tag 3 / Tag 5 (Summe der Level aus daylog, gleichmässig verteilt genähert)
const scale = (lay, f) => lay.map(([id, L]) => [id, Math.max(1, Math.round(L * f))]);
// Heute: slotSteps aus building_effects.dart (+1 pro Level bis 10 bei den Camps)
const TODAY = { small_wood_camp: [2,3,4,5,6,7,8,9,10], small_quarry: [2,3,4,5,6,7,8,9,10], fish_shop: [2,3,4,5,6,7,8,9,10], builder_camp: [2,4,5,6,7,9,10], healing_hut: [2,4,5,6,7,8,10], breeding_hut: [2,3,5,6,7,8,9], hatchery: [2,3,4,6,7,8,9,10], scout_post: [3,6,9], storehouse: [3,6,9], gold_vault: [4,8] };
const todaySeats = (id, L) => 1 + TODAY[id].filter((x) => x <= L).length;
const seatsOf = (types) => (lay) => lay.reduce((s, [id, L]) => s + C[types[id]][L], 0);
console.log('\n## Ära I: Plätze gesamt vs. Monster (aktiver Spieler, 5–8 Fänge/Tag + Zucht)');
console.log('Stand            | heute | Var. A (Builder/Scout früh) | Var. B (Builder/Scout gleich) | Monster (gerechnet)');
for (const [lab, f, mons] of [['Tag 3 (~45 % L)', 0.45, '15–22'], ['Tag 5 (~70 % L)', 0.7, '25–32'], ['Tag 7 (Endstand)', 1, '33–45']]) {
  const lay = scale(E1, f);
  const t = lay.reduce((s, [id, L]) => s + todaySeats(id, L), 0);
  console.log(lab.padEnd(17), '|', String(t).padStart(5), '|', String(seatsOf(TYPES_A)(lay)).padStart(27), '|', String(seatsOf(TYPES_B)(lay)).padStart(29), '|', mons);
}

// Effekt-Leitern (neu) — Wert am Ende jeder Ära (Level 10·Ära)
const L = {
  buildSlots_camp: ladder(1, { 10: 1, 30: 1, 55: 1 }),
  queueSlots_camp: ladder(0, { 8: 1, 18: 1, 40: 1, 70: 1 }),
  healSlots: ladder(1, { 3: 1, 6: 1, 9: 1, 15: 1, 25: 1, 40: 1, 55: 1, 70: 1 }),
  healQueue: ladder(0, { 2: 1, 5: 1, 8: 1, 12: 1, 20: 1, 30: 1, 45: 1, 60: 1, 75: 1 }),
  trainSlots: ladder(1, { 5: 1, 10: 1, 20: 1, 35: 1, 50: 1, 65: 1, 80: 1 }),
  trainQueue: ladder(0, { 2: 1, 6: 1, 12: 1, 25: 1, 40: 1, 60: 1, 75: 1 }),
  craftSlots: ladder(1, { 5: 1, 12: 1, 20: 1, 35: 1, 50: 1, 65: 1, 80: 1 }),
  craftQueue: ladder(2, { 4: 1, 10: 1, 16: 1, 25: 1, 40: 1, 55: 1, 70: 1 }),
  breeding: ladder(1, { 4: 1, 10: 1, 20: 1, 35: 1, 50: 1, 65: 1, 80: 1 }),
  hatching: ladder(1, { 5: 1, 11: 1, 21: 1, 36: 1, 51: 1, 66: 1, 80: 1 }),
  expeditionSlots: ladder(2, { 4: 1, 20: 1, 40: 1, 60: 1 }),
  huntOptions: ladder(1, { 3: 1, 7: 1, 11: 1 }),
  caravanSlots: ladder(1, { 5: 1, 15: 1, 30: 1, 50: 1, 70: 1 }),
  smallHouse: ladder(2, Object.fromEntries([[5,1],[10,1],...Array.from({length:14},(_,i)=>[15+5*i,1])])),
  largeHouse: ladder(5, Object.fromEntries([[4,7],[7,9],[10,11],...Array.from({length:14},(_,i)=>[15+5*i,2])])),
  penA: ladder(25, Object.fromEntries(Array.from({length:20},(_,i)=>[4+4*i,3]))),
  penB: ladder(35, Object.fromEntries(Array.from({length:20},(_,i)=>[4+4*i,4]))),
};
console.log('\n## Effekt-Leitern am Ära-Ende (Level 10/20/…/80), erstes Level je Schritt');
console.log('Effekt'.padEnd(16), [1, 2, 3, 4, 5, 6, 7, 8].map((e) => `Ä${e}`).join('  '));
for (const [k, v] of Object.entries(L)) console.log(k.padEnd(16), [10, 20, 30, 40, 50, 60, 70, 80].map((l) => String(v[l]).padStart(3)).join(' '));

// Kurven-Tempo: Kosten/Bauzeit/Ertrag/Lager je Ära-Band (Beispiel Kleiner Holzfäller)
const cost = { 1: 120, 2: 168, 3: 235, 4: 329, 5: 461, 6: 645, 7: 904, 8: 1265 };
const share = 0.18; // Anteil des Pro-Level-Wachstums jenseits Level 10
const eff = (L) => (Math.min(L, 10) - 1) + share * Math.max(0, L - 10);
const timeMin = (L) => { const d = Math.ceil(L / 10), idx = L - (10 * (d - 1) + 1); if (L === 1) return 1; if (L === 2) return 4; const base = 6; return d === 1 ? base * Math.pow(1.8, L - 2) : base * Math.pow(1.25, d - 1) * Math.pow(1.8, Math.max(0, idx - 1)); };
const costW = (L) => { const d = Math.ceil(L / 10), idx = L - (10 * (d - 1) + 1); return cost[d] * Math.pow(1.35, idx); };
console.log('\n## Kleiner Holzfäller: Kosten (Holz), Bauzeit, Grundrate, Lager (Lagerhaus) — alt (durchgehend) vs. neu');
console.log('Lv | Holz alt (1,35^(L-1)) | Holz neu | Bauzeit alt | Bauzeit neu | Grundrate alt | neu | Lager alt | neu');
const fmtT = (m) => m < 60 ? `${m.toFixed(1)} min` : m < 1440 ? `${(m / 60).toFixed(1)} h` : `${(m / 1440).toFixed(1)} d`;
for (const l of [1, 5, 10, 11, 15, 20, 21, 30, 40, 50, 60, 70, 80]) {
  const old = 120 * Math.pow(1.35, l - 1), oldT = l <= 2 ? timeMin(l) : 6 * Math.pow(1.8, l - 2);
  console.log(`${l} | ${old.toExponential(2)} | ${Math.round(costW(l))} | ${fmtT(oldT)} | ${fmtT(timeMin(l))} | ${(4 * Math.pow(1.3, l - 1)).toExponential(2)} | ${(4 * Math.pow(1.3, eff(l))).toFixed(0)}/h | ${(500 * Math.pow(1.25, l - 1)).toExponential(2)} | ${Math.round(500 * Math.pow(1.25, eff(l)))}`);
}
console.log('\n## Weitere Faktoren bei Level 80 (alt → neu)');
for (const [n, f, b] of [['Hausgold Klein 0,25×1,12', 1.12, 0.25], ['Hausgold Gross 0,25×1,1', 1.1, 0.25], ['Arbeiter-Bonus ×1,05', 1.05, 1], ['Arbeits-XP 10×1,05', 1.05, 10], ['Goldlager 2000×1,25', 1.25, 2000]]) console.log(n.padEnd(26), (b * Math.pow(f, 79)).toExponential(2), '→', (b * Math.pow(f, eff(80))).toFixed(2), ' (L10:', (b * Math.pow(f, 9)).toFixed(2) + ')');

// Monster-Nachschub vs. Plätze je Ära (Annahme: Ära ~7 Tage ab Ära II, 6,5 Fänge/Tag + Zucht ≈ Brutplätze/Tag)
console.log('\n## Ära-Ende: Plätze (typische Siedlung, Level = 70 % der Kappe bzw. Kappe) vs. Monster-Nachschub (gerechnet)');
const LAY2 = { small_wood_camp: 3, small_quarry: 3, fish_shop: 1, builder_camp: 1, scout_post: 1, healing_hut: 1, breeding_hut: 1, hatchery: 1, storehouse: 3, gold_vault: 1, clay_camp_e2: 1, clay_works_e2: 1, butcher_shop: 1, trading_post: 1, workshop: 1, training_grounds: 1 };
const T2 = { ...TYPES_B, clay_camp_e2: 'frueh', clay_works_e2: 'frueh', butcher_shop: 'frueh', trading_post: 'gleich', workshop: 'gleich', training_grounds: 'spaet' };
let mons = 0; const house = (L) => 5 * 1; // placeholder
for (let e = 1; e <= 8; e++) {
  const days = e === 1 ? 6 : 7;
  const cap = 10 * e;
  const lay = Object.entries(e === 1 ? { small_wood_camp: 2, small_quarry: 2, fish_shop: 1, builder_camp: 1, scout_post: 1, healing_hut: 1, breeding_hut: 1, hatchery: 1, storehouse: 2, gold_vault: 1 } : LAY2);
  const at = (f) => lay.reduce((s, [id, n]) => s + n * C[T2[id]][Math.max(1, Math.round(cap * f))], 0);
  const breedPerDay = L.breeding[Math.round(cap * 0.7)] * 1.0;
  mons += days * 6.5 + days * breedPerDay;
  const houses = Math.ceil(Math.max(0, mons - 5 * e) / L.largeHouse[Math.round(cap * 0.7)]);
  console.log(`Ä${e} (Kappe L${cap}) | Plätze 70 %: ${at(0.7)} | Plätze voll: ${at(1)} | Monster kumuliert: ~${Math.round(mons)} | Grosse Häuser nötig (L70 %): ${houses}`);
}
