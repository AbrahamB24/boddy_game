-- Trade Center rebuilt as a walled market compound (2026-12-13): 4 x 3 -> 6 x 6.
-- Entrance: the arched passage in the west; the courtyard is walkable for monsters.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 6, grid_h = 6
 where id = 'trading_post';
