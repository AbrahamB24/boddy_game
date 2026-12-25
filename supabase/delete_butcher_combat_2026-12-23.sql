-- 2026-12-23 (User, Gebaeude-Review): Butcher Shop und Combat School sind geloescht.
-- Das Faehigkeiten-Lernen laeuft jetzt ueber die Training Grounds (trainSlots/trainQueue).
-- Platzierte Exemplare werden entfernt, der Grundpreis (Aera II) wird erstattet:
--   butcher_shop : wood 151, stone 101, frame 18, clay 9
--   combat_school: wood 101, stone  67, frame 12, clay 6
-- (Stufen-Upgrades werden nicht erstattet.)
with gone as (
  select settlement_id,
         sum(case building_type_id when 'butcher_shop' then 151 else 101 end) as wood,
         sum(case building_type_id when 'butcher_shop' then 101 else 67  end) as stone,
         sum(case building_type_id when 'butcher_shop' then 18  else 12  end) as frame,
         sum(case building_type_id when 'butcher_shop' then 9   else 6   end) as clay
    from public.placed_buildings
   where building_type_id in ('butcher_shop', 'combat_school')
   group by settlement_id
)
update public.resources r
   set wood  = r.wood  + g.wood,
       stone = r.stone + g.stone,
       goods = jsonb_set(jsonb_set(coalesce(r.goods, '{}'::jsonb),
                 '{frame}', to_jsonb(coalesce((r.goods->>'frame')::numeric, 0) + g.frame)),
                 '{clay}',  to_jsonb(coalesce((r.goods->>'clay')::numeric, 0) + g.clay))
  from gone g
 where r.settlement_id = g.settlement_id;

delete from public.placed_buildings
 where building_type_id in ('butcher_shop', 'combat_school');

update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('butcher_shop', 'combat_school')))
 where rewards->'buildings' ?| array['butcher_shop', 'combat_school'];

delete from public.building_defs where id in ('butcher_shop', 'combat_school');

-- Training Grounds uebernehmen die Lektionen-Plaetze.
update public.building_defs
   set effects = coalesce(effects, '[]'::jsonb) ||
     '[{"type":"trainSlots","value":1.0,"levelSteps":{"5":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}},
       {"type":"trainQueue","value":0.0,"levelSteps":{"2":1.0,"6":1.0,"12":1.0,"25":1.0,"40":1.0,"60":1.0,"75":1.0}}]'::jsonb
 where id = 'training_grounds';
