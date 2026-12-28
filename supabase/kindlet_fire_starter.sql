-- Kindlet löst den Feuer-Tiger als Feuer-Starter ab (Art-ID 'infernoclaw'). Die ID bleibt, Besitz,
-- Fähigkeiten, Werte und Bild-URLs laufen weiter; die Sprites liegen in assets/images/monsters/kindlet_s0..2.
update public.species_defs
set name = 'Kindlet',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Kindlet"'), '{1,name}', '"Blazepaw"'), '{2,name}', '"Pyrelord"')
where id = 'infernoclaw';
