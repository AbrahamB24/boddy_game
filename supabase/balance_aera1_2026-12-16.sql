-- Ära I mit allen drei Startern (balance-tester 2026-12-16, docs/balancing.md §13).
-- NICHT automatisch angewendet — bitte selbst im SQL-Editor ausführen.
-- Reihenfolge: nach balance_pfad_haerter_2026-12-12.sql (ersetzt dessen Gegnerlisten 3–19).
-- Hinweis: era1_building_level_10_2026-12.sql ist live offenbar schon angewendet
-- (building_defs zeigen Kappe 10, Dump 2026-12-16); es muss nicht erneut laufen.

-- ── 1. Aufbau-Dials (tuning_settlement) ─────────────────────────────────────
--   baseBuildSlots      1   → 2     "mehrere Dinge parallel" ab Minute 1
--   buildingCostGrowth  1.5 → 1.35  L10 ≈ 15× statt 38× der L1-Kosten
--   buildingTimeGrowth  2.0 → 1.8   L10 eines 6-min-Gebäudes ≈ 11 h statt 26 h
--   (baseQueueSlots bleibt 1: mit 2 füllt ein aktiver Spieler alle 19 Gebäude
--    schon an Tag 6 auf L5 — kein langer Schwanz mehr.)
-- Die Bauzeit-Kappen L1 60 s / L2 4 min und die neue Ziel-Leiter sind Code
-- (kein DB-Wert), sie kommen mit dem App-Update.
update public.game_config
   set value = value || '{
         "baseBuildSlots": 2,
         "buildingCostGrowth": 1.35,
         "buildingTimeGrowth": 1.8
       }'::jsonb
 where key = 'tuning_settlement';

-- ── 2. Pfad Ära I, typ-ausgewogen (Knoten 3–20) ─────────────────────────────
-- Gewählt aus Gewinnkurven pro Starter (curves2.json, 100 Kämpfe je Punkt,
-- echte CombatEngine, Live-Arten): bis Knoten 4 leicht für alle drei Starter,
-- ab Knoten 5 liegt das Level mit 50 % Sieg (L50) über dem Pfad-only-Level,
-- Knoten 16–19 bei Teamlevel 10 ~62–86 %, Boss (vorher solarion 16 + vineguard 13)
-- jetzt solarion 15 + vineguard 12: bei Lv 10 Feuer 44 / Wasser 72 / Pflanze 43 %. Der alte Pfad war je Starter
-- schief (Feuer: Knoten 5 trivial, Wasser: Knoten 4/5 fast unschaffbar,
-- Pflanze: Knoten 8/14 Durchmarsch).
update public.path_nodes set enemies = '[{"level":4,"speciesId":"sparkit"}]'::jsonb where node_order = 3 and not is_boss;
update public.path_nodes set enemies = '[{"level":5,"speciesId":"sparkit"}]'::jsonb where node_order = 4 and not is_boss;
update public.path_nodes set enemies = '[{"level":6,"speciesId":"cragmole"},{"level":5,"speciesId":"shadowmouse"}]'::jsonb where node_order = 5 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"emberkit"},{"level":8,"speciesId":"mossgator"}]'::jsonb where node_order = 6 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"glimmergnaw"},{"level":8,"speciesId":"umbros"}]'::jsonb where node_order = 7 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"prismalynx"},{"level":9,"speciesId":"umbros"}]'::jsonb where node_order = 8 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"blazeling"},{"level":10,"speciesId":"sprout"}]'::jsonb where node_order = 9 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"cinderhawk"},{"level":9,"speciesId":"mossgator"}]'::jsonb where node_order = 10 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"prismalynx"},{"level":10,"speciesId":"nightblade"}]'::jsonb where node_order = 11 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"voltglider"},{"level":12,"speciesId":"glacielle"}]'::jsonb where node_order = 12 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"cragmole"},{"level":12,"speciesId":"nightblade"}]'::jsonb where node_order = 13 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"glimmergnaw"},{"level":11,"speciesId":"umbros"}]'::jsonb where node_order = 14 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"cinderhawk"},{"level":12,"speciesId":"mossgator"}]'::jsonb where node_order = 15 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"cragmole"},{"level":12,"speciesId":"nightblade"},{"level":11,"speciesId":"glacielle"}]'::jsonb where node_order = 16 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"thunderwake"},{"level":11,"speciesId":"permafrost"},{"level":10,"speciesId":"cragmole"}]'::jsonb where node_order = 17 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":11,"speciesId":"umbros"},{"level":10,"speciesId":"permafrost"}]'::jsonb where node_order = 18 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"cinderhawk"},{"level":11,"speciesId":"tidelord"},{"level":10,"speciesId":"mossgator"}]'::jsonb where node_order = 19 and not is_boss;
update public.path_nodes set enemies = '[{"level":15,"speciesId":"solarion"},{"level":12,"speciesId":"vineguard"}]'::jsonb where node_order = 20 and is_boss;

-- ── 3. Tote Pfad-Belohnungen ────────────────────────────────────────────────
-- Knoten 6 gibt large_wood_camp, Knoten 7 large_quarry aus — beide Gebäude gibt
-- es nicht mehr (Sägewerk/Steinmetz ersetzen sie). Nur diese Ids werden entfernt.
update public.path_nodes
   set rewards = jsonb_set(
         rewards, '{buildings}',
         coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                    where b #>> '{}' not in ('large_wood_camp', 'large_quarry')), '[]'::jsonb))
 where node_order in (6, 7) and rewards ? 'buildings';
