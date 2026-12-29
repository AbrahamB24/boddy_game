-- Entwicklungs-Level nach Seltenheit, gespreizt auf Max-Level 80 (User 2026-12-28).
-- Common steigt zuerst auf, Legendary zuletzt; jede Art hat eigene Grenzen,
-- die Baender ueberschneiden sich nicht. Nur species_defs, idempotent.
-- Ersetzt die Entwicklungs-Level aus 2026-11-29 (Epic-Stufe 2 in Aera II).
begin;

update public.species_defs s
set evo_level_1 = v.l1, evo_level_2 = v.l2
from (values
  -- Common: Stufe 2 Lv 7-15, Stufe 3 Lv 22-32
  ('shadowmouse', 7, 22), ('droplet', 8, 23), ('emberkit', 9, 27),
  ('frostpup', 10, 24), ('pebblet', 10, 25), ('snowmote', 11, 26),
  ('sparkit', 11, 25), ('zappuppy', 12, 27), ('glimmergnaw', 13, 29),
  ('sprout', 15, 32),
  -- Uncommon: 18-24 / 36-44
  ('blazeling', 18, 36), ('cragmole', 19, 38), ('glacielle', 20, 39),
  ('mossgator', 21, 40), ('umbros', 22, 42), ('waveshark', 24, 44),
  -- Rare: 27-33 / 48-55
  ('cinderhawk', 27, 48), ('nightblade', 28, 49), ('tidewhisker', 29, 50),
  ('voltglider', 30, 51), ('prismalynx', 31, 53), ('thornwood', 33, 55),
  -- Epic: 36-42 / 58-65 (die drei Starter gleich)
  ('infernoclaw', 36, 58), ('vineguard', 36, 58), ('tidelord', 36, 58),
  ('monolith', 38, 61), ('permafrost', 40, 63), ('thunderwake', 42, 65),
  -- Legendary: 48-50 / 72-75
  ('solarion', 48, 72), ('terraking', 50, 75)
) as v(id, l1, l2)
where s.id = v.id;

-- Option, falls die Starter frueh aufsteigen sollen (Ausnahme von der Regel):
-- update public.species_defs set evo_level_1 = 16, evo_level_2 = 45
--   where id in ('infernoclaw', 'vineguard', 'tidelord');

commit;

-- Kontrolle:
-- select rarity, min(evo_level_1), max(evo_level_1), min(evo_level_2), max(evo_level_2)
--   from public.species_defs group by rarity order by 2;
