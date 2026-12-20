-- The lantern golem (voxel art in assets/images/monsters/lantern_s0..2, tool/blender/lantern.py + lantern_anim.py,
-- live lamp light in lib/features/creatures/widgets/lamp_overlay.dart):
-- Stufe 1 small bronze lantern with a stone roof, Stufe 2 with small golden wings, Stufe 3 with big wings
-- (folded while walking/resting, spread in the special idle and the attack) and a diamond-shaped lit window.
-- It takes over the stone species 'monolith' (stone, epic, bulwark). The id stays, so owned monsters,
-- abilities, balance rows and path enemies keep working; element, rarity, stats and abilities are untouched.
-- Names and description are my proposal. The stage image URLs make the app pick the baked art
-- (MonsterSheets.forUrl); the files themselves never have to exist. WITHOUT image_url the collection shows
-- the paw placeholder. Safe to run more than once. NOT applied.
update public.species_defs
set name = 'Lumenstone',
    description = 'An ancient stone lantern that woke up. The light inside never goes out, and the more it grows, the brighter its golden wings burn.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Lumenstone',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_0_back.png'),
      jsonb_build_object('name', 'Lumen Sentinel',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_1_back.png'),
      jsonb_build_object('name', 'Beacon Titan',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/monolith_2_back.png'))
where id = 'monolith';

select id, name, element, rarity, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs
where id = 'monolith';
