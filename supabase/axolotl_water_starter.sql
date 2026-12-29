-- Das Axolotl löst Tidelord als Wasser-Starter ab (Art-ID 'tidelord'). Die ID bleibt, Besitz,
-- Fähigkeiten, Werte und Bild-URLs laufen weiter; die Sprites liegen in assets/images/monsters/axolotl_s0..2.
update public.species_defs
set name = 'Bubbli',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Bubbli"'), '{1,name}', '"Ripplotl"'), '{2,name}', '"Abyssotl"')
where id = 'tidelord';

select id, name, description, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs
where id = 'tidelord';
