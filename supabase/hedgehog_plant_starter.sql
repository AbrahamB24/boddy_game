-- Der Blätter-Igel ist der Pflanzen-Starter (Art-ID 'vineguard'). Die ID bleibt, Besitz,
-- Fähigkeiten, Werte und Bild-URLs laufen weiter; die Sprites liegen in assets/images/monsters/hedgehog_s0..2.
update public.species_defs
set name = 'Thornling',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Thornling"'), '{1,name}', '"Bramblepaw"'), '{2,name}', '"Grovelord"')
where id = 'vineguard';
