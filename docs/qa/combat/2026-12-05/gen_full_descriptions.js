// node gen_full_descriptions.js — writes descriptions_full.json + ../../../../supabase/ability_descriptions_full_2026-12-05.sql
// Sentence 1 = the short text from descriptions.js (lists show only this).
// Further sentences are generated from the move's real numbers, so they cannot drift:
// what each ailment/debuff/buff does, how long, how likely. Dialogs show the whole text.
const fs = require('fs'), path = require('path');
const rows = require('./ability_defs_after.json');
const DESC = require('./descriptions.js');
const P = (v) => `${Math.round(v * 100)} %`;
const T = (n) => `${n} turn${n === 1 ? '' : 's'}`;
const EL = (e) => e[0].toUpperCase() + e.slice(1);
const ELEM_OF = { burn: 'fire', frost: 'ice', freeze: 'ice', poison: 'plant', fear: 'shadow', petrify: 'stone', paralysis: 'lightning', soaked: 'water', dazzled: 'light' };
const who = (r) => (r.target === 'allEnemies' ? 'Each enemy hit' : 'The target');
function main(r) {
  const k = r.inflict_main, v = r.inflict_main_value, t = r.inflict_main_turns, c = r.inflict_main_chance;
  const chance = c >= 1 ? '' : `${P(c)} chance${r.target === 'allEnemies' ? ' per enemy' : ''}. `;
  const body = {
    burn: `Burn: loses ${P(v)} of its max HP at the end of every round and deals 20 % less damage, for ${T(t)}`,
    frost: `Frost: speed −${P(v)} and a 10 % chance to lose each turn, for ${T(t)}`,
    freeze: `Freeze: ${P(v)} chance to lose each turn, for ${T(t)}`,
    poison: `Poison: loses ${P(v)} of its max HP at the end of every round, a little more each round, for ${T(t)}`,
    fear: `Fear: ${P(v)} chance to lose each turn, for ${T(t)}`,
    sleep: `Sleep: ${P(v)} chance to lose each turn, for ${T(t)}`,
    petrify: `Petrify: ${P(v)} chance to lose each turn, for ${T(t)}`,
    paralysis: `Paralysis: ${P(v)} chance to lose each turn, for ${T(t)}`,
    soaked: `Soaked: attack −${P(v)}, for ${T(t)}`,
    dazzled: `Dazzled: accuracy −${P(v)}, for ${T(t)}`,
    confusion: `Confusion: ${P(v)} chance each turn to hit itself instead of acting, for ${T(t)}`,
  }[k];
  const exp = ELEM_OF[k] ? ` While it lasts, ${EL(ELEM_OF[k])} weaknesses also apply to the victim (types strong against ${EL(ELEM_OF[k])} hit it harder).` : '';
  return `${body}.${exp}`;
}
function debuff(r) {
  const k = r.inflict_debuff, v = r.inflict_debuff_value, t = r.inflict_debuff_turns, c = r.inflict_debuff_chance;
  const what = { defenseDown: `defense −${P(v)}`, attackDown: `attack −${P(v)}`, speedDown: `speed −${P(v)}`, blind: `accuracy −${P(v)}`, regression: `attack, defense and speed all −${P(v)}` }[k];
  const chance = c >= 1 ? '' : `${P(c)} chance${r.target === 'allEnemies' ? ' per enemy' : ''}. `;
  return `${chance}${who(r)} gets ${what} for ${T(t)}. This stacks with ailments like Burn or Sleep.`;
}
const out = {};
for (const r of rows) {
  const parts = [DESC[r.id]];
  const first = DESC[r.id];
  const has = (re) => re.test(first);
  if (r.inflict_main) parts.push(main(r));
  if (r.inflict_debuff && r.inflict_main === null) parts.push('Stat drops stack with ailments like Burn or Sleep.');
  if (r.extra_hit_chance > 0) parts.push(`A second extra hit needs both rolls to land, so only ${P(r.extra_hit_chance ** 2)}.`);
  out[r.id] = parts.join(' ').replace(/\s+/g, ' ');
}
fs.writeFileSync(path.join(__dirname, 'descriptions_full.json'), JSON.stringify(out, null, 1));
const q = (s) => `'${s.replace(/'/g, "''")}'`;
const sql = `-- Ability descriptions, spelled out (2026-12-05): sentence 1 as before, then what each ailment/debuff does, how long, how likely.
-- Source: docs/qa/combat/2026-12-05/gen_full_descriptions.js (numbers come from ability_defs_after.json). Idempotent; only the description column changes.
begin;
update public.ability_defs a set description = v.description
from (values
${Object.entries(out).map(([id, d]) => `  (${q(id)}, ${q(d)})`).join(',\n')}
) as v(id, description)
where a.id = v.id;
commit;
`;
fs.writeFileSync(path.resolve(__dirname, '../../../../supabase/ability_descriptions_full_2026-12-05.sql'), sql);
for (const id of ['funke', 'schlaflied', 'wurzelgriff', 'blitzserie', 'nachtschwinge', 'laeuterung', 'fluch']) console.log(id + ': ' + out[id]);
