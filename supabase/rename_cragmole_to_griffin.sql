-- The griffin (voxel art in assets/images/monsters/griffin_s0..2) is a STONE monster (user 2026-11-17): it takes over the
-- species id 'cragmole' (stone, uncommon, tank). The id stays, so owned monsters, abilities and image URLs keep working;
-- element, rarity, stats and abilities are untouched. The stage image URLs make the app pick the baked art
-- (MonsterSheets.forUrl); the file itself never has to exist.
-- Part 1 undoes the earlier voltglider rename (original names, no image URLs). Safe to run more than once.
update public.species_defs
set name = 'Voltglider',
    stages = '[{"name": "Voltglider", "image_url": null, "back_image_url": null}, {"name": "Stormglider", "image_url": null, "back_image_url": null}, {"name": "Thunderwing", "image_url": null, "back_image_url": null}]'::jsonb
where id = 'voltglider';

update public.species_defs
set name = 'Gryphlet',
    description = 'A stone griffin that grows from a scratching chick into a rearing guardian of the cliffs.',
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
