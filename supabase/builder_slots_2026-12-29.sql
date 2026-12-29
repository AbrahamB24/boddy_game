-- Start with ONE build site and NO queue; the Builders Hall gives more (user 2026-12-29).
-- NOT applied automatically: run it in the Supabase SQL editor.

update public.game_config
   set value = value || '{"baseBuildSlots": 1, "baseQueueSlots": 0}'::jsonb
 where key = 'tuning_settlement';

-- Hall: +1 site and +1 queue place at once; sites again at L4/L10/L30/L55,
-- queue places at L8/L18/L40/L70.
update public.building_defs
   set effects = (
     select jsonb_agg(
       case e->>'type'
         when 'queueSlots' then '{"type":"queueSlots","value":1.0,"levelSteps":{"8":1.0,"18":1.0,"40":1.0,"70":1.0}}'::jsonb
         when 'buildSlots' then '{"type":"buildSlots","value":1.0,"levelSteps":{"4":1.0,"10":1.0,"30":1.0,"55":1.0}}'::jsonb
         else e
       end)
     from jsonb_array_elements(effects) e)
 where id = 'builder_camp';
