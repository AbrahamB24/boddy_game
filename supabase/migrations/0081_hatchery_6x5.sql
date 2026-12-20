-- The Hatchery rebuilt as two half-timbered houses with a gallery, a glasshouse and a big yard (2026-12-15): 4 x 3 -> 6 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 6, grid_h = 5
 where id = 'hatchery';
