-- The Large House rebuilt as a 3 x 3 townhouse with a stair tower and a fenced
-- garden (2026-12-20): 2 x 5 -> 3 x 3 (9 cells instead of 10). A placed one keeps
-- its top-left corner.
update public.building_defs
   set grid_w = 3, grid_h = 3
 where id = 'large_house';
