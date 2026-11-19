-- The ice penguin (voxel art in assets/images/monsters/penguin_s0..2) takes over the ice species id 'glacielle'
-- (ice, uncommon, guardian). The id stays, so owned monsters, abilities and image URLs keep working; element, rarity,
-- stats and abilities are untouched. The stage image URLs make the app pick the baked art (MonsterSheets.forUrl);
-- the file itself never has to exist. Safe to run more than once.
update public.species_defs
set name = 'Floeling',
    description = 'An ice penguin that grows from a round chick into a sovereign with a crown and wings of ice crystals.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Floeling',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_0_back.png'),
      jsonb_build_object('name', 'Crystalwaddle',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_1_back.png'),
      jsonb_build_object('name', 'Glacierlord',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/glacielle_2_back.png'))
where id = 'glacielle';
