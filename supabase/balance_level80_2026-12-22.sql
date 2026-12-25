-- ═══════════════════════════════════════════════════════════════════════════
-- Bøddy — 80 Gebäude-Level, max. 20 Monster pro Gebäude (docs/balancing.md §14)
-- ANZUWENDEN im Supabase SQL-Editor (vom User). Idempotent: setzt nur Werte,
-- mehrfaches Ausführen ändert nichts weiter.
-- Generiert von test/gen_level80_sql_test.dart aus kFallbackBuildingDefs —
-- nicht von Hand ändern, sondern Code ändern und neu generieren.
--
-- Was es tut, je Gebäude des Code-Rosters:
--   • metadata.maxLevelPerEra = Ära × 10 (Burg: Level = Ära); costPerEra nur,
--     wo die Zeile keine hat;
--   • Arbeitsplätze (slots + slotSteps) nach den drei Kurven früh/gleich/spät,
--     20 bei Level 80; Lehm-Camps: 1 Platz auf L1, mult ×6 bzw. ×10;
--   • Leiter-Effekte (Heil-/Bau-/Trainings-/Werkbank-/Zucht-/Brut-/Karawanen-
--     plätze, Warteschlangen, Jagdlängen, Handel, Wohnplätze) bis Level 80;
--   • max_count = 1 nur für Builders Hall und Workshop (war 0 = unbegrenzt).
-- Zeilen, die es im Code-Roster nicht mehr gibt (lux_*, *_e3+ …), bleiben
-- unberührt — die entfernt building_roster.sql.
-- ═══════════════════════════════════════════════════════════════════════════
begin;
-- castle
update public.building_defs b set
  metadata = '{}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"2":5.0,"3":5.0,"4":5.0,"5":5.0,"6":5.0,"7":5.0,"8":5.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'castle';
-- small_wood_camp
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'wood' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_wood_camp';
-- small_quarry
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'stone' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_quarry';
-- small_house
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"5":1.0,"10":1.0,"15":1.0,"20":1.0,"25":1.0,"30":1.0,"35":1.0,"40":1.0,"45":1.0,"50":1.0,"55":1.0,"60":1.0,"65":1.0,"70":1.0,"75":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_house';
-- large_house
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":132.0,"stone":88.0},"2":{"wood":125.0,"stone":84.0,"frame":209.0},"3":{"wood":238.0,"stone":159.0,"daub":397.0},"4":{"wood":453.0,"stone":302.0,"plaster":754.0},"5":{"wood":860.0,"stone":573.0,"truss":1434.0},"6":{"wood":1634.0,"stone":1089.0,"clinker":2724.0},"7":{"wood":3105.0,"stone":2070.0,"glasswork":5175.0},"8":{"wood":5900.0,"stone":3933.0,"vault":9833.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"4":7.0,"7":9.0,"10":11.0,"15":2.0,"20":2.0,"25":2.0,"30":2.0,"35":2.0,"40":2.0,"45":2.0,"50":2.0,"55":2.0,"60":2.0,"65":2.0,"70":2.0,"75":2.0,"80":2.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'large_house';
-- fish_shop
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'fish' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'fish_shop';
-- builder_camp
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":144.0,"stone":96.0},"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  max_count = 1,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'construction' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'queueSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"8":1.0,"18":1.0,"40":1.0,"70":1.0}}'::jsonb
    when t.e->>'type' = 'buildSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"10":1.0,"30":1.0,"55":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'builder_camp';
-- healing_hut
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":72.0,"stone":48.0},"2":{"wood":68.0,"stone":46.0,"frame":114.0},"3":{"wood":130.0,"stone":87.0,"daub":217.0},"4":{"wood":247.0,"stone":165.0,"plaster":412.0},"5":{"wood":469.0,"stone":313.0,"truss":782.0},"6":{"wood":891.0,"stone":594.0,"clinker":1486.0},"7":{"wood":1694.0,"stone":1129.0,"glasswork":2823.0},"8":{"wood":3218.0,"stone":2145.0,"vault":5363.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'heal_speed' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'healSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"3":1.0,"6":1.0,"9":1.0,"15":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}}'::jsonb
    when t.e->>'type' = 'healQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"2":1.0,"5":1.0,"8":1.0,"12":1.0,"20":1.0,"30":1.0,"45":1.0,"60":1.0,"75":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'healing_hut';
-- breeding_hut
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'breeding' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'breeding' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"4":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'breeding_hut';
-- hatchery
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'hatching' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'breeding' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"11":1.0,"21":1.0,"36":1.0,"51":1.0,"66":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'hatchery';
-- scout_post
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'expedition' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'huntOptions' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"3":1.0,"7":1.0,"11":1.0}}'::jsonb
    when t.e->>'type' = 'expeditionSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"4":1.0,"20":1.0,"40":1.0,"60":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'scout_post';
