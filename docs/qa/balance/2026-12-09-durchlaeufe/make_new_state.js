// Baut aus den Live-Dumps (Stand VOR balance_systeme_gesamt_2026-12-09.sql)
// den NEUEN Stand nach der SQL-Datei: Arten-Faktoren, Start-Kits, Pfad 3–19,
// Pfad-Belohnungen. Nur für die Simulation, schreibt nichts in die DB.
// node make_new_state.js  -> live_neu/species_defs.json, live_neu/path_nodes.json
const fs = require('fs');
const path = require('path');
const root = path.join(__dirname, '..', '..', '..', '..');
const liveDir = path.join(root, 'docs/qa/balance/2026-12-09/live');
const out = path.join(__dirname, 'live_neu');
fs.mkdirSync(out, { recursive: true });
const sql = fs.readFileSync(path.join(root, 'supabase/balance_systeme_gesamt_2026-12-09.sql'), 'utf8');

const species = JSON.parse(fs.readFileSync(path.join(liveDir, 'species_defs.json'), 'utf8'));
const nodes = JSON.parse(fs.readFileSync(path.join(liveDir, 'path_nodes.json'), 'utf8'));

// 1. Faktoren aus dem Kopfkommentar ("--   blazeling    uncommon  ×0.931").
const fac = {};
for (const m of sql.matchAll(/^--\s+(\w+)\s+\w+\s+×([0-9.]+)/gm)) fac[m[1]] = Number(m[2]);
for (const s of species) {
  const f = fac[s.id];
  if (!f || f === 1) continue;
  for (const k of ['hp', 'attack', 'defense', 'speed']) {
    const c = s.stats[k];
    s.stats[k] = { growth: c.growth * f, stage_base: c.stage_base.map((b) => b * f) };
  }
}
// 2. Kits.
for (const m of sql.matchAll(/update public\.species_defs set abilities = '(\[.*?\])'::jsonb where id = '(\w+)';/g)) {
  const s = species.find((x) => x.id === m[2]);
  if (s) s.abilities = JSON.parse(m[1]);
}
// 3. Pfad.
for (const m of sql.matchAll(/update public\.path_nodes set enemies = '(\[.*?\])'::jsonb where node_order = (\d+) and not is_boss;/g)) {
  const n = nodes.find((x) => x.node_order === Number(m[2]));
  if (n) n.enemies = JSON.parse(m[1]);
}
// 4. Belohnungen: Kampfschule 6, Zucht 9, Köder 3/7/11/13/16.
const add = (order, id) => { const n = nodes.find((x) => x.node_order === order); n.rewards.buildings = [...(n.rewards.buildings || []), id]; };
for (const n of nodes) if (n.rewards.buildings) n.rewards.buildings = n.rewards.buildings.filter((b) => b !== 'hatchery' && b !== 'breeding_hut');
add(6, 'combat_school'); add(9, 'hatchery'); add(9, 'breeding_hut');
for (const o of [3, 7, 11, 13, 16]) { const n = nodes.find((x) => x.node_order === o); n.rewards.items = { ...(n.rewards.items || {}), catch_lure: 1 }; }
fs.writeFileSync(path.join(out, 'species_defs.json'), JSON.stringify(species));
fs.writeFileSync(path.join(out, 'path_nodes.json'), JSON.stringify(nodes));
console.log('Faktoren', Object.keys(fac).length, 'Knoten', nodes.length);
