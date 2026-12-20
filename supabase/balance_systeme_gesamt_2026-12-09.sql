-- ═══════════════════════════════════════════════════════════════════════════
-- balance_systeme_gesamt_2026-12-09.sql — ALLE offenen Live-Änderungen des
-- Systems-Balancings 2026-12-09 in EINER Transaktion. Ersetzt die nie
-- angewendete balance_arten_pfad_2026-12-09.sql (gelöscht).
--
-- ANWENDUNG (vom User): Supabase SQL-Editor → Datei einfügen → Run, oder
--   supabase db query --linked -f supabase/balance_systeme_gesamt_2026-12-09.sql
-- Danach App neu laden (Defs werden beim Start geladen). IDEMPOTENT: ein
-- zweiter Lauf ändert nichts (absolute Werte; die Gen-Skalierung rechnet gegen
-- den aktuellen Art-Wert, beim zweiten Lauf ist der Faktor 1).
-- Vorher NICHT nötig: andere Dateien. Bereits live (geprüft 2026-12-09):
-- balance_alles_2026-11-29, balance_kampf_2026-12-05, kill_xp_1_8,
-- kill_xp_factor_6, gold_2026_11, aufbau_kurven, expedition_2026-11-30,
-- tiger_fire_starter. NICHT ausführen (überholt): balance_aufbau_2026-11,
-- set_ability_power_and_ap, set_ability_unlock_stages.
--
-- Inhalt (Herleitung docs/balancing.md §4f + §4g, Rohdaten
-- docs/qa/balance/2026-12-09/):
--  1. Kampfwerte je Art (Faktor 0,90–1,10 auf HP/ATK/DEF/SPD-Kurven) +
--     Gene bestehender Monster mitskaliert (User 2026-11-29).
--  2. Start-Kits von 12 Arten: Einträge, die vor ihrer Freischalt-Stufe
--     standen (die Engine liess sie still weg), auf die echte Stufe; ein
--     späterer Stufe-1-Zug rückt nach. Gleiche fünf Fähigkeiten, AP/Stufen
--     der Fähigkeiten (balance_kampf_2026-12-05) unverändert.
--  3. Pfad Ära I, Knoten 3–19: Kurve „Kampagne schwierig" (User 2026-12-09).
--  4. Pfad-Belohnungen: Kampfschule auf Knoten 6, Brutstätte + Zuchthütte von
--     Knoten 14 auf Knoten 9, Fischköder auf Knoten 3/7/11/13/16 (5 statt 2).
--  4d. Training Grounds: Ära II, Belohnung auf Boss-Knoten 20 (User 2026-12-10).
--  5. (auskommentiert) Option Common-Evolution +1 Level — Entscheidung User.
--
-- 1. Arten-Faktoren (Rundlauf innerhalb der Seltenheit vorher 15–74 %,
--    nachher 48–53 %, Nightblade 40 % am Deckel 1,10):
--   blazeling    uncommon  ×0.931  hp/atk/def/spd Basis 41.8→38.9 17.8→16.5 39.6→36.9 33.6→31.3
--   cinderhawk   rare      ×1.016  hp/atk/def/spd Basis 97.7→99.3 21.4→21.7 23.6→24.0 17.3→17.6
--   cragmole     uncommon  ×0.968  hp/atk/def/spd Basis 31.2→30.2 34.1→33.0 28.3→27.4 28.1→27.2
--   droplet      common    ×0.992  hp/atk/def/spd Basis 51.9→51.5 37.2→36.9 15.5→15.3 15.9→15.8
--   emberkit     common    ×0.936  hp/atk/def/spd Basis 17.6→16.4 40.2→37.6 9.8→9.2 37.0→34.7
--   frostpup     common    ×0.942  hp/atk/def/spd Basis 33.2→31.3 14.6→13.7 13.5→12.7 54.2→51.1
--   glacielle    uncommon  ×1.015  hp/atk/def/spd Basis 34.9→35.4 31.3→31.7 89.1→90.4 16.8→17.1
--   glimmergnaw  common    ×1.010  hp/atk/def/spd Basis 29.9→30.2 35.1→35.5 18.7→18.9 28.1→28.4
--   infernoclaw  epic      ×1.048  hp/atk/def/spd Basis 79.0→82.8 22.6→23.7 60.7→63.6 18.1→19.0
--   monolith     epic      ×1.020  hp/atk/def/spd Basis 22.3→22.7 72.7→74.2 22.9→23.4 23.5→24.0
--   mossgator    uncommon  ×1.050  hp/atk/def/spd Basis 32.4→34.0 18.1→19.0 40.7→42.8 42.6→44.8
--   nightblade   rare      ×1.100  hp/atk/def/spd Basis 78.7→86.6 23.0→25.3 42.6→46.8 18.5→20.4
--   pebblet      common    ×1.011  hp/atk/def/spd Basis 34.8→35.2 26.9→27.2 26.9→27.2 24.6→24.9
--   permafrost   epic      ×0.988  hp/atk/def/spd Basis 56.1→55.5 54.9→54.3 20.2→20.0 13.8→13.6
--   prismalynx   rare      ×0.952  hp/atk/def/spd Basis 26.7→25.4 41.4→39.4 14.6→13.9 39.1→37.2
--   shadowmouse  common    ×0.929  hp/atk/def/spd Basis 22.0→20.4 26.1→24.2 9.3→8.6 62.3→57.9
--   snowmote     common    ×0.918  hp/atk/def/spd Basis 60.3→55.4 25.1→23.1 55.8→51.2 15.6→14.3
--   sparkit      common    ×1.098  hp/atk/def/spd Basis 83.4→91.6 15.6→17.1 34.5→37.8 13.5→14.8
--   sprout       common    ×1.100  hp/atk/def/spd Basis 26.7→29.4 62.3→68.5 18.4→20.2 11.4→12.6
--   thornwood    rare      ×1.011  hp/atk/def/spd Basis 60.0→60.6 23.2→23.4 50.7→51.3 15.9→16.1
--   thunderwake  epic      ×0.977  hp/atk/def/spd Basis 51.0→49.8 30.0→29.3 33.1→32.3 30.0→29.3
--   tidelord     epic      ×0.993  hp/atk/def/spd Basis 55.0→54.6 55.0→54.6 23.8→23.6 15.9→15.7
--   tidewhisker  rare      ×0.905  hp/atk/def/spd Basis 24.4→22.1 56.9→51.5 8.5→7.7 35.9→32.5
--   umbros       uncommon  ×1.021  hp/atk/def/spd Basis 37.0→37.8 24.3→24.8 11.0→11.3 49.7→50.7
--   vineguard    epic      ×0.975  hp/atk/def/spd Basis 52.0→50.7 30.1→29.3 87.2→85.1 24.1→23.5
--   voltglider   rare      ×0.973  hp/atk/def/spd Basis 31.4→30.5 47.3→46.0 13.4→13.0 28.3→27.5
--   waveshark    uncommon  ×1.019  hp/atk/def/spd Basis 55.6→56.6 26.3→26.8 58.6→59.7 15.8→16.1
--   zappuppy     common    ×1.075  hp/atk/def/spd Basis 24.6→26.4 60.2→64.8 19.3→20.7 14.9→16.0
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- ── 1. Kampfwerte je Art + Gene ─────────────────────────────────────────────
do $fit$
begin
drop table if exists _fit;
create temp table _fit (id text primary key, f numeric not null, combat jsonb not null);
insert into _fit (id, f, combat) values
  ('blazeling', 0.931, '{"hp":{"growth":1.1893,"stage_base":[38.9426,48.6783,60.8478]},"attack":{"growth":0.6788,"stage_base":[16.543,20.6787,25.8485]},"defense":{"growth":1.1488,"stage_base":[36.9071,46.1337,57.6673]},"speed":{"growth":1.2738,"stage_base":[31.2672,39.0839,48.855]}}'::jsonb),
  ('cinderhawk', 1.016, '{"hp":{"growth":2.5337,"stage_base":[99.267,124.0837,155.1046]},"attack":{"growth":1.2506,"stage_base":[21.6946,27.1184,33.8979]},"defense":{"growth":0.8492,"stage_base":[24.0076,30.0095,37.5118]},"speed":{"growth":0.7259,"stage_base":[17.6051,22.0065,27.508]}}'::jsonb),
  ('cragmole', 0.968, '{"hp":{"growth":1.1932,"stage_base":[30.1917,37.7397,47.1746]},"attack":{"growth":0.8509,"stage_base":[32.9618,41.2022,51.5028]},"defense":{"growth":0.8176,"stage_base":[27.3588,34.1984,42.748]},"speed":{"growth":1.1236,"stage_base":[27.1745,33.9681,42.4602]}}'::jsonb),
  ('droplet', 0.992, '{"hp":{"growth":1.1093,"stage_base":[51.5003,64.3753,80.4692]},"attack":{"growth":1.8184,"stage_base":[36.857,46.0713,57.5891]},"defense":{"growth":0.8473,"stage_base":[15.3287,19.1609,23.951]},"speed":{"growth":0.4325,"stage_base":[15.787,19.7338,24.6673]}}'::jsonb),
  ('emberkit', 0.936, '{"hp":{"growth":0.446,"stage_base":[16.4407,20.5508,25.6885]},"attack":{"growth":1.3345,"stage_base":[37.6128,47.0159,58.7699]},"defense":{"growth":0.4116,"stage_base":[9.1807,11.4758,14.3448]},"speed":{"growth":1.1361,"stage_base":[34.6705,43.338,54.1726]}}'::jsonb),
  ('frostpup', 0.942, '{"hp":{"growth":0.6231,"stage_base":[31.3072,39.134,48.9175]},"attack":{"growth":0.3741,"stage_base":[13.7361,17.17,21.4625]},"defense":{"growth":0.4793,"stage_base":[12.6853,15.8567,19.8209]},"speed":{"growth":2.3226,"stage_base":[51.0913,63.8641,79.8302]}}'::jsonb),
  ('glacielle', 1.015, '{"hp":{"growth":1.3137,"stage_base":[35.4094,44.2618,55.3272]},"attack":{"growth":0.6339,"stage_base":[31.7438,39.6797,49.5997]},"defense":{"growth":3.5549,"stage_base":[90.3866,112.9832,141.229]},"speed":{"growth":0.4695,"stage_base":[17.097,21.3712,26.714]}}'::jsonb),
  ('glimmergnaw', 1.010, '{"hp":{"growth":0.9066,"stage_base":[30.213,37.7662,47.2078]},"attack":{"growth":0.8451,"stage_base":[35.4587,44.3232,55.4042]},"defense":{"growth":0.5332,"stage_base":[18.869,23.5863,29.4829]},"speed":{"growth":1.3523,"stage_base":[28.3545,35.4432,44.3041]}}'::jsonb),
  ('infernoclaw', 1.048, '{"hp":{"growth":2.4086,"stage_base":[82.8273,103.5341,129.4176]},"attack":{"growth":0.9595,"stage_base":[23.7328,29.6659,37.0824]},"defense":{"growth":2.0344,"stage_base":[63.6037,79.5047,99.3809]},"speed":{"growth":0.7677,"stage_base":[18.9862,23.7328,29.6659]}}'::jsonb),
  ('monolith', 1.020, '{"hp":{"growth":1.0269,"stage_base":[22.7013,28.3767,35.4708]},"attack":{"growth":2.7861,"stage_base":[74.1552,92.694,115.8675]},"defense":{"growth":0.5956,"stage_base":[23.3749,29.2187,36.5234]},"speed":{"growth":0.5819,"stage_base":[23.9649,29.9562,37.4452]}}'::jsonb),
  ('mossgator', 1.050, '{"hp":{"growth":1.4321,"stage_base":[34.0326,42.5408,53.176]},"attack":{"growth":0.9417,"stage_base":[19.0192,23.7739,29.7174]},"defense":{"growth":1.4503,"stage_base":[42.7618,53.4522,66.8153]},"speed":{"growth":1.0205,"stage_base":[44.7715,55.9644,69.9554]}}'::jsonb),
  ('nightblade', 1.100, '{"hp":{"growth":3.0817,"stage_base":[86.6051,108.2564,135.3205]},"attack":{"growth":0.7687,"stage_base":[25.2795,31.5995,39.4992]},"defense":{"growth":1.4506,"stage_base":[46.847,58.5588,73.1985]},"speed":{"growth":0.717,"stage_base":[20.3843,25.4804,31.8505]}}'::jsonb),
  ('pebblet', 1.011, '{"hp":{"growth":1.5472,"stage_base":[35.1557,43.9445,54.9307]},"attack":{"growth":0.7672,"stage_base":[27.2343,34.0429,42.5537]},"defense":{"growth":1.115,"stage_base":[27.2111,34.0139,42.5173]},"speed":{"growth":0.6285,"stage_base":[24.9049,31.1311,38.9139]}}'::jsonb),
  ('permafrost', 0.988, '{"hp":{"growth":1.5157,"stage_base":[55.4568,69.321,86.6513]},"attack":{"growth":1.69,"stage_base":[54.2691,67.8363,84.7954]},"defense":{"growth":0.9499,"stage_base":[19.9986,24.9983,31.2479]},"speed":{"growth":0.7739,"stage_base":[13.6301,17.0376,21.2969]}}'::jsonb),
  ('prismalynx', 0.952, '{"hp":{"growth":0.5543,"stage_base":[25.3923,31.7403,39.6755]},"attack":{"growth":1.6433,"stage_base":[39.4258,49.2823,61.6029]},"defense":{"growth":0.5741,"stage_base":[13.8557,17.3196,21.6496]},"speed":{"growth":1.0223,"stage_base":[37.1785,46.4731,58.0914]}}'::jsonb),
  ('shadowmouse', 0.929, '{"hp":{"growth":0.7437,"stage_base":[20.416,25.5199,31.8999]},"attack":{"growth":0.625,"stage_base":[24.2055,30.2569,37.8211]},"defense":{"growth":0.377,"stage_base":[8.605,10.7561,13.4451]},"speed":{"growth":2.1244,"stage_base":[57.8771,72.3463,90.4329]}}'::jsonb),
  ('snowmote', 0.918, '{"hp":{"growth":1.2768,"stage_base":[55.3851,69.2313,86.5391]},"attack":{"growth":0.4741,"stage_base":[23.0516,28.8145,36.0181]},"defense":{"growth":2.9219,"stage_base":[51.2449,64.0561,80.0701]},"speed":{"growth":0.5406,"stage_base":[14.2951,17.8689,22.336]}}'::jsonb),
  ('sparkit', 1.098, '{"hp":{"growth":2.1018,"stage_base":[91.6259,114.5324,143.1654]},"attack":{"growth":0.603,"stage_base":[17.0741,21.3427,26.6783]},"defense":{"growth":1.9627,"stage_base":[37.8263,47.2828,59.1036]},"speed":{"growth":0.7273,"stage_base":[14.8035,18.5043,23.1304]}}'::jsonb),
  ('sprout', 1.100, '{"hp":{"growth":1.0787,"stage_base":[29.4085,36.7607,45.9507]},"attack":{"growth":1.4718,"stage_base":[68.4858,85.6072,107.009]},"defense":{"growth":0.7092,"stage_base":[20.185,25.2313,31.5391]},"speed":{"growth":0.9623,"stage_base":[12.5833,15.7292,19.6615]}}'::jsonb),
  ('thornwood', 1.011, '{"hp":{"growth":2.461,"stage_base":[60.6458,75.8073,94.7591]},"attack":{"growth":0.9664,"stage_base":[23.4122,29.2653,36.5816]},"defense":{"growth":1.3134,"stage_base":[51.2606,64.0758,80.0947]},"speed":{"growth":0.6273,"stage_base":[16.1091,20.1364,25.1705]}}'::jsonb),
  ('thunderwake', 0.977, '{"hp":{"growth":1.5243,"stage_base":[49.8218,62.2773,77.8467]},"attack":{"growth":0.8333,"stage_base":[29.3156,36.6444,45.8056]},"defense":{"growth":1.3717,"stage_base":[32.3298,40.4123,50.5154]},"speed":{"growth":0.827,"stage_base":[29.3085,36.6357,45.7946]}}'::jsonb),
  ('tidelord', 0.993, '{"hp":{"growth":1.7366,"stage_base":[54.6174,68.2717,85.3396]},"attack":{"growth":1.7366,"stage_base":[54.6174,68.2717,85.3396]},"defense":{"growth":0.8593,"stage_base":[23.6183,29.5229,36.9037]},"speed":{"growth":0.5729,"stage_base":[15.7455,19.682,24.6025]}}'::jsonb),
  ('tidewhisker', 0.905, '{"hp":{"growth":0.5949,"stage_base":[22.1042,27.6302,34.5378]},"attack":{"growth":1.6403,"stage_base":[51.4531,64.3164,80.3956]},"defense":{"growth":0.4699,"stage_base":[7.6875,9.6095,12.0118]},"speed":{"growth":0.9932,"stage_base":[32.456,40.57,50.7125]}}'::jsonb),
  ('umbros', 1.021, '{"hp":{"growth":0.7508,"stage_base":[37.7681,47.2101,59.0127]},"attack":{"growth":0.7711,"stage_base":[24.7623,30.9529,38.6912]},"defense":{"growth":0.5053,"stage_base":[11.2741,14.0926,17.6157]},"speed":{"growth":2.2744,"stage_base":[50.6988,63.3734,79.2167]}}'::jsonb),
  ('vineguard', 0.975, '{"hp":{"growth":1.5074,"stage_base":[50.7466,63.4333,79.2916]},"attack":{"growth":0.806,"stage_base":[29.3334,36.6666,45.8333]},"defense":{"growth":3.4661,"stage_base":[85.0666,106.3333,132.9166]},"speed":{"growth":0.6449,"stage_base":[23.4667,29.3334,36.6666]}}'::jsonb),
  ('voltglider', 0.973, '{"hp":{"growth":0.8343,"stage_base":[30.5114,38.1393,47.6741]},"attack":{"growth":1.237,"stage_base":[46.0133,57.5166,71.8957]},"defense":{"growth":0.4297,"stage_base":[13.0012,16.2515,20.3144]},"speed":{"growth":1.4486,"stage_base":[27.4898,34.3623,42.9528]}}'::jsonb),
  ('waveshark', 1.019, '{"hp":{"growth":2.2958,"stage_base":[56.6242,70.7802,88.4754]},"attack":{"growth":0.7664,"stage_base":[26.7829,33.4786,41.8483]},"defense":{"growth":1.5872,"stage_base":[59.7472,74.684,93.3551]},"speed":{"growth":0.7054,"stage_base":[16.1039,20.1297,25.1623]}}'::jsonb),
  ('zappuppy', 1.075, '{"hp":{"growth":0.8129,"stage_base":[26.3917,32.9896,41.237]},"attack":{"growth":2.3137,"stage_base":[64.7548,80.9434,101.1793]},"defense":{"growth":0.4561,"stage_base":[20.6946,25.8683,32.3354]},"speed":{"growth":0.5033,"stage_base":[15.9871,19.9838,24.9798]}}'::jsonb);

