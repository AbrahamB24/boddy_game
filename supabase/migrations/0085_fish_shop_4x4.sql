-- The Fisher's Hut (fish_shop) rebuilt as a 4 x 4 dock house (2026-12-17): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'fish_shop';
