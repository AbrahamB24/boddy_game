-- The Builders Hall rebuilt 1:1 after the picture (2026-12-16/20): hall with crane
-- tower, plan shed and barn yard, 5 x 5 -> 5 x 7 (35 cells instead of 25). A placed
-- one keeps its top-left corner.
update public.building_defs
   set grid_w = 5, grid_h = 7
 where id = 'builder_camp';
