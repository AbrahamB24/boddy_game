-- User 2026-12-26: one Scout Post per settlement; Storehouse and Gold Vault
-- without a limit (max_count 0). The live rows override the code defaults.
update public.building_defs set max_count = 1 where id = 'scout_post';
update public.building_defs set max_count = 0 where id in ('storehouse', 'gold_vault');
