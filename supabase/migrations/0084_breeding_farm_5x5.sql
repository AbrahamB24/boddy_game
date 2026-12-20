-- The Breeding Hut rebuilt as the Breeding Farm (2026-12-16): a half-timbered farmhouse with an egg stall, a fountain and a fenced yard. 4 x 4 -> 5 x 5, new name.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set name = 'Breeding Farm', grid_w = 5, grid_h = 5
 where id = 'breeding_hut';
