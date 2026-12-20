-- ═══════════════════════════════════════════════════════════════════════════
-- balance_alles_2026-11-29.sql — ALLE offenen Balance-Änderungen in einer Datei
--
-- STAND 2026-12-09: LIVE ANGEWENDET (geprüft: Arten-Stats, Pfad, Survival-
-- Spalte, Scout Post Knoten 2 stimmen mit der DB überein). Nicht erneut nötig.
-- NICHT automatisch angewendet. Einmal im Supabase-SQL-Editor ausführen
-- (oder: supabase db query --linked -f supabase/balance_alles_2026-11-29.sql).
-- Eine Transaktion, IDEMPOTENT: ein zweiter Lauf ändert nichts mehr.
--
-- Ersetzt (gelöscht): balance_species_reroll_2026-11-29.sql,
-- balance_pfad_2026-11-29.sql, balance_systeme2_2026-11-30.sql,
-- balance_starter_infernoclaw_2026-11-29.sql. Bereits LIVE (geprüft
-- 2026-11-29, hier nicht enthalten): balance_kill_xp_1_8, balance_gold_2026_11,
-- balance_aufbau_2026-11, balance_aufbau_kurven_2026-11.
--
-- Inhalt (Herleitung + Messwerte: docs/balancing.md §4d/§10, Rohdaten
-- docs/qa/balance/2026-11-29/, -29b/, -30/):
--   A. Arten: Kampf-Stats aller 30 Arten neu (Archetyp-Budgetfaktor,
--      Archetypen 46–65 % statt 7–96 %), Evolution Stufe 2 von Uncommon/Rare/
--      Epic in Ära II (14–20, Starter 18–20).
--   B. Gene ALLER bestehenden Monster an die neuen Arten angepasst (User
--      2026-11-29: Spiel unreleased, Option C). Skaliert statt neu gewürfelt:
--      jedes Monster behält seine individuelle Güte (Gen ÷ Art-Wert), der
--      Evolutionsbonus bleibt stimmig, und es ist idempotent (gerechnet gegen
--      den aktuellen species_defs-Stand, VOR A).
--   C. Pfad Ära I: Gegnerzahl ≤ Party − 1, Level ≤ 10, Boss Lv 12 + 1
--      Begleiter (Lv 10) → 73 % Sieg; Scout Post schon auf Knoten 2.
--   D. Survival-Rekord-Spalte (Exploit), breedingK 260, Fell-Pakete → Fisch.
-- ═══════════════════════════════════════════════════════════════════════════


begin;

-- ── A/B-Daten: neue Kampf-Stats + Evolutionslevel je Art ───────────────────
-- (rollCurves, jitter 0,35, Seed 20261129; Starter exakt. Spalten: id,
-- Kampf-Stats, evo1 neu, evo2 neu, evo1 alt, evo2 alt.)
do $reroll$
begin
drop table if exists _reroll;
create temp table _reroll (
  id text primary key,
  combat jsonb not null,
  evo1 int not null,
  evo2 int not null,
  old_evo1 int not null,
  old_evo2 int not null
);

