// Writes ability_inventory.md from ability_defs_after.json (+ roles.json, the
// live species and — if present — the usage file of a probe run).
//   node gen_inventory.js [usage_<tag>.txt]
const fs = require('fs');
const path = require('path');
const rows = require('./ability_defs_after.json');
const roles = require('./roles.json');
const live = Object.fromEntries(require('./live/ability_defs.json').map((r) => [r.id, r]));
const species = require('./live/species_defs.json');

const usageFile = process.argv[2];
const usage = {};
if (usageFile && fs.existsSync(path.join(__dirname, usageFile))) {
  for (const line of fs.readFileSync(path.join(__dirname, usageFile), 'utf8').split('\n')) {
    const p = line.split(' | ');
    if (p.length >= 5 && !line.startsWith('id ')) usage[p[0]] = { solo: p[1], team: p[2], soloShare: p[3], teamShare: p[4] };
  }
}

const rar = ['common', 'uncommon', 'rare', 'epic', 'legendary'];
function owners(r) {
  if (r.signature_species) return `nur ${r.signature_species} (Signatur)`;
  if (r.element === 'neutral') return 'alle 30 Arten';
  const list = species.filter((s) => s.element === r.element)
    .sort((a, b) => rar.indexOf(a.rarity) - rar.indexOf(b.rarity))
    .map((s) => `${s.id} (${s.rarity[0].toUpperCase()})`);
  return list.join(', ');
}
const pct = (v) => (v ? `${Math.round(v * 100)} %` : '');
function status(r) {
  if (!r.inflict_main) return '';
  return `${r.inflict_main} ${pct(r.inflict_main_chance)} · ${r.inflict_main_turns} Z · Wert ${pct(r.inflict_main_value)}`;
}
function debuff(r) {
  if (!r.inflict_debuff) return '';
  return `${r.inflict_debuff} ${pct(r.inflict_debuff_chance)} · ${r.inflict_debuff_turns} Z · −${pct(r.inflict_debuff_value)}`;
}
function buff(r) {
  const p = [];
  if (r.self_buff) p.push(`${r.self_buff} +${pct(r.self_buff_value)} · ${r.self_buff_turns} Z`);
  if (r.regen_value) p.push(`Regen ${pct(r.regen_value)}/Z · ${r.regen_turns} Z`);
  if (r.cleanse) p.push('Cleanse');
  if (r.self_penalty_stat) p.push(`eigene ${r.self_penalty_stat} −${pct(1 - r.self_penalty_mult)} · ${r.self_penalty_turns} Z`);
  if (r.recoil_value) p.push(`Rückstoss ${pct(r.recoil_value)}`);
  if (r.extra_hit_chance) p.push(`${r.extra_hit_same_target ? 'Serie' : 'Cleave'} ${pct(r.extra_hit_chance)}`);
  return p.join('; ');
}
function old(r) {
  const o = live[r.id];
  if (!o) return 'NEU';
  return `${o.power}P ${o.ap_cost || 'auto '}AP S${(o.unlock_stage || 0) + 1}`;
}

const elements = ['neutral', 'fire', 'ice', 'plant', 'lightning', 'water', 'stone', 'light', 'shadow'];
let md = `# Fähigkeiten-Inventar — Kampf-Design 2026-12-05

Quelle: \`design.js\` → \`ability_defs_after.json\` (= \`supabase/balance_kampf_2026-12-05.sql\`).
Spalte „vorher" = Live-Stand 2026-12-05 (\`live/ability_defs.json\`; dort stand JEDE
Fähigkeit auf Stufe 1, darum zahlte ein Spieler höchstens 4 AP).
Stufe 1/2/3 = \`unlock_stage\` 0/1/2. Z = Züge. Rollen: docs/balancing.md §4e.
${usageFile ? `Nutzung aus \`${usageFile}\`: wie oft die Fähigkeit in den optimierten Builds steckt
(1v1-Panel / Team-3v3, je von 90 Art×Level) und ihr Zugsanteil bei diesen Besitzern.` : ''}

`;
for (const el of elements) {
  const list = rows.filter((r) => r.element === el && !r.signature_species);
  md += `## ${el}\n\n| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer |${usageFile ? ' Builds 1v1/Team | Zugsanteil 1v1/Team |' : ''}\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|${usageFile ? '---|---|' : ''}\n`;
  for (const r of list) md += line(r);
  md += '\n';
}
md += `## Legendäre Signaturen\n\n| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer |${usageFile ? ' Builds 1v1/Team | Zugsanteil 1v1/Team |' : ''}\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|${usageFile ? '---|---|' : ''}\n`;
for (const r of rows.filter((x) => x.signature_species)) md += line(r);

function line(r) {
  const u = usage[r.id];
  return `| ${r.name} (\`${r.id}\`) | ${r.kind} · ${r.target} | ${r.power} | ${r.ap_cost} | ${r.unlock_stage + 1} | ${r.priority || ''} | ${pct(r.heal_pct)} | ${pct(r.lifesteal_pct)} | ${status(r)} | ${debuff(r)} | ${buff(r)} | ${roles[r.id]} | ${old(r)} | ${owners(r)} |${usageFile ? ` ${u ? u.solo + '/' + u.team : '–'} | ${u ? u.soloShare + '/' + u.teamShare : '–'} |` : ''}\n`;
}

// Role census.
const census = {};
for (const r of rows) census[roles[r.id]] = (census[roles[r.id]] || 0) + 1;
md += `\n## Rollen-Zählung\n\n${Object.entries(census).sort((a, b) => b[1] - a[1]).map(([k, v]) => `- ${k}: ${v}`).join('\n')}\n`;
fs.writeFileSync(path.join(__dirname, 'ability_inventory.md'), md);
console.log('rows', rows.length);
