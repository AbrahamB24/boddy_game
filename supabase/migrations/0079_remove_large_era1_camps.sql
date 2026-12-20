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
