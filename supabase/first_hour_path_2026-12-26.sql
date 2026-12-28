-- First-hour pass 2026-12-26: battles 5-8 milder, so a starter around level
-- 6-8 gets through them in the first hour (measured with the combat probe,
-- docs/balancing.md "Erste Spielstunde"). Only the enemies change; rewards stay.
update public.path_nodes set enemies = '[{"speciesId":"cragmole","level":7}]'::jsonb where id = 'node_5';
update public.path_nodes set enemies = '[{"speciesId":"emberkit","level":6},{"speciesId":"mossgator","level":5}]'::jsonb where id = 'node_6';
update public.path_nodes set enemies = '[{"speciesId":"glimmergnaw","level":6},{"speciesId":"umbros","level":6}]'::jsonb where id = 'node_7';
update public.path_nodes set enemies = '[{"speciesId":"prismalynx","level":7},{"speciesId":"umbros","level":6}]'::jsonb where id = 'node_8';
