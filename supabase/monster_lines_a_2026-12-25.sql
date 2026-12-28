-- Monster standard, part A (2026-12-25): the dragon, owl, griffin and gorilla lines are re-baked on the monster standard
-- (docs/monster_standard.md: calm loop + one special idle per stage, attack, hurt, walk, live element drawn in Flutter,
-- tool/blender/std_anim.py) and wired in lib/features/creatures/widgets/monster_sheet.dart.
-- The species ids stay, so owned monsters, abilities, path enemies and balance rows keep working; element, rarity, stats
-- and abilities are untouched. The stage image URLs make the app pick the baked art (MonsterSheets.forUrl matches
-- 'creature-images/<id>_<stage>.png'); the files themselves never have to exist. WITHOUT image_url the collection shows
-- the paw placeholder. Names are my proposal where the user gave none. Safe to run more than once. NOT applied.
--
-- Replaces (and is a superset of) rename_cinderhawk_to_dragon.sql, rename_solarion_to_owl.sql and part 2 of
-- rename_cragmole_to_griffin.sql. NEW: the gorilla takes over the legendary stone species 'terraking'.

-- Dragon (fire, 'cinderhawk'): live smoke + embers from the snout, glowing throat, a breath of fire in the attack.
update public.species_defs
set name = 'Emberwhelp',
    description = 'A red dragon that grows from a cuddly hatchling into a winged giant. Smoke curls from its snout, and when it fights, fire leaves its jaws.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Emberwhelp',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_0_back.png'),
      jsonb_build_object('name', 'Cinderdrake',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_1_back.png'),
      jsonb_build_object('name', 'Infernodragon',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cinderhawk_2_back.png'))
where id = 'cinderhawk';

-- Owl (light, legendary 'solarion'): starlight - a breathing halo behind the head, the star on its back glows, star dust from the wings.
update public.species_defs
set name = 'Dawnpip',
    description = 'An owl of the last night hour. Starlight shines behind its head, the star on its back glows, and star dust drifts off its wings wherever it flies.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Dawnpip',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_0_back.png'),
      jsonb_build_object('name', 'Glimmowl',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_1_back.png'),
      jsonb_build_object('name', 'Aurowl',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/solarion_2_back.png'))
where id = 'solarion';

-- Griffin (stone, 'cragmole'): glittering stone dust trickles from its wings, its paws raise dust when it strikes.
update public.species_defs
set name = 'Gryphlet',
    description = 'A stone griffin that grows from a scratching chick into a rearing guardian of the cliffs. Stone dust glitters on its wings.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Gryphlet',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_0_back.png'),
      jsonb_build_object('name', 'Gryphwing',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_1_back.png'),
      jsonb_build_object('name', 'Stormgryph',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/cragmole_2_back.png'))
where id = 'cragmole';

-- Gorilla (stone, legendary 'terraking'): silver stones, gold armour on Stufe 2, a crystal crown on Stufe 3; the stones and
-- crystals glow and pulse live. The last stage keeps the species' old name.
update public.species_defs
set name = 'Cragling',
    description = 'A stone gorilla. The young one plays on its fists, the grown one drums its golden armour, and the crowned king shakes the ground; its stones and crystals glow from inside.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Cragling',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_0_back.png'),
      jsonb_build_object('name', 'Boulderback',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_1_back.png'),
      jsonb_build_object('name', 'Terraking',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/terraking_2_back.png'))
where id = 'terraking';

-- Check:
select id, name, element, rarity, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1,
       stages::jsonb -> 2 ->> 'name' as s2, stages::jsonb -> 0 ->> 'image_url' as img0
from public.species_defs
where id in ('cinderhawk', 'solarion', 'cragmole', 'terraking');
