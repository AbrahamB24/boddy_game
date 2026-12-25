-- Map restart for the 6x6 plot map (user 2026-12-21: "Spielstände neu starten").
-- The map is now 360x216 cells of whole 6x6 plots; the start plot is (18,12,24).
-- Buildings of every existing settlement stand on the OLD 200x120 lattice and
-- coast, so they are removed and each settlement gets a fresh Castle in the
-- centre of the new start plot: x = 18 + (24-10)/2 = 25, y = 12 + 7 = 19.
--
-- NOT applied. Run 0092_building_plot_6x6.sql first. It deletes every placed
-- building of every player (also the Castle, which is re-inserted below).
-- Resources, monsters, items and profile progress are kept; a FULL restart of
-- one account is the in-app "Reset progress".
begin;

delete from public.placed_buildings;

insert into public.placed_buildings
  (settlement_id, building_type_id, grid_x, grid_y,
   construction_seconds_required, construction_seconds_built, is_complete)
select id, 'castle', 25, 19, 0, 0, true
  from public.settlements;

-- Plots earned by expansion are gone with their buildings.
update public.profiles set expansions_unlocked = 0;

commit;
