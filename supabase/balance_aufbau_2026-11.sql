-- !! ÜBERHOLT (2026-11-28b): NICHT mehr ausführen — ersetzt durch
-- !! supabase/balance_aufbau_kurven_2026-11.sql (mult 0.2 statt 0.5, Knoten-Fix
-- !! dort übernommen).
-- ═══════════════════════════════════════════════════════════════════════════
-- Balance-Lauf Aufbau 2026-11-28 — Live-Werte für Städteausbau/Produktion
--
-- Im Supabase SQL-Editor als EIN Skript ausführen, danach App neu laden.
-- Idempotent: ein zweiter Lauf ändert nichts mehr.
--
-- Herleitung: docs/balancing.md §2 (Holz/Stein am Schrittmodell) und §4.
-- Code-Default: lib/features/settlement/data/building_effects.dart
--   (kWoodStonePostMult), Test test/build_economy_test.dart.
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- ── 1. Holz/Stein-Posten: mult 2 → 0.5 ─────────────────────────────────────
-- Bei 2 brachte EIN Starter (Produktion 36) im L1-Holzfäller 72 Holz/h
-- (live gemessen: HUD 21 → 96 Holz/h bei 105 % Energie) — 3,6× die Burg und
-- mehr als derselbe Starter auf einem Sammel-Trip. Die volle Ära-I-Siedlung
-- war ab Tag 4 bezahlbar (Ziel: Ära I in 5–7 Tagen). Mit 0.5: Tag 6.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case when e->>'type' = 'workshop'
                        and e->>'stat' = 'production'
                        and e->>'resource' in ('wood', 'stone')
                       then jsonb_set(e, '{mult}', '0.5'::jsonb)
                       else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id in ('small_wood_camp', 'large_wood_camp', 'small_quarry', 'large_quarry');

-- ── 2. Tote Pfad-Belohnungen (Umbenennung rename_era1_ids.sql) ──────────────
-- Knoten 7 gibt `large_stone_camp` aus — die Def ist seit der Umbenennung
-- retired (heute `large_quarry`), der Grosse Steinbruch ist dadurch NIE
-- baubar, während der Grosse Holzfäller ab Kampf 6 kommt.
-- Knoten 9 gibt `house` aus — die Def heisst seit der Umbenennung
-- `large_house` (Longhouse); auch die ist dadurch nie baubar.
update public.path_nodes
   set rewards = jsonb_set(
         rewards, '{buildings}',
         (select coalesce(jsonb_agg(
                    case x when 'large_stone_camp' then 'large_quarry'
                           when 'house'            then 'large_house'
                           else x end), '[]'::jsonb)
            from jsonb_array_elements_text(rewards->'buildings') as t(x)))
 where id in ('node_7', 'node_9')
   and rewards ? 'buildings';

commit;

-- ═══════════════════════════════════════════════════════════════════════════
-- NICHT automatisch — bitte selbst entscheiden und dann einkommentieren
-- ═══════════════════════════════════════════════════════════════════════════

-- (a) Knoten 18 gibt `special_materials_e1` / `special_treasury_e1` aus. Beide
--     ids existieren live nicht mehr (rename_era1_ids.sql: → church /
--     marketplace), und `church`/`marketplace` gibt es in building_defs auch
--     nicht. Die Belohnung ist leer. Welche Gebäude sollen dort hin?

-- (b) Nie freigeschaltet, weil kein Pfad-Knoten sie vergibt: Trade Center
--     (Markt/Item-Shop — die einzige Gold-Senke neben Skips), Training
--     Grounds, Caravanserai, Butcher Shop (einzige Gebäude-Fellquelle).
--     Der Code-Seed (kBuildingUnlockBattle) hatte trading_post auf Kampf 11:
-- update public.path_nodes
--    set rewards = jsonb_set(rewards, '{buildings}',
--          coalesce(rewards->'buildings', '[]'::jsonb) || '["trading_post"]'::jsonb)
--  where id = 'node_11'
--    and not coalesce(rewards->'buildings', '[]'::jsonb) ? 'trading_post';

-- (c) tuning_settlement weicht von den Code-Defaults ab, die am 2026-09-28
--     entschieden wurden (docs/balancing.md §4): live buildPointsForHalfTime
--     100 (Code 140) und breedingK 60 (Code 260). Falls die Live-Werte nicht
--     bewusst zurückgedreht wurden:
-- update public.game_config
--    set value = value || '{"buildPointsForHalfTime": 140, "breedingK": 260}'::jsonb
--  where key = 'tuning_settlement';
