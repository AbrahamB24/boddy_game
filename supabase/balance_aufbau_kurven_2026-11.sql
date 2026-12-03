-- ═══════════════════════════════════════════════════════════════════════════
-- Balance-Lauf "Aufbau-Kurven" 2026-11-28b — Live-Werte für Grundproduktion,
-- Level-Kurven, Bau-Slots/Warteschlange und Expeditionen
--
-- ERSETZT supabase/balance_aufbau_2026-11.sql (2026-11-28, erster Lauf):
--   * Holz/Stein-Posten mult  2 (live) → 0.2   (der erste Lauf wollte 0.5 —
--     DIESER Wert gilt, die alte Datei NICHT mehr ausführen)
--   * die Pfad-Knoten-Korrektur (Knoten 7/9) ist unten übernommen.
--
-- Im Supabase SQL-Editor als EIN Skript ausführen, danach App neu laden.
-- Idempotent: ein zweiter Lauf ändert nichts mehr.
--
-- Herleitung: docs/balancing.md §11 (Benchmarks, Zielkurven, Messung),
-- Simulator docs/qa/balance/2026-11-28b/sim2.js.
-- Code-Defaults: building_effects.dart (kWoodStonePostMult, builder_camp),
-- building_definitions.dart (idleProductionAt, globale Kurven),
-- core/tuning/dials.dart (neue Dials), services/gold_economy.dart (Skip).
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- ── 1. Holz/Stein-Posten: mult → 0.2 ────────────────────────────────────────
-- Seit diesem Lauf produziert jedes Gebäude auch LEER eine Grundrate
-- (20 Punkte × mult pro Grundplatz, +30 %/Level, energieunabhängig). Der
-- Arbeiter ist der Bonus obendrauf: ein Ø-Monster ≈ 4 Holz/h, so viel wie der
-- leere L1-Holzfäller selbst. Mit 0.5 obendrauf lag der Gebäude-Anteil bei
-- ~70 % und die Lager liefen ab Tag 3 über.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case when e->>'type' = 'workshop'
                        and e->>'stat' = 'production'
                        and e->>'resource' in ('wood', 'stone')
                       then jsonb_set(e, '{mult}', '0.2'::jsonb)
                       else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id in ('small_wood_camp', 'large_wood_camp', 'small_quarry', 'large_quarry');

-- ── 2. Builder Camp: 2. Bau-Slot schon auf Level 1 (war Level 3) ────────────
-- "1 Slot am Anfang, 2 früh freischaltbar" — das Camp kommt mit Kampf 4.
-- Der Code übernimmt die Stufen-Leiter aus der DB-Zeile, darum hier.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case when e->>'type' = 'buildSlots'
                       then e || '{"value": 1, "levelSteps": {"15": 1}}'::jsonb
                       else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id = 'builder_camp';

-- ── 2b. Scout Post: 2 Trupps ab Level 1 (live: value 0 + Basis-Pool 1) ──────
-- Code-Default ist value 2 (building_effects.dart), die DB-Zeile gewinnt aber.
-- Zusammen mit baseExpeditionSlots 0 (Abschnitt 4) ergibt das 2 Trupps, die
-- nur der Scout Post liefert; die Stufen +1 bei 3/9/15/21 bleiben.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case when e->>'type' = 'expeditionSlots'
                       then jsonb_set(e, '{value}', '2'::jsonb)
                       else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id = 'scout_post';

-- ── 3. Globale Level-Kurven statt Faktor pro Gebäude ────────────────────────
-- Jede Zeile trug ihren eigenen costFactor (1.3) / timeFactor (1.3 oder 1.55)
-- in metadata. Ohne diese Schlüssel folgt das Gebäude den Dials
-- buildingCostGrowth (×1.5/Level) und buildingTimeGrowth (×2/Level) — auch
-- jedes neue oder umbenannte Gebäude. Einzelwerte, die später bewusst im
-- Dev Mode gesetzt werden, gelten weiterhin.
update public.building_defs
   set metadata = metadata - 'costFactor' - 'timeFactor',
       updated_at = now()
 where metadata ?| array['costFactor', 'timeFactor'];

-- ── 4. Dials (tuning_settlement) ────────────────────────────────────────────
--   baseQueueSlots     0 → 1   eine vorbezahlte Baustelle in der Warteschlange
--                              (Sim: volle Ära-I-Siedlung Tag 8,0 → 6,3)
--   baseExpeditionSlots 1 → 0  der Scout Post ist die GANZE Quelle (User
--                              2026-07-29: "ohne scout post darf keine
--                              expedition möglich sein"); seine 2 Trupps
--                              kommen aus Abschnitt 2b
--   buildingCostGrowth  1.5    neu (war pro Gebäude 1.3)
--   buildingTimeGrowth  2.0    neu (war pro Gebäude 1.3 / 1.55)
--   idleBasePoints      20     neu: leeres Gebäude = Monster mit 20 Punkten
--   idleBaseGrowth      0.3    neu: +30 %/Level
update public.game_config
   set value = value || '{
         "baseQueueSlots": 1,
         "baseExpeditionSlots": 0,
         "buildingCostGrowth": 1.5,
         "buildingTimeGrowth": 2.0,
         "idleBasePoints": 20,
         "idleBaseGrowth": 0.3
       }'::jsonb
 where key = 'tuning_settlement';

-- ── 5. Tote Pfad-Belohnungen (aus balance_aufbau_2026-11.sql übernommen) ────
-- Knoten 7 gibt `large_stone_camp` aus (retired, heute `large_quarry`),
-- Knoten 9 `house` (heute `large_house`) — beide dadurch nie baubar.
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
-- (unverändert aus balance_aufbau_2026-11.sql)
-- ═══════════════════════════════════════════════════════════════════════════

-- (a) Knoten 18 vergibt `special_materials_e1` / `special_treasury_e1` —
--     beide ids existieren live nicht. Welche Gebäude sollen dort hin?

-- (b) Nie freigeschaltet (kein Knoten): Trade Center, Training Grounds,
--     Caravanserai, Butcher Shop. Vorschlag Trade Center auf Knoten 11:
-- update public.path_nodes
--    set rewards = jsonb_set(rewards, '{buildings}',
--          coalesce(rewards->'buildings', '[]'::jsonb) || '["trading_post"]'::jsonb)
--  where id = 'node_11'
--    and not coalesce(rewards->'buildings', '[]'::jsonb) ? 'trading_post';

-- (c) Live weicht von den 2026-09-28 entschiedenen Code-Defaults ab:
--     buildPointsForHalfTime 100 (Code 140), breedingK 60 (Code 260).
-- update public.game_config
--    set value = value || '{"buildPointsForHalfTime": 140, "breedingK": 260}'::jsonb
--  where key = 'tuning_settlement';
