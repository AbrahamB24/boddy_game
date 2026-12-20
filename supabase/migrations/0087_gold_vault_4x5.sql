-- The Gold Vault rebuilt as a 4 x 5 walled treasury (2026-12-17): 4 x 4 -> 4 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 5
 where id = 'gold_vault';