insert into _reroll (id, combat, evo1, evo2, old_evo1, old_evo2) values
('blazeling', '{"hp":{"growth":1.2774,"stage_base":[41.8288,52.286,65.3575]},"attack":{"growth":0.7291,"stage_base":[17.7691,22.2113,27.7642]},"defense":{"growth":1.2339,"stage_base":[39.6424,49.5529,61.9412]},"speed":{"growth":1.3682,"stage_base":[33.5845,41.9806,52.4758]},"catchRate":{"growth":0.4574,"stage_base":[19.1536,23.942,29.9275]}}'::jsonb, 14, 39, 24, 49),
  ('cinderhawk', '{"hp":{"growth":2.4938,"stage_base":[97.7037,122.1296,152.662]},"attack":{"growth":1.2309,"stage_base":[21.353,26.6913,33.3641]},"defense":{"growth":0.8358,"stage_base":[23.6295,29.5369,36.9211]},"speed":{"growth":0.7145,"stage_base":[17.3279,21.6599,27.0748]},"catchRate":{"growth":0.6506,"stage_base":[17.7578,22.1973,27.7466]}}'::jsonb, 16, 41, 22, 47),
  ('cragmole', '{"hp":{"growth":1.2326,"stage_base":[31.1898,38.9873,48.7341]},"attack":{"growth":0.879,"stage_base":[34.0514,42.5643,53.2054]},"defense":{"growth":0.8446,"stage_base":[28.2632,35.3289,44.1612]},"speed":{"growth":1.1607,"stage_base":[28.0728,35.091,43.8638]},"catchRate":{"growth":0.4885,"stage_base":[16.5849,20.7312,25.914]}}'::jsonb, 14, 39, 24, 49),
  ('droplet', '{"hp":{"growth":1.1182,"stage_base":[51.9156,64.8945,81.1181]},"attack":{"growth":1.8331,"stage_base":[37.1542,46.4428,58.0535]},"defense":{"growth":0.8541,"stage_base":[15.4523,19.3154,24.1442]},"speed":{"growth":0.436,"stage_base":[15.9143,19.8929,24.8662]},"catchRate":{"growth":0.356,"stage_base":[17.4825,21.8531,27.3164]}}'::jsonb, 8, 26, 8, 26),
  ('emberkit', '{"hp":{"growth":0.4765,"stage_base":[17.5648,21.956,27.445]},"attack":{"growth":1.4257,"stage_base":[40.1846,50.2307,62.7884]},"defense":{"growth":0.4397,"stage_base":[9.8084,12.2605,15.3256]},"speed":{"growth":1.2138,"stage_base":[37.0411,46.3013,57.8767]},"catchRate":{"growth":0.4286,"stage_base":[14.9309,18.6636,23.3295]}}'::jsonb, 9, 32, 9, 32),
  ('frostpup', '{"hp":{"growth":0.6615,"stage_base":[33.2348,41.5435,51.9294]},"attack":{"growth":0.3971,"stage_base":[14.5818,18.2272,22.784]},"defense":{"growth":0.5088,"stage_base":[13.4664,16.833,21.0413]},"speed":{"growth":2.4656,"stage_base":[54.2371,67.7963,84.7454]},"catchRate":{"growth":0.4769,"stage_base":[19.7718,24.7148,30.8935]}}'::jsonb, 10, 28, 10, 28),
  ('glacielle', '{"hp":{"growth":1.2943,"stage_base":[34.8861,43.6077,54.5096]},"attack":{"growth":0.6245,"stage_base":[31.2747,39.0933,48.8667]},"defense":{"growth":3.5024,"stage_base":[89.0508,111.3135,139.1419]},"speed":{"growth":0.4626,"stage_base":[16.8443,21.0554,26.3192]},"catchRate":{"growth":0.4716,"stage_base":[18.6078,23.2598,29.0747]}}'::jsonb, 14, 39, 24, 49),
  ('glimmergnaw', '{"hp":{"growth":0.8976,"stage_base":[29.9139,37.3923,46.7404]},"attack":{"growth":0.8367,"stage_base":[35.1076,43.8844,54.8556]},"defense":{"growth":0.5279,"stage_base":[18.6822,23.3528,29.191]},"speed":{"growth":1.3389,"stage_base":[28.0738,35.0923,43.8654]},"catchRate":{"growth":0.3833,"stage_base":[7.7523,9.6903,12.1129]}}'::jsonb, 12, 30, 12, 30),
  ('infernoclaw', '{"hp":{"growth":2.2983,"stage_base":[79.0337,98.7921,123.4901]},"attack":{"growth":0.9156,"stage_base":[22.6458,28.3072,35.384]},"defense":{"growth":1.9412,"stage_base":[60.6906,75.8633,94.8291]},"speed":{"growth":0.7325,"stage_base":[18.1166,22.6458,28.3072]},"catchRate":{"growth":0.7325,"stage_base":[18.1166,22.6458,28.3072]}}'::jsonb, 18, 43, 24, 49),
  ('monolith', '{"hp":{"growth":1.0068,"stage_base":[22.2562,27.8203,34.7753]},"attack":{"growth":2.7315,"stage_base":[72.7012,90.8765,113.5956]},"defense":{"growth":0.5839,"stage_base":[22.9166,28.6458,35.8073]},"speed":{"growth":0.5705,"stage_base":[23.495,29.3688,36.711]},"catchRate":{"growth":0.3614,"stage_base":[16.2526,20.3157,25.3946]}}'::jsonb, 19, 44, 27, 52),
  ('mossgator', '{"hp":{"growth":1.3639,"stage_base":[32.412,40.515,50.6438]},"attack":{"growth":0.8969,"stage_base":[18.1135,22.6418,28.3023]},"defense":{"growth":1.3812,"stage_base":[40.7255,50.9069,63.6336]},"speed":{"growth":0.9719,"stage_base":[42.6395,53.2994,66.6242]},"catchRate":{"growth":0.452,"stage_base":[18.0879,22.6099,28.2623]}}'::jsonb, 14, 39, 24, 49),
  ('nightblade', '{"hp":{"growth":2.8015,"stage_base":[78.7319,98.4149,123.0186]},"attack":{"growth":0.6988,"stage_base":[22.9814,28.7268,35.9084]},"defense":{"growth":1.3187,"stage_base":[42.5882,53.2353,66.5441]},"speed":{"growth":0.6518,"stage_base":[18.5312,23.164,28.955]},"catchRate":{"growth":0.4549,"stage_base":[14.9392,18.6739,23.3424]}}'::jsonb, 16, 41, 21, 46),
  ('pebblet', '{"hp":{"growth":1.5304,"stage_base":[34.7732,43.4664,54.333]},"attack":{"growth":0.7589,"stage_base":[26.938,33.6725,42.0907]},"defense":{"growth":1.1029,"stage_base":[26.915,33.6438,42.0547]},"speed":{"growth":0.6217,"stage_base":[24.6339,30.7924,38.4905]},"catchRate":{"growth":0.3645,"stage_base":[18.0912,22.614,28.2675]}}'::jsonb, 10, 28, 10, 28),
  ('permafrost', '{"hp":{"growth":1.5341,"stage_base":[56.1304,70.163,87.7037]},"attack":{"growth":1.7105,"stage_base":[54.9282,68.6602,85.8253]},"defense":{"growth":0.9614,"stage_base":[20.2415,25.3019,31.6274]},"speed":{"growth":0.7833,"stage_base":[13.7956,17.2445,21.5556]},"catchRate":{"growth":0.5274,"stage_base":[20.407,25.5088,31.8859]}}'::jsonb, 19, 44, 27, 52),
  ('prismalynx', '{"hp":{"growth":0.5823,"stage_base":[26.6726,33.3407,41.6759]},"attack":{"growth":1.7262,"stage_base":[41.4137,51.7671,64.7089]},"defense":{"growth":0.603,"stage_base":[14.5543,18.1929,22.7412]},"speed":{"growth":1.0738,"stage_base":[39.053,48.8163,61.0204]},"catchRate":{"growth":0.4711,"stage_base":[12.0026,15.0033,18.7541]}}'::jsonb, 17, 42, 23, 48),
  ('shadowmouse', '{"hp":{"growth":0.8005,"stage_base":[21.9763,27.4703,34.3379]},"attack":{"growth":0.6728,"stage_base":[26.0554,32.5693,40.7116]},"defense":{"growth":0.4058,"stage_base":[9.2626,11.5782,14.4727]},"speed":{"growth":2.2868,"stage_base":[62.3004,77.8755,97.3444]},"catchRate":{"growth":0.3438,"stage_base":[15.6972,19.6215,24.5269]}}'::jsonb, 7, 25, 7, 25),
  ('snowmote', '{"hp":{"growth":1.3908,"stage_base":[60.3323,75.4154,94.2692]},"attack":{"growth":0.5165,"stage_base":[25.1107,31.3883,39.2354]},"defense":{"growth":3.1829,"stage_base":[55.8223,69.7779,87.2223]},"speed":{"growth":0.5889,"stage_base":[15.572,19.465,24.3312]},"catchRate":{"growth":0.3631,"stage_base":[24.4276,30.5345,38.1681]}}'::jsonb, 10, 28, 10, 28),
  ('solarion', '{"hp":{"growth":1.1627,"stage_base":[33.8125,42.2657,52.8321]},"attack":{"growth":1.8338,"stage_base":[52.4852,65.6066,82.0082]},"defense":{"growth":0.5976,"stage_base":[19.58,24.475,30.5937]},"speed":{"growth":1.1273,"stage_base":[39.0683,48.8354,61.0442]},"catchRate":{"growth":0.4582,"stage_base":[10.4426,13.0532,16.3165]}}'::jsonb, 26, 51, 26, 51),
  ('sparkit', '{"hp":{"growth":1.9142,"stage_base":[83.448,104.31,130.3874]},"attack":{"growth":0.5492,"stage_base":[15.5502,19.4378,24.2972]},"defense":{"growth":1.7875,"stage_base":[34.4502,43.0627,53.8284]},"speed":{"growth":0.6624,"stage_base":[13.4822,16.8527,21.0659]},"catchRate":{"growth":0.6033,"stage_base":[18.5722,23.2153,29.0191]}}'::jsonb, 10, 28, 10, 28),
  ('sprout', '{"hp":{"growth":0.9806,"stage_base":[26.735,33.4188,41.7734]},"attack":{"growth":1.338,"stage_base":[62.2598,77.8247,97.2809]},"defense":{"growth":0.6447,"stage_base":[18.35,22.9375,28.6719]},"speed":{"growth":0.8748,"stage_base":[11.4394,14.2993,17.8741]},"catchRate":{"growth":0.5403,"stage_base":[12.5671,15.7089,19.6362]}}'::jsonb, 15, 36, 15, 36),
  ('terraking', '{"hp":{"growth":1.7275,"stage_base":[49.5488,61.936,77.42]},"attack":{"growth":0.8368,"stage_base":[24.2543,30.3178,37.8973]},"defense":{"growth":1.619,"stage_base":[40.7331,50.9163,63.6454]},"speed":{"growth":1.4003,"stage_base":[53.2853,66.6066,83.2582]},"catchRate":{"growth":0.6775,"stage_base":[20.0111,25.0138,31.2673]}}'::jsonb, 26, 51, 26, 51),
  ('thornwood', '{"hp":{"growth":2.4342,"stage_base":[59.986,74.9825,93.7281]},"attack":{"growth":0.9559,"stage_base":[23.1575,28.9469,36.1836]},"defense":{"growth":1.2991,"stage_base":[50.7029,63.3786,79.2232]},"speed":{"growth":0.6205,"stage_base":[15.9338,19.9173,24.8966]},"catchRate":{"growth":0.6161,"stage_base":[27.9917,34.9896,43.7371]}}'::jsonb, 20, 45, 30, 55),
  ('thunderwake', '{"hp":{"growth":1.5602,"stage_base":[50.9947,63.7434,79.6793]},"attack":{"growth":0.8529,"stage_base":[30.0057,37.5071,46.8839]},"defense":{"growth":1.404,"stage_base":[33.0909,41.3637,51.7046]},"speed":{"growth":0.8465,"stage_base":[29.9985,37.4982,46.8727]},"catchRate":{"growth":0.5905,"stage_base":[13.5317,16.9146,21.1433]}}'::jsonb, 19, 44, 27, 52),
  ('tidelord', '{"hp":{"growth":1.7488,"stage_base":[55.0024,68.753,85.9412]},"attack":{"growth":1.7488,"stage_base":[55.0024,68.753,85.9412]},"defense":{"growth":0.8654,"stage_base":[23.7848,29.731,37.1638]},"speed":{"growth":0.5769,"stage_base":[15.8565,19.8207,24.7759]},"catchRate":{"growth":0.5769,"stage_base":[15.8565,19.8207,24.7759]}}'::jsonb, 20, 45, 29, 54),
  ('tidewhisker', '{"hp":{"growth":0.6573,"stage_base":[24.4245,30.5306,38.1633]},"attack":{"growth":1.8125,"stage_base":[56.8543,71.0679,88.8349]},"defense":{"growth":0.5192,"stage_base":[8.4945,10.6182,13.2727]},"speed":{"growth":1.0975,"stage_base":[35.863,44.8287,56.0359]},"catchRate":{"growth":0.37,"stage_base":[8.0599,10.0749,12.5936]}}'::jsonb, 16, 41, 22, 47),
  ('umbros', '{"hp":{"growth":0.7354,"stage_base":[36.9913,46.2391,57.7989]},"attack":{"growth":0.7552,"stage_base":[24.253,30.3163,37.8954]},"defense":{"growth":0.4949,"stage_base":[11.0422,13.8027,17.2534]},"speed":{"growth":2.2276,"stage_base":[49.656,62.0699,77.5874]},"catchRate":{"growth":0.5305,"stage_base":[20.3646,25.4557,31.8196]}}'::jsonb, 14, 39, 25, 50),
  ('vineguard', '{"hp":{"growth":1.546,"stage_base":[52.0478,65.0598,81.3247]},"attack":{"growth":0.8267,"stage_base":[30.0855,37.6068,47.0085]},"defense":{"growth":3.555,"stage_base":[87.2478,109.0598,136.3247]},"speed":{"growth":0.6614,"stage_base":[24.0684,30.0855,37.6068]},"catchRate":{"growth":0.6614,"stage_base":[24.0684,30.0855,37.6068]}}'::jsonb, 18, 43, 25, 50),
  ('voltglider', '{"hp":{"growth":0.8575,"stage_base":[31.3581,39.1976,48.997]},"attack":{"growth":1.2713,"stage_base":[47.2901,59.1126,73.8907]},"defense":{"growth":0.4416,"stage_base":[13.362,16.7025,20.8781]},"speed":{"growth":1.4888,"stage_base":[28.2526,35.3158,44.1447]},"catchRate":{"growth":0.3974,"stage_base":[13.4334,16.7917,20.9897]}}'::jsonb, 16, 41, 22, 47),
  ('waveshark', '{"hp":{"growth":2.253,"stage_base":[55.5684,69.4605,86.8257]},"attack":{"growth":0.7521,"stage_base":[26.2835,32.8544,41.068]},"defense":{"growth":1.5576,"stage_base":[58.6332,73.2915,91.6144]},"speed":{"growth":0.6922,"stage_base":[15.8036,19.7544,24.6931]},"catchRate":{"growth":0.5479,"stage_base":[17.7956,22.2445,27.8056]}}'::jsonb, 15, 40, 26, 51),
  ('zappuppy', '{"hp":{"growth":0.7562,"stage_base":[24.5504,30.688,38.36]},"attack":{"growth":2.1523,"stage_base":[60.237,75.2962,94.1203]},"defense":{"growth":0.4243,"stage_base":[19.2508,24.0635,30.0794]},"speed":{"growth":0.4682,"stage_base":[14.8717,18.5896,23.237]},"catchRate":{"growth":0.5773,"stage_base":[12.4415,15.5519,19.4398]}}'::jsonb, 10, 28, 10, 28);