-- storehouse
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'storage_room' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'storehouse';
-- gold_vault
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'storage_room' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'gold_vault';
-- clay_camp_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'clay' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1},"mult":4.8,"levelFactor":1.05}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'clay_camp_e2';
-- clay_works_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":182.0,"stone":122.0,"frame":304.0},"3":{"wood":347.0,"stone":231.0,"daub":578.0},"4":{"wood":658.0,"stone":439.0,"plaster":1097.0},"5":{"wood":1251.0,"stone":834.0,"truss":2085.0},"6":{"wood":2377.0,"stone":1585.0,"clinker":3962.0},"7":{"wood":4516.0,"stone":3011.0,"glasswork":7527.0},"8":{"wood":8581.0,"stone":5721.0,"vault":14302.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'clay' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1},"mult":13.0,"levelFactor":1.05}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'clay_works_e2';
-- refinery_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":160.0,"stone":106.0,"frame":266.0},"3":{"wood":303.0,"stone":202.0,"daub":505.0},"4":{"wood":576.0,"stone":384.0,"plaster":960.0},"5":{"wood":1095.0,"stone":730.0,"truss":1824.0},"6":{"wood":2080.0,"stone":1387.0,"clinker":3467.0},"7":{"wood":3952.0,"stone":2635.0,"glasswork":6586.0},"8":{"wood":7509.0,"stone":5006.0,"vault":12514.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'frame' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'refinery_e2';
-- pen_a_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":25.0,"levelSteps":{"4":3.0,"8":3.0,"12":3.0,"16":3.0,"20":3.0,"24":3.0,"28":3.0,"32":3.0,"36":3.0,"40":3.0,"44":3.0,"48":3.0,"52":3.0,"56":3.0,"60":3.0,"64":3.0,"68":3.0,"72":3.0,"76":3.0,"80":3.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'pen_a_e2';
-- pen_b_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":148.0,"stone":99.0,"frame":247.0},"3":{"wood":282.0,"stone":188.0,"daub":469.0},"4":{"wood":535.0,"stone":357.0,"plaster":892.0},"5":{"wood":1017.0,"stone":678.0,"truss":1694.0},"6":{"wood":1931.0,"stone":1288.0,"clinker":3219.0},"7":{"wood":3670.0,"stone":2446.0,"glasswork":6116.0},"8":{"wood":6972.0,"stone":4648.0,"vault":11620.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":35.0,"levelSteps":{"4":4.0,"8":4.0,"12":4.0,"16":4.0,"20":4.0,"24":4.0,"28":4.0,"32":4.0,"36":4.0,"40":4.0,"44":4.0,"48":4.0,"52":4.0,"56":4.0,"60":4.0,"64":4.0,"68":4.0,"72":4.0,"76":4.0,"80":4.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'pen_b_e2';
-- trading_post
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'trade_rate' then t.e || '{"slots":1,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1}}'::jsonb
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'caravan' then t.e || '{"slots":1,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1}}'::jsonb
    when t.e->>'type' = 'trade' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"2":0.25,"3":0.25,"4":0.25,"5":0.25,"6":0.25,"7":0.25,"8":0.25,"9":0.25,"10":0.25,"11":0.25,"12":0.25,"13":0.25,"14":0.25,"15":0.25,"16":0.25,"17":0.25,"18":0.25,"19":0.25,"20":0.25,"21":0.25,"22":0.25,"23":0.25,"24":0.25,"25":0.25,"26":0.25,"27":0.25,"28":0.25,"29":0.25,"30":0.25,"31":0.25,"32":0.25,"33":0.25,"34":0.25,"35":0.25,"36":0.25,"37":0.25,"38":0.25,"39":0.25,"40":0.25,"41":0.25,"42":0.25,"43":0.25,"44":0.25,"45":0.25,"46":0.25,"47":0.25,"48":0.25,"49":0.25,"50":0.25,"51":0.25,"52":0.25,"53":0.25,"54":0.25,"55":0.25,"56":0.25,"57":0.25,"58":0.25,"59":0.25,"60":0.25,"61":0.25,"62":0.25,"63":0.25,"64":0.25,"65":0.25,"66":0.25,"67":0.25,"68":0.25,"69":0.25,"70":0.25,"71":0.25,"72":0.25,"73":0.25,"74":0.25,"75":0.25,"76":0.25,"77":0.25,"78":0.25,"79":0.25,"80":0.25}}'::jsonb
    when t.e->>'type' = 'caravanSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"15":1.0,"30":1.0,"50":1.0,"70":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'trading_post';
-- workshop
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  max_count = 1,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'research' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'craftSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"12":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    when t.e->>'type' = 'craftQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"4":1.0,"10":1.0,"16":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'workshop';
-- training_grounds
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'training' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    when t.e->>'type' = 'trainSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    when t.e->>'type' = 'trainQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"2":1.0,"6":1.0,"12":1.0,"25":1.0,"40":1.0,"60":1.0,"75":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'training_grounds';
commit;
