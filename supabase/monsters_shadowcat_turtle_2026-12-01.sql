-- Nightblade line = the shadow cat (voxel art in assets/images/monsters/shadowcat_s0..2, tool/blender/shadowcat.py +
-- shadowcat_anim.py): Stufe 1 kitten, Stufe 2 lynx with violet flames, Stufe 3 lion with violet mane and tail flame.
-- The species id 'nightblade' stays (element, rarity, stats, abilities untouched). The stage image URLs make the app pick
-- the baked art (MonsterSheets.forUrl); the files themselves never have to exist. WITHOUT image_url the collection shows
-- the paw placeholder. Safe to run more than once.
update public.species_defs
set name = 'Nightblade',
    description = 'A shadow cat that grows from a violet-eyed kitten into a flame-tailed lion of the night.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Nightkit',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_0_back.png'),
      jsonb_build_object('name', 'Shadelynx',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_1_back.png'),
      jsonb_build_object('name', 'Nightblade',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/nightblade_2_back.png'))
where id = 'nightblade';
-- Turtle line = the shell turtle (voxel art in assets/images/monsters/turtle_s0..2, tool/blender/turtle.py +
-- turtle_anim.py): Stufe 1 green sea turtle hatchling, Stufe 2 mossy sea turtle, Stufe 3 olive tortoise with ferns and bark on its back.
-- It takes over the water species 'tidewhisker' (id, element, rarity, stats and abilities untouched; my proposal -
-- change the id here AND in lib/features/creatures/widgets/monster_sheet.dart (_turtleId) if you want another species).
-- Names are my proposal too. The stage image URLs make the app pick the baked art (MonsterSheets.forUrl); the files themselves
-- never have to exist. WITHOUT image_url the collection shows the paw placeholder. Safe to run more than once. NOT applied.
update public.species_defs
set name = 'Tidewhisker',
    description = 'A turtle that grows from a bright hatchling into a mossy, fern-crowned tortoise.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Shellpip',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_0_back.png'),
      jsonb_build_object('name', 'Mossback',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_1_back.png'),
      jsonb_build_object('name', 'Elderfern',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/tidewhisker_2_back.png'))
where id = 'tidewhisker';

select id, name, element, rarity, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs
where id = 'tidewhisker';
