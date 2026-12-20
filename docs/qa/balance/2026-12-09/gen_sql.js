// Generates supabase/balance_systeme_gesamt_2026-12-09.sql: ALL open live
// changes of the 2026-12-09 systems balancing in one idempotent transaction.
// Inputs: live/species_defs.json (live dump), factors_v1.txt (per-species
// combat factor fit), path_v5.txt (Era-I path curve).
// usage (from this folder): node gen_sql.js
const fs = require('fs');
const path = require('path');
const here = (f) => path.join(__dirname, f);
const factors = Object.fromEntries(
  fs.readFileSync(here('factors_v1.txt'), 'utf8').trim().split(',').map((kv) => {
    const [k, v] = kv.split('=');
    return [k.trim(), Math.round(parseFloat(v) * 1000) / 1000];
  }),
);
const species = JSON.parse(fs.readFileSync(here('live/species_defs.json'), 'utf8'));
const keys = ['hp', 'attack', 'defense', 'speed'];
const r4 = (x) => Math.round(x * 10000) / 10000;
const rows = [];
const table = [];
for (const s of species.sort((a, b) => a.id.localeCompare(b.id))) {
  const f = factors[s.id];
  if (f === undefined || f === 1) continue;
  const combat = {};
  for (const k of keys) {
    const c = s.stats[k];
    combat[k] = { growth: r4(c.growth * f), stage_base: c.stage_base.map((b) => r4(b * f)) };
  }
  rows.push(`  ('${s.id}', ${f.toFixed(3)}, '${JSON.stringify(combat)}'::jsonb)`);
  table.push(
    `--   ${s.id.padEnd(12)} ${s.rarity.padEnd(9)} ×${f.toFixed(3)}  hp/atk/def/spd Basis ` +
      keys.map((k) => `${s.stats[k].stage_base[0].toFixed(1)}→${combat[k].stage_base[0].toFixed(1)}`).join(' '),
  );
}

// ── Start-Kits: entry stage = max(kit stage, ability unlock stage); a later
// u0 entry moves down so stage 1 keeps its moves. Same five abilities.
const kits = {
  tidelord: 'spritzer:0,flutwelle:1,regeneration:0,panzerung:0,tsunami:2',
  vineguard: 'rankenhieb:0,blattsturm:1,zeitdruck:0,wurzelgriff:0,gaia_zorn:2',
  infernoclaw: 'funke:0,fokus_schlag:0,kraftakt:1,glutwelle:1,inferno:2',
  mossgator: 'rankenhieb:0,blattsturm:1,kraftakt:1,wurzelgriff:0,gaia_zorn:2',
  voltglider: 'funkenschlag:0,donnerkeil:0,aderlass:1,gewittersturm:1,blitzschlag_final:2',
  shadowmouse: 'schattenkralle:0,nachtschwinge:2,zeitdruck:0,aderlass:1,dunkelpuls:0',
  solarion: 'lichtblitz:0,strahlenstoss:0,prisma_strahl:1,regeneration:0,sonnenzorn:2',
  terraking: 'steinwurf:0,felsschlag:0,kraftakt:1,erdstoss:0,gebirgszorn:2',
  thunderwake: 'funkenschlag:0,donnerkeil:0,kraftakt:1,gewittersturm:1,blitzschlag_final:2',
  umbros: 'schattenkralle:0,nachtschwinge:2,kampfrausch:0,dunkelpuls:0,finsternis:1',
  nightblade: 'schattenkralle:0,biss:0,nachtschwinge:2,dunkelpuls:0,finsternis:1',
  sprout: 'rankenhieb:0,blattsturm:1,aderlass:1,wurzelgriff:0,regeneration:2',
};
const kitSql = Object.entries(kits).map(([id, k]) => {
  const json = JSON.stringify(k.split(',').map((e) => ({ id: e.split(':')[0], unlock_stage: +e.split(':')[1] })));
  // sanity: same ability set as live
  const live = species.find((s) => s.id === id);
  const a = live.abilities.map((e) => e.id).sort().join(',');
  const b = k.split(',').map((e) => e.split(':')[0]).sort().join(',');
  if (a !== b) throw new Error(`kit ${id}: ability set differs (${a} vs ${b})`);
  return `update public.species_defs set abilities = '${json}'::jsonb where id = '${id}';`;
}).join('\n');

// ── Pfad Ära I Knoten 3–19 (Boss 20 bleibt).
const pathSpec = fs.readFileSync(here('path_v5.txt'), 'utf8').trim();
const pathSql = pathSpec.split(';').map((kv) => {
  const [n, es] = kv.split('=');
  const json = JSON.stringify(es.split('+').map((e) => ({ level: +e.split(':')[1], speciesId: e.split(':')[0] })));
  return `update public.path_nodes set enemies = '${json}'::jsonb where node_order = ${n} and not is_boss;`;
}).join('\n');

