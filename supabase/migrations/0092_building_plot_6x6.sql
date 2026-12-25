-- Building Plot becomes 6x6 (user 2026-12-21: most buildings are 5-7 cells a
-- side). The map is now 360x216 cells = 60x36 whole plots (tool/map_shape.py),
-- the start plot sits at (18,12). Existing settlements are NOT moved by this:
-- their buildings stand on the old 200x120 lattice, see the map migration note.
update public.building_defs
   set grid_w = 6, grid_h = 6
 where id = 'building_plot';