-- ── B. Gene aller bestehenden Monster (VOR A, sonst wäre alt = neu) ───────
-- Neues Gen = altes Gen × neuer Art-Wert ÷ aktueller Art-Wert, je Kampf-Stat,
-- für Startwert (stage_base[0]) und Wachstum. Ein zweiter Lauf: Faktor 1.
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
from _reroll r
join public.species_defs s on s.id = r.id
where c.species_id = r.id;

-- Aktuelle HP über dem neuen Maximum werden vom Client geklammert (hp-Getter);
-- K.O.-/Heilzustände bleiben unberührt.

-- ── A. Arten (absolute Werte → idempotent) ────────────────────────────────
update public.species_defs s
set stats = s.stats || r.combat,
    evo_level_1 = r.evo1,
    evo_level_2 = r.evo2
from _reroll r
where s.id = r.id;
drop table if exists _reroll;
end $reroll$;

-- ── C. Pfad Ära I ─────────────────────────────────────────────────────────
-- 1+2: normale Knoten — höchstens Partygrösse − 1 Gegner, Level ≤ 10.
update public.path_nodes p
set enemies = (
  select coalesce(jsonb_agg(
           jsonb_set(t.e, '{level}', to_jsonb(least((t.e->>'level')::int, 10)))
           order by t.i), '[]'::jsonb)
  from jsonb_array_elements(p.enemies) with ordinality as t(e, i)
  where t.i <= greatest(1,
    (1 + (p.node_order >= 5)::int + (p.node_order >= 15)::int
       + (p.node_order >= 20)::int) - 1)
)
where p.node_order between 1 and 19
  and not p.is_boss;

