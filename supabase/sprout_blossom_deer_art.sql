-- Blossom deer line (voxel art in assets/images/monsters/deer_s0..2, tool/blender/deer.py + deer_anim.py):
-- Stufe 1 fawn with antler stumps, Stufe 2 young deer with slim antlers and a leaf vine, Stufe 3 stag with wide
-- antlers and a flower wreath. It takes over the plant species 'sprout' (common). The id stays, so every owned
-- monster, ability, stat and image URL keeps working; only names, description and the stage image URLs change.
-- The stage image URLs make the app pick the baked art (MonsterSheets.forUrl); the files themselves never have
-- to exist. WITHOUT image_url the collection shows the paw placeholder. Safe to run more than once.
update public.species_defs
set name = 'Fawnling',
    description = 'A spotted fawn that grows from a blossom-crowned youngster into a stag whose antlers host the songbirds of spring.',
    stages = jsonb_build_array(
      jsonb_build_object('name', 'Fawnling',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_0.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_0_back.png'),
      jsonb_build_object('name', 'Blossomdeer',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_1.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_1_back.png'),
      jsonb_build_object('name', 'Springstag',
        'image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_2.png',
        'back_image_url', 'https://wyvgehzwpslbpibggmea.supabase.co/storage/v1/object/public/creature-images/sprout_2_back.png'))
where id = 'sprout';

-- Check:
select id, name, stages::jsonb -> 0 ->> 'name' as s0, stages::jsonb -> 1 ->> 'name' as s1, stages::jsonb -> 2 ->> 'name' as s2
from public.species_defs where id = 'sprout';
