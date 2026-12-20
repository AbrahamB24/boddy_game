-- ═══════════════════════════════════════════════════════════════════════════
-- Ära I: alle Gebäude gehen bis Stufe 10 (User 2026-12-16)
--
-- Vorher: die zivilen Ära-I-Gebäude standen auf {"1":3,"2":6,"3":9,"4":10,...}.
-- Jetzt: Stufe 10 schon in Ära I, passend zum Monsterlevel-Limit (Lv 10).
-- Holzfäller und Steinbruch standen schon auf 10.
--
-- Im Supabase SQL-Editor ausführen, danach App neu laden. Idempotent.
-- Code-Default: _rosterCapCivic in building_definitions.dart.
-- Die Kosten pro Stufe bleiben auf der globalen Kurve (buildingCostGrowth,
-- buildingTimeGrowth) — Stufe 1–3 kosten also exakt wie bisher.
-- ═══════════════════════════════════════════════════════════════════════════

update public.building_defs
set metadata = jsonb_set(
  coalesce(metadata, '{}'::jsonb),
  '{maxLevelPerEra}',
  '{"1":10,"2":10,"3":10,"4":10,"5":10,"6":10,"7":10,"8":10}'::jsonb
)
where id in (
  'small_house', 'large_house', 'fish_shop', 'builder_camp', 'healing_hut',
  'combat_school', 'breeding_hut', 'hatchery', 'scout_post', 'caravanserai',
  'storehouse', 'gold_vault'
);

-- Kontrolle: alle zwölf müssen 10 zeigen.
select id, metadata->'maxLevelPerEra'->>'1' as era1_cap
from public.building_defs
where id in (
  'small_house', 'large_house', 'fish_shop', 'builder_camp', 'healing_hut',
  'combat_school', 'breeding_hut', 'hatchery', 'scout_post', 'caravanserai',
  'storehouse', 'gold_vault'
)
order by id;
