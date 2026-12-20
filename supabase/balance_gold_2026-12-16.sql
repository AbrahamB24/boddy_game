-- Gold balance 2026-12-16 (balance-tester). NOT APPLIED — run it by hand.
-- Why and the measurements: docs/balancing.md §9b,
-- raw data docs/qa/balance/2026-12-16-gold/.
--
-- Three independent parts; each can be run on its own.

-- ── 1. Survival record gold 15 → 3 per floor ─────────────────────────────
-- The gold cap is the Castle's 2 000 (not 100), so nothing trims record gold,
-- and Survival takes 6 monsters whatever the campaign party is: an Era-I
-- 6 x Lv 10 team's first run paid 3 150 gold (engine probe), more than every
-- other Era-I source together. 3 → 630 for that run.
-- The code default is 3 as well; this row only makes it live without a deploy.
-- Undo: the same statement with 15.
update public.game_config
set value = jsonb_set(value, '{survivalGoldPerFloor}', '3'::jsonb, true)
where key = 'tuning_campaign';

-- ── 2. Guild boss payout: at most 300 counted points per member and week ──
-- Bug: 3 attempts PER DAY at up to 100 points each, 2 gold per point, but the
-- bar is only 300 points per member (at least 3 000). In a full guild the boss
-- falls after ~300 points a member (≈ 900 gold a week); in a guild of one it
-- never falls and every attempt keeps paying — measured ~3 300 gold a week
-- with an Era-I team of 6, four times a full guild and ~15 x the daily target.
-- Now: the first 300 points of a member's week count, 1 gold each, +150 when
-- the boss fell (≤ 450 gold a week, whatever the guild's size). The damage on
-- the shared bar itself is unchanged. Undo: the function from
-- migrations/0074_guild_boss_ranking.sql.
create or replace function public.guild_boss_claim()
returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  with t as (
    update public.guild_boss_members m set claimed = true
      from public.guild_bosses b
     where m.guild_id = b.guild_id and m.week = b.week and m.user_id = auth.uid()
       and m.claimed = false and m.damage > 0
       and (b.defeated_at is not null or m.week < date_trunc('week', now())::date)
     returning least(m.damage, 300) * 1
               + case when b.defeated_at is not null then 150 else 0 end as gold)
  select coalesce(sum(gold), 0)::integer into total from t;
  return total;
end $$;

grant execute on function public.guild_boss_claim() to authenticated;

-- ── 3. Boss node 20 pays its gold again ──────────────────────────────────
-- The code's reward curve (nodePackRewards) gives the region boss
-- 60 x 1.8^(region-1) gold, packed as one pack_gold_50; the live node lost it
-- when its rewards were rewritten. Adds the pack, leaves every other reward.
update public.path_nodes
set rewards = jsonb_set(
  coalesce(rewards, '{}'::jsonb),
  '{items}',
  coalesce(rewards -> 'items', '{}'::jsonb) || '{"pack_gold_50": 1}'::jsonb,
  true
)
where id = 'node_20';

-- ── 4. Gold Vault matters, Trade Center to era II (user 2026-12-16) ───────
-- Castle gold room 2 000 -> 400 (still x1.25/level); Gold Vault 100 -> 2 000
-- per vault (x1.25/level, was x1.15) and up to 2 vaults. Saving is now what the
-- Vault is for: the Castle alone fills in ~2 days of income.
-- Undo: castle 2000 / vault 100 and levelFactor 1.15 / max_count 1.
update public.building_defs
set effects = (
  select jsonb_agg(
    case when e->>'type' = 'storage' and e->>'key' = 'gold'
         then jsonb_set(e, '{value}', '400'::jsonb) else e end)
  from jsonb_array_elements(effects) e)
where id = 'castle';

update public.building_defs
set max_count = 2,
    effects = (
  select jsonb_agg(
    case when e->>'type' = 'storage' and e->>'key' = 'gold'
         then jsonb_set(jsonb_set(e, '{value}', '2000'::jsonb), '{levelFactor}', '1.25'::jsonb)
         else e end)
  from jsonb_array_elements(effects) e)
where id = 'gold_vault';

-- Trade Center: era II onward only (era I has no market). Also drop it from
-- any era-I path node so it cannot unlock early.
update public.building_defs
set era_ids = '["era_2","era_3","era_4","era_5","era_6","era_7","era_8"]'::jsonb
where id = 'trading_post';

update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
      coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                where b <> '"trading_post"'::jsonb), '[]'::jsonb))
where rewards ? 'buildings' and rewards->'buildings' @> '"trading_post"'::jsonb;
