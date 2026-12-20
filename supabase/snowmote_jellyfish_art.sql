-- The ice jellyfish (voxel art in assets/images/monsters/jelly_s0..2, tool/blender/jellyfish.py + jelly_anim.py):
-- Stufe 1 pearl jelly, Stufe 2 crowned jelly with two curled arms, Stufe 3 frost sovereign with a double crystal crown.
-- It takes over the ice species 'snowmote' (ice, common, sprinter - a drifting speck of snow that floats fast).
-- The id stays, so owned monsters, abilities and image URLs keep working; element, rarity, stats and abilities are
-- untouched. Names and description are my proposal. The stage image URLs make the app pick the baked art
-- (MonsterSheets.forUrl); the files themselves never have to exist. WITHOUT image_url the collection shows the
-- paw placeholder. Safe to run more than once. NOT applied.
update public.species_defs
set name = 'Snowmote',
    description = 'An ice jellyfish that drifts on cold currents and grows from a pearl-bright bell into a crowned frost sovereign.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Snowmote',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_0_back.png'),
      jsonb_build_object('name', 'Icebell',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_1_back.png'),
      jsonb_build_object('name', 'Frostmonarch',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/snowmote_2_back.png'))
where id = 'snowmote';

select id, name, element, rarity, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs
where id = 'snowmote';
