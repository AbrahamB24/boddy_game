-- The fire bird (voxel art in assets/images/monsters/phoenix_s0..2) takes over the species id 'blazeling'.
-- The id stays, so every owned monster, ability and image URL keeps working; only the names change.
update public.species_defs
set name = 'Cinderchick',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Cinderchick"'), '{1,name}', '"Flamewing"'), '{2,name}', '"Solarphoenix"')
where id = 'blazeling';

-- Uncommon: Stufe 2 ab Lv 18, Stufe 3 ab Lv 36 (wie balance_seltenheit_2026-12-28.sql).
update public.species_defs
set evo_level_1 = 18, evo_level_2 = 36
where id = 'blazeling';

-- Kontrolle
select id, name, rarity, element, evo_level_1, evo_level_2,
       stages::jsonb->0->>'name' as s1, stages::jsonb->1->>'name' as s2, stages::jsonb->2->>'name' as s3
from public.species_defs where id = 'blazeling';
