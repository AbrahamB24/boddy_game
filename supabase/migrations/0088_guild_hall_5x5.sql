-- The Guild Hall rebuilt as a 5 x 5 half-timbered L-hall round a court (2026-12-20): 4 x 4 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'guild_hall';
