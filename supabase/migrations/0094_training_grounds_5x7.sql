-- The Training Grounds rebuilt 1:1 after the picture (2026-12-22): L-shaped half-timbered
-- hall with a round tower and a walled drill yard, 3 x 3 -> 5 x 7 (35 cells instead of 9).
-- A placed one keeps its top-left corner.
update public.building_defs
   set grid_w = 5, grid_h = 7
 where id = 'training_grounds';
