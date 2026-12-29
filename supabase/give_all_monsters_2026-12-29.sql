-- Gibt olivier.hirschi@hotmail.ch von JEDER Art je ein Monster pro Stufe (1-3 = stage 0-2).
-- Im Supabase SQL-Editor ausführen. Liest species_defs, also automatisch alle aktuellen Arten.
-- Level: Stufe 1 = Lv 1, Stufe 2 = evo_level_1, Stufe 3 = evo_level_2.
-- Stats = Art-Mittelwert der jeweiligen Stufe, Steigung = growth. Fähigkeiten bleiben NULL
-- und werden beim nächsten Laden im Spiel automatisch befüllt (backfillAbilities).
-- Idempotent: Art+Stufe, die der Account schon besitzt, wird übersprungen (also nie doppelt).

insert into public.creatures
  (user_id, species_id, nickname, gender, level, xp, stage, stat_base, stat_slope, current_hp)
select
  u.id,
  sp.id,
  null,
  'male',
  case st.stage when 0 then 1 when 1 then coalesce(sp.evo_level_1, 25) else coalesce(sp.evo_level_2, 50) end,
  0,
  st.stage,
  (select jsonb_object_agg(k, ((v->'stage_base')->>st.stage)::double precision)
     from jsonb_each(sp.stats) as e(k, v)),
  (select jsonb_object_agg(k, (v->>'growth')::double precision)
     from jsonb_each(sp.stats) as e(k, v)),
  -1
from auth.users u
cross join public.species_defs sp
cross join generate_series(0, 2) as st(stage)
where u.email = 'olivier.hirschi@hotmail.ch'
  and not exists (
    select 1 from public.creatures c
    where c.user_id = u.id and c.species_id = sp.id and c.stage = st.stage
  );
