-- The fire tiger (voxel art in assets/images/monsters/tiger_s0..2, live fire in the app) takes over the
-- fire starter species id 'blazeling' from the phoenix line. The id stays, so every owned monster,
-- ability and image URL keeps working; only the names change.
-- To bring the phoenix line back as its own monster later, give it a new species id.
update public.species_defs
set name = 'Emberkit',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Emberkit"'), '{1,name}', '"Flameprowl"'), '{2,name}', '"Infernotiger"')
where id = 'blazeling';