-- 3: Boss Knoten 20 — Lv 12 (Ära-Kappe 10 + 2) plus EIN Begleiter auf Lv 10
-- (2026-11-29b, s. Nachtrag oben). Idempotent: behält Gegner 1 und 2.
update public.path_nodes p
set enemies = jsonb_build_array(
  jsonb_set(p.enemies->0, '{level}', to_jsonb(12)),
  jsonb_set(p.enemies->1, '{level}', to_jsonb(10)))
where p.node_order = 20 and p.is_boss
  and jsonb_array_length(p.enemies) >= 2;

-- Option (statt 3): Boss allein auf Lv 12 — mit den neuen Arten zu leicht
-- (99 %), nur sinnvoll OHNE balance_species_reroll_2026-11-29.sql.
-- update public.path_nodes p set enemies = jsonb_build_array(
--   jsonb_set(p.enemies->0, '{level}', to_jsonb(12)))
-- where p.node_order = 20 and p.is_boss and jsonb_array_length(p.enemies) >= 1;

-- 4: Scout Post schon auf Knoten 2 (zusätzlich zu Knoten 8).
-- Live-Test 2026-11-29: nach dem Tutorial zeigt die Expedition "No expedition
-- slots — build a Scout Post". Basis-Pool ist 0 (User 2026-07-29: der Scout
-- Post ist die GANZE Quelle), der Scout Post kommt aber erst mit Knoten 8 —
-- bis dahin gibt es keine Jagd und kein Sammeln, Fang-Tempo 0/Tag statt 5–8,
-- und ein K.O.-Starter hat keinen Weg zu Fisch. Die User-Regel bleibt, nur der
-- Zeitpunkt rückt vor. (Gebäudekosten/-werte bleiben Sache von balance-tester.)
update public.path_nodes p
set rewards = jsonb_set(p.rewards, '{buildings}',
  coalesce(p.rewards->'buildings', '[]'::jsonb) || '["scout_post"]'::jsonb)
