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
