-- The Storehouse rebuilt as a 5 x 5 warehouse compound (2026-12-17): 4 x 3 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'storehouse';
