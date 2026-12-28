-- Balance Ära II (balance-tester 2026-12-25) — NOT applied. Run in the SQL editor
-- AFTER aufbau_pyramide_2026-12-24.sql (re-running that file wipes node_20's gold
-- again: it shallow-merges "items").
-- docs/balancing.md §16.
--
-- 1) ERA-II SOFTLOCK: every era-II building cost Brick (frame), the Brickworks
--    (refinery_e2) is the only Brick producer and cost 266 Brick itself, and no
--    node before boss 38 pays Brick. Nothing in era II was buildable.
--    The two pyramid starters now pay their era-II band in wood + stone only
--    (same total as before: k × 1.9 × 120 wood / 80 stone), matching the code
--    (_rosterCost bootstrap in building_definitions.dart).
begin;

update public.building_defs
set resource_cost = '{"wood":228,"stone":152}'::jsonb,
    metadata = jsonb_set(metadata, '{costPerEra,2}', '{"wood":228,"stone":152}'::jsonb)
where id = 'clay_camp_e2';

update public.building_defs
set resource_cost = '{"wood":319,"stone":213}'::jsonb,
    metadata = jsonb_set(metadata, '{costPerEra,2}', '{"wood":319,"stone":213}'::jsonb)
where id = 'refinery_e2';

-- 2) Dead / misleading path rewards (live only, the code path never had them):
--    node 18 hands out two buildings that no longer exist; node 1 lists the
--    era-II Workshop as a battle-1 reward (it cannot be built in era I, and it
--    made the Workshop free the moment era II starts instead of at node 30).
update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
  coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
            where b #>> '{}' not in ('special_materials_e1', 'special_treasury_e1')), '[]'::jsonb))
where id = 'node_18';

update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
  coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
            where b #>> '{}' <> 'workshop'), '[]'::jsonb))
where id = 'node_1';

-- 3) Boss node 20 lost its gold AGAIN: aufbau_pyramide_2026-12-24.sql upserts
--    node_20 with `rewards || excluded.rewards`, a SHALLOW merge — its "items"
--    object replaced the whole items map, so the pack_gold_50 that
--    balance_gold_2026-12-16.sql §3 had put back was wiped. Deep-merge it back
--    into items (idempotent, keeps the wood/stone packs). Code fallback: the
--    region boss pays 60 x 1.8^(region-1) gold (nodePackRewards).
update public.path_nodes
set rewards = jsonb_set(
  coalesce(rewards, '{}'::jsonb),
  '{items}',
  coalesce(rewards -> 'items', '{}'::jsonb) || '{"pack_gold_50": 1}'::jsonb,
  true
)
where id = 'node_20';

commit;

-- Check:
-- select id, is_boss, rewards->'items' from path_nodes where id = 'node_20';
-- select id, resource_cost, metadata->'costPerEra'->'2' from building_defs where id in ('clay_camp_e2','refinery_e2');
-- select id, rewards->'buildings' from path_nodes where id in ('node_1','node_18');
