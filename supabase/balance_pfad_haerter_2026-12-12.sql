-- Pfad Ära I, härtere Kurve (User 2026-12-12: "ab Kampf 4 kein Durchmarsch, Boss herausfordernd").
-- Ersetzt die Gegnerlisten der Knoten 3–20 aus balance_systeme_gesamt_2026-12-09.sql.
-- Messung (Probe campaign, 120 Läufe, alle 3 Starter, Erstversuch):
--   Pfad-only: Knoten 3–4 ~70 %, 5–6 24–35 %, 7–15 31–67 %, 16–19 9–22 %, Boss 7 %
--   Nebenaktivität (+2 Lv, volle Party): 3–4 ~90 %, 5–6 39–47 %, 10–15 35–87 %, 16–19 44–75 %, Boss 40 %
-- Knoten 1–2 sind Tutorial (Stat-Faktor im Code), hier nicht angefasst.
update public.path_nodes set enemies = '[{"level":6,"speciesId":"pebblet"}]'::jsonb where node_order = 3 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"zappuppy"}]'::jsonb where node_order = 4 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"snowmote"}]'::jsonb where node_order = 5 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"vineguard"},{"level":5,"speciesId":"shadowmouse"}]'::jsonb where node_order = 6 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"prismalynx"},{"level":7,"speciesId":"droplet"}]'::jsonb where node_order = 7 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"waveshark"},{"level":10,"speciesId":"sparkit"}]'::jsonb where node_order = 8 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"waveshark"},{"level":11,"speciesId":"emberkit"}]'::jsonb where node_order = 9 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"vineguard"},{"level":8,"speciesId":"frostpup"}]'::jsonb where node_order = 10 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":10,"speciesId":"umbros"}]'::jsonb where node_order = 11 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"tidewhisker"},{"level":12,"speciesId":"cragmole"}]'::jsonb where node_order = 12 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"permafrost"},{"level":11,"speciesId":"mossgator"}]'::jsonb where node_order = 13 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"thunderwake"},{"level":11,"speciesId":"thornwood"}]'::jsonb where node_order = 14 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"infernoclaw"},{"level":11,"speciesId":"voltglider"}]'::jsonb where node_order = 15 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":11,"speciesId":"tidelord"},{"level":10,"speciesId":"glacielle"}]'::jsonb where node_order = 16 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"tidelord"},{"level":11,"speciesId":"nightblade"},{"level":10,"speciesId":"blazeling"}]'::jsonb where node_order = 17 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"prismalynx"},{"level":12,"speciesId":"permafrost"},{"level":10,"speciesId":"cinderhawk"}]'::jsonb where node_order = 18 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"thunderwake"},{"level":11,"speciesId":"glimmergnaw"},{"level":11,"speciesId":"tidewhisker"}]'::jsonb where node_order = 19 and not is_boss;
update public.path_nodes set enemies = '[{"level":16,"speciesId":"solarion"},{"level":13,"speciesId":"vineguard"}]'::jsonb where node_order = 20 and is_boss;
