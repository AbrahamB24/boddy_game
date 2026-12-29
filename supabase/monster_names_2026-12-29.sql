-- Gesamt-Umbenennung aller 30 Monster nach der Monsterliste vom 2026-12-29.
-- Die Art-IDs bleiben; Besitz, Werte, Fähigkeiten, Pfad-Gegner und eigene Spitznamen ändern sich nicht.
-- Ersetzt für die Namen auch supabase/octopus_shadow.sql. Mehrfaches Ausführen schadet nicht.
update public.species_defs as s
set name = v.n1,
    stages = jsonb_set(jsonb_set(jsonb_set(s.stages::jsonb,
      '{0,name}', to_jsonb(v.n1)), '{1,name}', to_jsonb(v.n2)), '{2,name}', to_jsonb(v.n3))
from (values
  ('infernoclaw', 'Kindlet', 'Blazepaw', 'Pyrelord'),  -- 1 Roter Panda
  ('emberkit', 'Cindle', 'Ashscale', 'Lavazard'),  -- 2 Salamander
  ('blazeling', 'Emberchick', 'Pyrewing', 'Solphoenix'),  -- 3 Phönix
  ('cinderhawk', 'Embull', 'Forgehorn', 'Volcanox'),  -- 4 Stier
  ('tidelord', 'Bubbli', 'Ripplotl', 'Abyssotl'),  -- 5 Axolotl
  ('droplet', 'Puddlo', 'Wavebill', 'Maelmallard'),  -- 6 Ente
  ('waveshark', 'Finnip', 'Reefang', 'Tsunagor'),  -- 7 Hai
  ('tidewhisker', 'Shellip', 'Coralback', 'Atollon'),  -- 8 Schildkröte
  ('sprout', 'Sprigli', 'Blossar', 'Floraleon'),  -- 9 Katze
  ('vineguard', 'Burrlet', 'Bramblespike', 'Thicketor'),  -- 10 Igel
  ('mossgator', 'Padpip', 'Lilyhop', 'Bogbloom'),  -- 11 Frosch
  ('thornwood', 'Fawnleaf', 'Grovestag', 'Eldergrove'),  -- 12 Hirsch
  ('frostpup', 'Frosnip', 'Rimefang', 'Glaciwolf'),  -- 13 Wolf
  ('snowmote', 'Flurrix', 'Sleetwing', 'Blizzowl'),  -- 14 Eule
  ('glacielle', 'Waddlit', 'Crystwaddle', 'Icemperor'),  -- 15 Pinguin
  ('permafrost', 'Mammini', 'Frosttusk', 'Everfrost'),  -- 16 Mammut
  ('sparkit', 'Zipnut', 'Voltail', 'Stormsquirl'),  -- 17 Eichhörnchen
  ('zappuppy', 'Joltpup', 'Arcbark', 'Voltbark'),  -- 18 Corgi
  ('voltglider', 'Sparrik', 'Voltalon', 'Tempestor'),  -- 19 Falke
  ('thunderwake', 'Boltino', 'Amperhorn', 'Stormrhino'),  -- 20 Nashorn
  ('pebblet', 'Pebbdillo', 'Rollrock', 'Bastillo'),  -- 21 Gürteltier
  ('cragmole', 'Digrit', 'Oreclaw', 'Geodrill'),  -- 22 Maulwurf
  ('monolith', 'Cobblet', 'Boulderfist', 'Monolord'),  -- 23 Gorilla
  ('terraking', 'Gravelo', 'Terradrake', 'Worldwyrm'),  -- 24 Drache
  ('glimmergnaw', 'Glimhop', 'Lumihare', 'Solhare'),  -- 25 Hase
  ('prismalynx', 'Shimmerfoal', 'Aurasteed', 'Celestallion'),  -- 26 Pferd
  ('solarion', 'Sunling', 'Radiamane', 'Solarex'),  -- 27 Löwe
  ('shadowmouse', 'Gloomsqueak', 'Duskrat', 'Nightnibbler'),  -- 28 Maus
  ('umbros', 'Inklet', 'Umbrapus', 'Noctkraken'),  -- 29 Oktopus
  ('nightblade', 'Dusklet', 'Gloomraven', 'Nocturnox')  -- 30 Rabe
) as v(id, n1, n2, n3)
where s.id = v.id;

-- Kontrolle: 30 Zeilen mit den neuen Namen.
select id, element, rarity, name,
       stages::jsonb -> 1 ->> 'name' as stufe2,
       stages::jsonb -> 2 ->> 'name' as stufe3
from public.species_defs
order by element, rarity, id;