-- Gene aller bestehenden Monster (VOR dem Arten-Update, sonst alt = neu).
update public.creatures c
set stat_base = c.stat_base || coalesce((
      select jsonb_object_agg(k, round(((c.stat_base->>k)::numeric
        * (r.combat->k->'stage_base'->>0)::numeric
        / (s.stats->k->'stage_base'->>0)::numeric), 4))
      from jsonb_object_keys(r.combat) as k
      where c.stat_base ? k
        and (s.stats->k->'stage_base'->>0)::numeric > 0), '{}'::jsonb),
    stat_slope = c.stat_slope || coalesce((
      select jsonb_object_agg(k, round(((c.stat_slope->>k)::numeric
        * (r.combat->k->>'growth')::numeric
        / (s.stats->k->>'growth')::numeric), 4))
      from jsonb_object_keys(r.combat) as k
      where c.stat_slope ? k
        and (s.stats->k->>'growth')::numeric > 0), '{}'::jsonb)
from _fit r
join public.species_defs s on s.id = r.id
where c.species_id = r.id;

-- Arten (absolute Werte).
update public.species_defs s
set stats = s.stats || r.combat
from _fit r
where s.id = r.id;
drop table if exists _fit;
end $fit$;

-- ── 2. Start-Kits (14 Lücken in 12 Arten) ──────────────────────────────────
-- Gemessen: Starter-Paare und -Spiegel mit korrigiertem Kit unverändert
-- (inf>tid 1 %, inf>vin 100 %, tid>vin 2 %, Spiegel 49–51 %), das Spiel
-- zeigt nur keine Züge mehr an, die im Kampf fehlen.
update public.species_defs set abilities = '[{"id":"spritzer","unlock_stage":0},{"id":"flutwelle","unlock_stage":1},{"id":"regeneration","unlock_stage":0},{"id":"panzerung","unlock_stage":0},{"id":"tsunami","unlock_stage":2}]'::jsonb where id = 'tidelord';
update public.species_defs set abilities = '[{"id":"rankenhieb","unlock_stage":0},{"id":"blattsturm","unlock_stage":1},{"id":"zeitdruck","unlock_stage":0},{"id":"wurzelgriff","unlock_stage":0},{"id":"gaia_zorn","unlock_stage":2}]'::jsonb where id = 'vineguard';
update public.species_defs set abilities = '[{"id":"funke","unlock_stage":0},{"id":"fokus_schlag","unlock_stage":0},{"id":"kraftakt","unlock_stage":1},{"id":"glutwelle","unlock_stage":1},{"id":"inferno","unlock_stage":2}]'::jsonb where id = 'infernoclaw';
update public.species_defs set abilities = '[{"id":"rankenhieb","unlock_stage":0},{"id":"blattsturm","unlock_stage":1},{"id":"kraftakt","unlock_stage":1},{"id":"wurzelgriff","unlock_stage":0},{"id":"gaia_zorn","unlock_stage":2}]'::jsonb where id = 'mossgator';
update public.species_defs set abilities = '[{"id":"funkenschlag","unlock_stage":0},{"id":"donnerkeil","unlock_stage":0},{"id":"aderlass","unlock_stage":1},{"id":"gewittersturm","unlock_stage":1},{"id":"blitzschlag_final","unlock_stage":2}]'::jsonb where id = 'voltglider';
update public.species_defs set abilities = '[{"id":"schattenkralle","unlock_stage":0},{"id":"nachtschwinge","unlock_stage":2},{"id":"zeitdruck","unlock_stage":0},{"id":"aderlass","unlock_stage":1},{"id":"dunkelpuls","unlock_stage":0}]'::jsonb where id = 'shadowmouse';
update public.species_defs set abilities = '[{"id":"lichtblitz","unlock_stage":0},{"id":"strahlenstoss","unlock_stage":0},{"id":"prisma_strahl","unlock_stage":1},{"id":"regeneration","unlock_stage":0},{"id":"sonnenzorn","unlock_stage":2}]'::jsonb where id = 'solarion';
update public.species_defs set abilities = '[{"id":"steinwurf","unlock_stage":0},{"id":"felsschlag","unlock_stage":0},{"id":"kraftakt","unlock_stage":1},{"id":"erdstoss","unlock_stage":0},{"id":"gebirgszorn","unlock_stage":2}]'::jsonb where id = 'terraking';
update public.species_defs set abilities = '[{"id":"funkenschlag","unlock_stage":0},{"id":"donnerkeil","unlock_stage":0},{"id":"kraftakt","unlock_stage":1},{"id":"gewittersturm","unlock_stage":1},{"id":"blitzschlag_final","unlock_stage":2}]'::jsonb where id = 'thunderwake';
update public.species_defs set abilities = '[{"id":"schattenkralle","unlock_stage":0},{"id":"nachtschwinge","unlock_stage":2},{"id":"kampfrausch","unlock_stage":0},{"id":"dunkelpuls","unlock_stage":0},{"id":"finsternis","unlock_stage":1}]'::jsonb where id = 'umbros';
update public.species_defs set abilities = '[{"id":"schattenkralle","unlock_stage":0},{"id":"biss","unlock_stage":0},{"id":"nachtschwinge","unlock_stage":2},{"id":"dunkelpuls","unlock_stage":0},{"id":"finsternis","unlock_stage":1}]'::jsonb where id = 'nightblade';
update public.species_defs set abilities = '[{"id":"rankenhieb","unlock_stage":0},{"id":"blattsturm","unlock_stage":1},{"id":"aderlass","unlock_stage":1},{"id":"wurzelgriff","unlock_stage":0},{"id":"regeneration","unlock_stage":2}]'::jsonb where id = 'sprout';