// ── Option: Common-Evolution +1 Level (absolute Werte, idempotent).
const evoOpt = species.filter((s) => s.rarity === 'common').sort((a, b) => a.id.localeCompare(b.id))
  .map((s) => `-- update public.species_defs set evo_level_1 = ${s.evo_level_1 + 1}, evo_level_2 = ${s.evo_level_2 + 1} where id = '${s.id}';  -- war ${s.evo_level_1}/${s.evo_level_2}`)
  .join('\n');

const sql = `-- ═══════════════════════════════════════════════════════════════════════════
-- balance_systeme_gesamt_2026-12-09.sql — ALLE offenen Live-Änderungen des
-- Systems-Balancings 2026-12-09 in EINER Transaktion. Ersetzt die nie
-- angewendete balance_arten_pfad_2026-12-09.sql (gelöscht).
--
-- ANWENDUNG (vom User): Supabase SQL-Editor → Datei einfügen → Run, oder
--   supabase db query --linked -f supabase/balance_systeme_gesamt_2026-12-09.sql
-- Danach App neu laden (Defs werden beim Start geladen). IDEMPOTENT: ein
-- zweiter Lauf ändert nichts (absolute Werte; die Gen-Skalierung rechnet gegen
-- den aktuellen Art-Wert, beim zweiten Lauf ist der Faktor 1).
-- Vorher NICHT nötig: andere Dateien. Bereits live (geprüft 2026-12-09):
-- balance_alles_2026-11-29, balance_kampf_2026-12-05, kill_xp_1_8,
-- kill_xp_factor_6, gold_2026_11, aufbau_kurven, expedition_2026-11-30,
-- tiger_fire_starter. NICHT ausführen (überholt): balance_aufbau_2026-11,
-- set_ability_power_and_ap, set_ability_unlock_stages.
--
-- Inhalt (Herleitung docs/balancing.md §4f + §4g, Rohdaten
-- docs/qa/balance/2026-12-09/):
--  1. Kampfwerte je Art (Faktor 0,90–1,10 auf HP/ATK/DEF/SPD-Kurven) +
--     Gene bestehender Monster mitskaliert (User 2026-11-29).
--  2. Start-Kits von 12 Arten: Einträge, die vor ihrer Freischalt-Stufe
--     standen (die Engine liess sie still weg), auf die echte Stufe; ein
--     späterer Stufe-1-Zug rückt nach. Gleiche fünf Fähigkeiten, AP/Stufen
--     der Fähigkeiten (balance_kampf_2026-12-05) unverändert.
--  3. Pfad Ära I, Knoten 3–19: Kurve „Kampagne schwierig" (User 2026-12-09).
--  4. Pfad-Belohnungen: Kampfschule auf Knoten 6, Brutstätte + Zuchthütte von
--     Knoten 14 auf Knoten 9, Fischköder auf Knoten 3/7/11/13/16 (5 statt 2).
--  5. (auskommentiert) Option Common-Evolution +1 Level — Entscheidung User.
--
-- 1. Arten-Faktoren (Rundlauf innerhalb der Seltenheit vorher 15–74 %,
--    nachher 48–53 %, Nightblade 40 % am Deckel 1,10):
${table.join('\n')}
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- ── 1. Kampfwerte je Art + Gene ─────────────────────────────────────────────
do $fit$
begin
drop table if exists _fit;
create temp table _fit (id text primary key, f numeric not null, combat jsonb not null);
insert into _fit (id, f, combat) values
${rows.join(',\n')};

-- Gene aller bestehenden Monster (VOR dem Arten-Update, sonst alt = neu).
update public.creatures c
set stat_base = c.stat_base || coalesce((
      select jsonb_object_agg(k, round(((c.stat_base->>k)::numeric
        * (r.combat->k->'stage_base'->>0)::numeric
        / (s.stats->k->'stage_base'->>0)::numeric), 4))
      from jsonb_object_keys(r.combat) as k
      where c.stat_base ? k
        and (s.stats->k->'stage_base'->>0)::numeric > 0), '{}'::jsonb),
    stat_slope = c.stat_slope || coalesce((
      select jsonb_object_agg(k, round(((c.stat_slope->>k)::numeric
        * (r.combat->k->>'growth')::numeric
        / (s.stats->k->>'growth')::numeric), 4))
      from jsonb_object_keys(r.combat) as k
      where c.stat_slope ? k
        and (s.stats->k->>'growth')::numeric > 0), '{}'::jsonb)
from _fit r
join public.species_defs s on s.id = r.id
where c.species_id = r.id;

-- Arten (absolute Werte).
update public.species_defs s
set stats = s.stats || r.combat
from _fit r
where s.id = r.id;
drop table if exists _fit;
end $fit$;

-- ── 2. Start-Kits (14 Lücken in 12 Arten) ──────────────────────────────────
-- Gemessen: Starter-Paare und -Spiegel mit korrigiertem Kit unverändert
-- (inf>tid 1 %, inf>vin 100 %, tid>vin 2 %, Spiegel 49–51 %), das Spiel
-- zeigt nur keine Züge mehr an, die im Kampf fehlen.
${kitSql}

-- ── 3. Pfad Ära I, Knoten 3–19 (Boss Knoten 20 bleibt: Solarion 12 + Vineguard 10)
-- Ziel (User 2026-12-09): wer NUR den Pfad kämpft, scheitert ab Mitte Ära I
-- regelmässig; wer trainiert/fängt/züchtet (+2 Level, volle Party), gewinnt
-- meist. Gemessen (campaign-Probe, 120 Kampagnen je Starter-Mix):
--   Knoten  1–9 : Pfad-only Erstversuch 83–100 %, mit Nebenaktivität 90–100 %
--   Knoten 10–14: Pfad-only 43–79 %,  mit Nebenaktivität 62–85 %
--   Knoten 15–19: Pfad-only  9–37 %,  mit Nebenaktivität 73–88 %
--   Boss 20     : Pfad-only 13 %,     mit Nebenaktivität 68 % (unverändert)
-- Knoten 3–5 typ-fair (Stein/Blitz/Eis statt Schatten/Schatten/Pflanze):
-- vorher Tidelord 82/42/69 %, jetzt alle Starter 83–98 %.
-- Ab Knoten 6 bewusst Gegner = Party (2v2, ab 16 3v3) statt der früheren
-- Faustregel „Gegner ≤ Party − 1" (balance-systems 2026-11-29).
${pathSql}

-- ── 4. Pfad-Belohnungen ────────────────────────────────────────────────────
-- 4a. Kampfschule auf Knoten 6 (bisher ohne Knoten = ab Start frei, weil
--     building_defs keine Zeile hat und der Code-Fallback gilt). Ab Knoten 6
--     braucht der Spieler Training für die Wand ab Knoten 10.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         coalesce(rewards->'buildings', '[]'::jsonb) || '["combat_school"]'::jsonb)
 where node_order = 6 and not is_boss
   and not coalesce(rewards->'buildings', '[]'::jsonb) ? 'combat_school';

-- 4b. Brutstätte + Zuchthütte von Knoten 14 auf Knoten 9.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('hatchery', 'breeding_hut')))
 where node_order <> 9 and rewards->'buildings' ?| array['hatchery', 'breeding_hut'];
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         coalesce(rewards->'buildings', '[]'::jsonb) || '["hatchery", "breeding_hut"]'::jsonb)
 where node_order = 9 and not is_boss
   and not coalesce(rewards->'buildings', '[]'::jsonb) ?| array['hatchery', 'breeding_hut'];

-- 4c. Fischköder: je 1 auf Knoten 3, 7, 11, 13, 16 (bisher nur 7 und 16).
--     Ära I ab Pfad 5 Köder + Startziele 3 + Truhe Tag 5/7; Fang bleibt
--     Nebenaktivität (Köder günstiger herstellbar, siehe item_definitions).
update public.path_nodes
   set rewards = jsonb_set(rewards, '{items}',
         coalesce(rewards->'items', '{}'::jsonb) || '{"catch_lure": 1}'::jsonb)
 where node_order in (3, 7, 11, 13, 16) and not is_boss;

-- ── 5. OPTION (auskommentiert): Common-Evolution +1 Level ──────────────────
-- Lv 10 (Ära-I-Kappe), Rundlauf über alle Arten: Common 60 %, Uncommon 35 %,
-- Rare 42 %, Epic 56 % — frisch evolvierte Commons (Evolution meist Lv 10)
-- schlagen nicht evolvierte Uncommon/Rare. Mit +1: 43 / 45 / 52 / 66 %
-- (Leiter stimmt), Lv 20 unverändert (36/51/56/67). Preis: 5 von 10 Commons
-- evolvieren erst in Ära II, und der Nebenaktivitäts-Spieler verliert am
-- Boss 68 → 49 %. Empfehlung: NICHT ausführen (siehe Bericht).
${evoOpt}

commit;

-- Kontrolle nachher (lesend):
-- select node_order, enemies, rewards from public.path_nodes where node_order <= 20 order by 1;
-- select id, abilities from public.species_defs where id in ('tidelord','vineguard','infernoclaw');
-- select id, round((stats->'attack'->'stage_base'->>0)::numeric, 1) atk from public.species_defs order by 1;
`;
fs.writeFileSync(path.join(__dirname, '../../../../supabase/balance_systeme_gesamt_2026-12-09.sql'), sql);
console.log(table.join('\n'));
