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
