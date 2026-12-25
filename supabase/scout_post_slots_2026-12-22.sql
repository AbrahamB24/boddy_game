-- Scout Post: Slots über Stufe 1-80 verteilt (User 2026-12-22).
--   Expeditions-Slots je Post: 2 auf Stufe 1, +1 auf 4/20/40/60 -> max. 6
--   Monster-Plätze: 1 auf Stufe 1, +1 auf 19 Stufen -> max. 20
-- Code-Default steht in building_effects.dart, die DB-Zeile gewinnt aber.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case
                    when e->>'type' = 'expeditionSlots'
                      then jsonb_set(e, '{levelSteps}',
                        '{"4":1,"20":1,"40":1,"60":1}'::jsonb)
                    when e->>'type' = 'workshop'
                         and e->>'resource' = 'expedition'
                      then jsonb_set(e, '{slotSteps}',
                        '{"3":1,"6":1,"9":1,"12":1,"15":1,"18":1,"21":1,"24":1,"28":1,"32":1,"36":1,"40":1,"45":1,"50":1,"55":1,"60":1,"66":1,"72":1,"78":1}'::jsonb)
                    else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id = 'scout_post';
