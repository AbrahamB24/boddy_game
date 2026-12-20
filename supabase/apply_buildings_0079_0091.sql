-- ===== migrations/0079_remove_large_era1_camps.sql =====
-- Era I has ONE camp per raw (user 2026-12-14): the Large Wood Camp and the
-- Large Stone Camp are deleted. A placed one becomes the small camp (it keeps
-- its top-left corner; the small footprint 3 x 3 fits inside the old one).
-- Idempotent: a second run touches nothing.
begin;

do $$
declare
  col record;
  m   record;
begin
  for m in
    select * from (values
      ('large_wood_camp',  'small_wood_camp'),
      ('large_stone_camp', 'small_quarry'),
      ('large_quarry',     'small_quarry')
    ) as t(old_id, new_id)
  loop
    for col in
      select c.table_name, c.column_name
        from information_schema.columns c
        join information_schema.tables tb
          on tb.table_schema = c.table_schema
         and tb.table_name   = c.table_name
       where c.table_schema = 'public'
         and tb.table_type  = 'BASE TABLE'
         and c.data_type in ('text', 'character varying')
         and c.column_name in ('building_type_id', 'building_id', 'target_id')
         and c.table_name <> 'building_defs'
    loop
      execute format(
        'update public.%I set %I = %L where %I = %L',
        col.table_name, col.column_name, m.new_id, col.column_name, m.old_id);
    end loop;

    delete from public.building_defs where id = m.old_id;
  end loop;
end $$;

commit;

-- ===== migrations/0080_wood_camp_4x4.sql =====
-- The Wood Camp (Holzfäller) rebuilt as a walled sawmill yard (2026-12-14): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'small_wood_camp';

-- ===== migrations/0081_hatchery_6x5.sql =====
-- The Hatchery rebuilt as two half-timbered houses with a gallery, a glasshouse and a big yard (2026-12-15): 4 x 3 -> 6 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 6, grid_h = 5
 where id = 'hatchery';

-- ===== migrations/0082_stone_camp_4x4.sql =====
-- The Stone Camp (Steinmetz) rebuilt as a stonemason yard (2026-12-14): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'small_quarry';

-- ===== migrations/0083_builders_hall_name.sql =====
-- The Builder Camp is now the Builders Hall (2026-12-16): new name, rebuilt as a hall with a
-- crane tower and a thatched plan shed. Same id (builder_camp) and the same 5 x 5 footprint.
update public.building_defs
   set name = 'Builders Hall'
 where id = 'builder_camp';

-- ===== migrations/0084_breeding_farm_5x5.sql =====
-- The Breeding Hut rebuilt as the Breeding Farm (2026-12-16): a half-timbered farmhouse with an egg stall, a fountain and a fenced yard. 4 x 4 -> 5 x 5, new name.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set name = 'Breeding Farm', grid_w = 5, grid_h = 5
 where id = 'breeding_hut';

-- ===== migrations/0085_fish_shop_4x4.sql =====
-- The Fisher's Hut (fish_shop) rebuilt as a 4 x 4 dock house (2026-12-17): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'fish_shop';

-- ===== migrations/0086_storehouse_5x5.sql =====
-- The Storehouse rebuilt as a 5 x 5 warehouse compound (2026-12-17): 4 x 3 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'storehouse';

-- ===== migrations/0087_gold_vault_4x5.sql =====
-- The Gold Vault rebuilt as a 4 x 5 walled treasury (2026-12-17): 4 x 4 -> 4 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 5
 where id = 'gold_vault';

-- ===== migrations/0088_guild_hall_5x5.sql =====
-- The Guild Hall rebuilt as a 5 x 5 half-timbered L-hall round a court (2026-12-20): 4 x 4 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'guild_hall';

-- ===== migrations/0089_large_house_3x3.sql =====
-- The Large House rebuilt as a 3 x 3 townhouse with a stair tower and a fenced
-- garden (2026-12-20): 2 x 5 -> 3 x 3 (9 cells instead of 10). A placed one keeps
-- its top-left corner.
update public.building_defs
   set grid_w = 3, grid_h = 3
 where id = 'large_house';

-- ===== migrations/0090_builders_hall_5x7.sql =====
-- The Builders Hall rebuilt 1:1 after the picture (2026-12-16/20): hall with crane
-- tower, plan shed and barn yard, 5 x 5 -> 5 x 7 (35 cells instead of 25). A placed
-- one keeps its top-left corner.
update public.building_defs
   set grid_w = 5, grid_h = 7
 where id = 'builder_camp';

-- ===== migrations/0091_remove_thinker_circle.sql =====
-- The Thinker Circle is gone (user 2026-12-20). Its job - the Workshop, the
-- only door to Crafting - stays, under the new id `workshop`: same numbers,
-- no picture (the Thinker Circle's model is deleted; a new Workshop model is
-- still to be made). A placed one keeps its place, level and workers.
-- Idempotent: a second run touches nothing.
begin;

do $$
declare
  col record;
begin
  if exists (select 1 from public.building_defs where id = 'thinker_circle') then
    -- 1. the definition row, copied under the new id
    create temp table _ws on commit drop as
      select * from public.building_defs where id = 'thinker_circle';
    update _ws set id = 'workshop';
    delete from public.building_defs where id = 'workshop';
    insert into public.building_defs select * from _ws;

    -- 2. every table that names a building
    for col in
      select c.table_name, c.column_name
        from information_schema.columns c
        join information_schema.tables tb
          on tb.table_schema = c.table_schema
         and tb.table_name   = c.table_name
       where c.table_schema = 'public'
         and tb.table_type  = 'BASE TABLE'
         and c.data_type in ('text', 'character varying')
         and c.column_name in ('building_type_id', 'building_id', 'target_id')
         and c.table_name <> 'building_defs'
    loop
      execute format(
        'update public.%I set %I = %L where %I = %L',
        col.table_name, col.column_name, 'workshop', col.column_name,
        'thinker_circle');
    end loop;

    -- 3. the path nodes that unlock it
    update public.path_nodes
       set rewards = replace(rewards::text, '"thinker_circle"', '"workshop"')::jsonb
     where rewards::text like '%"thinker_circle"%';

    delete from public.building_defs where id = 'thinker_circle';
  end if;
end $$;

commit;