-- ── 3. Pfad Ära I, Knoten 3–19 (Boss Knoten 20 bleibt: Solarion 12 + Vineguard 10)
-- Ziel (User 2026-12-09): wer NUR den Pfad kämpft, scheitert ab Mitte Ära I
-- regelmässig; wer trainiert/fängt/züchtet (+2 Level, volle Party), gewinnt
-- meist. Gemessen (campaign-Probe, 120 Kampagnen je Starter-Mix):
--   Knoten  1–9 : Pfad-only Erstversuch 83–100 %, mit Nebenaktivität 90–100 %
--   Knoten 10–14: Pfad-only 43–79 %,  mit Nebenaktivität 62–85 %
--   Knoten 15–19: Pfad-only  9–37 %,  mit Nebenaktivität 73–88 %
--   Boss 20     : Pfad-only 13 %,     mit Nebenaktivität 68 % (unverändert)
-- Knoten 3–5 typ-fair (Stein/Blitz/Eis statt Schatten/Schatten/Pflanze):
-- vorher Tidelord 82/42/69 %, jetzt alle Starter 83–98 %.
-- Ab Knoten 6 bewusst Gegner = Party (2v2, ab 16 3v3) statt der früheren
-- Faustregel „Gegner ≤ Party − 1" (balance-systems 2026-11-29).
update public.path_nodes set enemies = '[{"level":3,"speciesId":"pebblet"}]'::jsonb where node_order = 3 and not is_boss;
update public.path_nodes set enemies = '[{"level":4,"speciesId":"zappuppy"}]'::jsonb where node_order = 4 and not is_boss;
update public.path_nodes set enemies = '[{"level":5,"speciesId":"snowmote"}]'::jsonb where node_order = 5 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"vineguard"}]'::jsonb where node_order = 6 and not is_boss;
update public.path_nodes set enemies = '[{"level":6,"speciesId":"prismalynx"},{"level":4,"speciesId":"droplet"}]'::jsonb where node_order = 7 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"voltglider"},{"level":5,"speciesId":"sparkit"}]'::jsonb where node_order = 8 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"waveshark"},{"level":7,"speciesId":"emberkit"}]'::jsonb where node_order = 9 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"vineguard"},{"level":6,"speciesId":"frostpup"}]'::jsonb where node_order = 10 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"monolith"},{"level":6,"speciesId":"umbros"}]'::jsonb where node_order = 11 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"tidewhisker"},{"level":8,"speciesId":"cragmole"}]'::jsonb where node_order = 12 and not is_boss;
update public.path_nodes set enemies = '[{"level":7,"speciesId":"permafrost"},{"level":7,"speciesId":"mossgator"}]'::jsonb where node_order = 13 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"thunderwake"},{"level":9,"speciesId":"thornwood"}]'::jsonb where node_order = 14 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"infernoclaw"},{"level":9,"speciesId":"voltglider"}]'::jsonb where node_order = 15 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"monolith"},{"level":9,"speciesId":"tidelord"},{"level":7,"speciesId":"glacielle"}]'::jsonb where node_order = 16 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"tidelord"},{"level":9,"speciesId":"nightblade"},{"level":7,"speciesId":"blazeling"}]'::jsonb where node_order = 17 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"prismalynx"},{"level":10,"speciesId":"permafrost"},{"level":7,"speciesId":"cinderhawk"}]'::jsonb where node_order = 18 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"thunderwake"},{"level":9,"speciesId":"vineguard"},{"level":8,"speciesId":"tidewhisker"}]'::jsonb where node_order = 19 and not is_boss;