where p.node_order = 2
  and not coalesce(p.rewards->'buildings', '[]'::jsonb) ? 'scout_post';

-- OPTION (statt 1): gleich viele Gegner wie Partyplätze statt Party − 1.
-- Nicht gemessen als Hauptvariante; ändert die User-Regel von 2026-07-24.
-- Dazu im ersten Update `- 1)` durch `)` ersetzen.

-- ── D. Survival-Rekord, Zucht, tote Belohnung ─────────────────────────────
do $$
begin
  if not exists (
    select 1
    from information_schema.columns
    where table_schema = 'public'
      and table_name = 'profiles'
      and column_name = 'survival_best_floor'
  ) then
    alter table public.profiles
      add column survival_best_floor int not null default 0;
  end if;
end $$;

-- ── 2. Zucht-Halbwertspunkt: live 60, entschieden 260 (User 2026-09-28) ────
-- docs/balancing.md §4 kBreedingK: ein Brüter mit Stat 114 kürzte bei K=60
-- schon −66 %, zehn Brüter fast auf 0. Code-Default ist seit 2026-09-28 260
-- (derselbe Brüter −30 %, zehn −81 %); live steht noch 60.
-- Messung (Formel breedingTimeCut = P/(P+K)), Gewöhnliche 16 h + 16 h Brut,
-- Ø-Brüter Ära I (breeding ≈ 50):
--   K=60:  −45 % → Paarung 8,7 h,  Ei 8,7 h   (17 h bis zum Junges)
--   K=260: −16 % → Paarung 13,4 h, Ei 13,4 h  (27 h bis zum Junges)
-- Nur dieser Schlüssel; buildPointsForHalfTime (ebenfalls live abweichend)
-- gehört zum Aufbau und steht auskommentiert in balance_aufbau_kurven_2026-11.sql (c).
-- ÜBERHOLT 2026-12-09 (balance-systems): diese Datei ist LIVE angewendet, und
-- danach hat balance_expedition_2026-11-30.sql breedingK auf 35 000 gesetzt
-- (Code-Default ebenso). Ein zweiter Lauf hätte 35 000 wieder auf 260
-- zurückgedreht — darum auskommentiert.
-- update public.game_config
--    set value = value || '{"breedingK": 260}'::jsonb
--  where key = 'tuning_settlement'
--    and coalesce((value->>'breedingK')::numeric, -1) <> 260;

