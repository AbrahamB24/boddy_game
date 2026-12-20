-- 2026-12-20 (User): Butcher Shop + Combat School gehoeren in Aera II,
-- die Clay Refinery (refinery_e2) wird geloescht.
-- Danach keine Pfad-Knoten-Belohnung mehr fuer diese drei Gebaeude.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('butcher_shop', 'combat_school', 'refinery_e2')))
 where rewards->'buildings' ?| array['butcher_shop', 'combat_school', 'refinery_e2'];

update public.building_defs set era_ids = '["era_2"]'::jsonb
 where id in ('butcher_shop', 'combat_school');

delete from public.building_defs where id = 'refinery_e2';

-- Ära III und weiter sind geloescht; Ära II liegt in der Reserve (Code:
-- kReservedEras, Gebaeude bleiben definiert, sind aber nicht baubar).
delete from public.building_defs
 where era_ids ?| array['era_3','era_4','era_5','era_6','era_7','era_8'];
