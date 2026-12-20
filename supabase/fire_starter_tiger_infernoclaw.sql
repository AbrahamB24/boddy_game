-- Der Feuer-Tiger ist der Feuer-Starter: er sitzt auf der Art-ID 'infernoclaw' (episch, Feuer = Starter-Regel).
-- Der Phoenix bekommt 'blazeling' zurück. IDs bleiben, Besitz/Fähigkeiten/Bild-URLs laufen weiter.
-- Ersetzt supabase/tiger_fire_starter.sql (die den Tiger fälschlich auf 'blazeling' gelegt hat).
update public.species_defs
set name = 'Emberkit',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Emberkit"'), '{1,name}', '"Flameprowl"'), '{2,name}', '"Infernotiger"')
where id = 'infernoclaw';

update public.species_defs
set name = 'Cinderchick',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Cinderchick"'), '{1,name}', '"Flamewing"'), '{2,name}', '"Solarphoenix"')
where id = 'blazeling';