-- ── 3. Tote Belohnung: Fell gibt es nicht mehr ─────────────────────────────
-- Knoten 5 und 15 vergeben je `pack_fur_10`. Fell ist kein Gut mehr
-- (kGoodsDefs: fish, meat, wine, … — kein fur), es gibt also keinen
-- Paket-Eintrag dafür: das Item landet als unbekannter „pack_fur_10" in der
-- Tasche, lässt sich nicht öffnen und hat keine Senke (§8: nichts ohne
-- Verwendung). Ersetzt durch dieselbe Menge Fisch (Senken: Heilung, Köder,
-- Zucht). Bestehende Fisch-Pakete auf dem Knoten werden addiert.
update public.path_nodes
   set rewards = jsonb_set(
         rewards,
         '{items}',
         ((rewards->'items') - 'pack_fur_10')
           || jsonb_build_object(
                'pack_fish_10',
                coalesce((rewards->'items'->>'pack_fish_10')::int, 0)
                  + (rewards->'items'->>'pack_fur_10')::int))
 where rewards->'items' ? 'pack_fur_10';



commit;

-- ── Kontrolle nachher ─────────────────────────────────────────────────────
-- select id, evo_level_1, evo_level_2, stats->'defense'->'stage_base'->0 def
--   from public.species_defs order by 1;
-- select species_id, stat_base->>'attack', stat_base->>'defense'
--   from public.creatures order by 1 limit 20;
-- select node_order, jsonb_array_length(enemies) n, enemies from public.path_nodes
--   where node_order between 1 and 20 order by 1;
-- select value->'breedingK' from public.game_config where key = 'tuning_settlement';