-- ── 4. Pfad-Belohnungen ────────────────────────────────────────────────────
-- 4a. Kampfschule auf Knoten 6 (bisher ohne Knoten = ab Start frei, weil
--     building_defs keine Zeile hat und der Code-Fallback gilt). Ab Knoten 6
--     braucht der Spieler Training für die Wand ab Knoten 10.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         coalesce(rewards->'buildings', '[]'::jsonb) || '["combat_school"]'::jsonb)
 where node_order = 6 and not is_boss
   and not coalesce(rewards->'buildings', '[]'::jsonb) ? 'combat_school';

-- 4b. Brutstätte + Zuchthütte von Knoten 14 auf Knoten 9.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('hatchery', 'breeding_hut')))
 where node_order <> 9 and rewards->'buildings' ?| array['hatchery', 'breeding_hut'];
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         coalesce(rewards->'buildings', '[]'::jsonb) || '["hatchery", "breeding_hut"]'::jsonb)
 where node_order = 9 and not is_boss
   and not coalesce(rewards->'buildings', '[]'::jsonb) ?| array['hatchery', 'breeding_hut'];

-- 4c. Fischköder: je 1 auf Knoten 3, 7, 11, 13, 16 (bisher nur 7 und 16).
--     Ära I ab Pfad 5 Köder + Startziele 3 + Truhe Tag 5/7; Fang bleibt
--     Nebenaktivität (Köder günstiger herstellbar, siehe item_definitions).
update public.path_nodes
   set rewards = jsonb_set(rewards, '{items}',
         coalesce(rewards->'items', '{}'::jsonb) || '{"catch_lure": 1}'::jsonb)
 where node_order in (3, 7, 11, 13, 16) and not is_boss;

