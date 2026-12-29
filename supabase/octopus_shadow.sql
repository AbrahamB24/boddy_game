-- Der Schatten-Oktopus löst das Aussehen von Umbros ab (Art-ID 'umbros'). Die ID bleibt, Besitz,
-- Fähigkeiten, Werte, Pfad-Gegner und Bild-URLs laufen weiter; die Sprites liegen in
-- assets/images/monsters/octopus_s0..2.
update public.species_defs
set name = 'Inklet',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Inklet"'), '{1,name}', '"Umbrapus"'), '{2,name}', '"Noctkraken"')
where id = 'umbros';
