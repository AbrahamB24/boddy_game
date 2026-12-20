-- The Builder Camp is now the Builders Hall (2026-12-16): new name, rebuilt as a hall with a
-- crane tower and a thatched plan shed. Same id (builder_camp) and the same 5 x 5 footprint.
update public.building_defs
   set name = 'Builders Hall'
 where id = 'builder_camp';
