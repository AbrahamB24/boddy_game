-- The frost otter (voxel art in assets/images/monsters/otter_s0..2, tool/blender/otter.py + otter_anim.py,
-- live crystals + whiskers in lib/features/creatures/widgets/ice_overlay.dart):
-- Stufe 1 blue pup with one tiny crystal on the tail tip, Stufe 2 with a hinted crystal comb on the back,
-- Stufe 3 guardian with a full comb along the back and a big crystal tail fan.
-- It takes over the ice species 'frostpup' (ice, common, sprinter - a playful pup that leaves frost wherever
-- it romps). The id stays, so owned monsters, abilities and image URLs keep working; element, rarity, stats and
-- abilities are untouched. Names and description are my proposal. The stage image URLs make the app pick the
-- baked art (MonsterSheets.forUrl); the files themselves never have to exist. WITHOUT image_url the collection
-- shows the paw placeholder. Safe to run more than once. NOT applied.
update public.species_defs
set name = 'Frostpup',
    description = 'A playful ice otter. It rolls and slides through the snow, and the frost crystals on its back and tail glow brighter the bolder it gets.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Frostpup',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_0_back.png'),
      jsonb_build_object('name', 'Rimeotter',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_1_back.png'),
      jsonb_build_object('name', 'Glacierwarden',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/frostpup_2_back.png'))
where id = 'frostpup';

select id, name, element, rarity, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs
where id = 'frostpup';