-- ── 4d. Training Grounds in Ära II (User 2026-12-10) ───────────────────────
-- Bisher war es eine Ära-III-Definition ohne Pfad-Knoten (nie baubar). Jetzt
-- Ära II (Code-Default: building_definitions.dart), freigespielt mit dem
-- Boss-Knoten 20 (Ära II hat live keine eigenen Knoten; Ära-II-Gebäude wie
-- refinery_e2 hängen auch an Ära-I-Knoten). Eine evtl. vorhandene DB-Zeile
-- bekommt die Ära mit, damit sie den Code-Default nicht überstimmt.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         coalesce(rewards->'buildings', '[]'::jsonb) || '["training_grounds"]'::jsonb)
 where node_order = 20 and is_boss
   and not coalesce(rewards->'buildings', '[]'::jsonb) ? 'training_grounds';
update public.building_defs
   set era_ids = '["era_2"]'::jsonb
 where id = 'training_grounds' and era_ids <> '["era_2"]'::jsonb;

-- ── 5. OPTION (auskommentiert): Common-Evolution +1 Level ──────────────────
-- Lv 10 (Ära-I-Kappe), Rundlauf über alle Arten: Common 60 %, Uncommon 35 %,
-- Rare 42 %, Epic 56 % — frisch evolvierte Commons (Evolution meist Lv 10)
-- schlagen nicht evolvierte Uncommon/Rare. Mit +1: 43 / 45 / 52 / 66 %
-- (Leiter stimmt), Lv 20 unverändert (36/51/56/67). Preis: 5 von 10 Commons
-- evolvieren erst in Ära II, und der Nebenaktivitäts-Spieler verliert am
-- Boss 68 → 49 %. Empfehlung: NICHT ausführen (siehe Bericht).
-- update public.species_defs set evo_level_1 = 9, evo_level_2 = 27 where id = 'droplet';  -- war 8/26
-- update public.species_defs set evo_level_1 = 10, evo_level_2 = 33 where id = 'emberkit';  -- war 9/32
-- update public.species_defs set evo_level_1 = 11, evo_level_2 = 29 where id = 'frostpup';  -- war 10/28
-- update public.species_defs set evo_level_1 = 13, evo_level_2 = 31 where id = 'glimmergnaw';  -- war 12/30
-- update public.species_defs set evo_level_1 = 11, evo_level_2 = 29 where id = 'pebblet';  -- war 10/28
-- update public.species_defs set evo_level_1 = 8, evo_level_2 = 26 where id = 'shadowmouse';  -- war 7/25
-- update public.species_defs set evo_level_1 = 11, evo_level_2 = 29 where id = 'snowmote';  -- war 10/28
-- update public.species_defs set evo_level_1 = 11, evo_level_2 = 29 where id = 'sparkit';  -- war 10/28
-- update public.species_defs set evo_level_1 = 16, evo_level_2 = 37 where id = 'sprout';  -- war 15/36
-- update public.species_defs set evo_level_1 = 11, evo_level_2 = 29 where id = 'zappuppy';  -- war 10/28

commit;

-- Kontrolle nachher (lesend):
-- select node_order, enemies, rewards from public.path_nodes where node_order <= 20 order by 1;
-- select id, abilities from public.species_defs where id in ('tidelord','vineguard','infernoclaw');
-- select id, round((stats->'attack'->'stage_base'->>0)::numeric, 1) atk from public.species_defs order by 1;
