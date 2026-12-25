-- Arena (user 2026-12-22): asynchrone Duelle gegen die Verteidigungsteams
-- anderer Spieler ("Geister"), in Saisons.
--
-- Warum: die Live-Duelle (0050ff) brauchen zwei Spieler gleichzeitig online und
-- sind auf Freunde beschraenkt. Die Arena laeuft ohne den Gegner: jeder stellt
-- ein Verteidigungsteam als Schnappschuss ein, andere kaempfen jederzeit
-- dagegen (der Gegner wird von der KI gespielt), der Verteidiger sieht spaeter
-- im Protokoll, wer ihn herausgefordert hat.
--
-- Saison: 28 Tage, ab Montag 2026-12-21 (Saison 0). Die Wertung steht pro
-- (Spieler, Saison); die erste Zeile einer neuen Saison startet bei halbem
-- Abstand zu 1000 (Soft-Reset). Am Saisonende holt man die Belohnung (Gold,
-- nach Liga) einmalig ab.
--
-- Vertrauen: wie bei den Live-Duellen (0050) und beim Gildenboss vertraut der
-- Server dem Ergebnis, das der Client meldet; abgesichert ist nur, was sich
-- billig absichern laesst: Tageslimit, ein Sieg nur innerhalb einer Stunde und
-- nur einmal, die Niederlage wird schon beim Kampfbeginn verbucht (wer
-- abbricht, verliert), nur eigene Zeilen schreibbar.

-- ── Verteidigung ──────────────────────────────────────────────────────
create table if not exists public.arena_defense (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  team       jsonb not null,
  power      integer not null default 0,
  updated_at timestamptz not null default now(),
  check (jsonb_typeof(team) = 'array'
         and jsonb_array_length(team) between 1 and 6)
);
alter table public.arena_defense enable row level security;

drop policy if exists "arena defense read" on public.arena_defense;
create policy "arena defense read" on public.arena_defense
  for select using (auth.role() = 'authenticated');

drop policy if exists "arena defense write own" on public.arena_defense;
create policy "arena defense write own" on public.arena_defense
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- ── Wertung pro Saison ────────────────────────────────────────────────
create table if not exists public.arena_stats (
  user_id    uuid not null references auth.users (id) on delete cascade,
  season     integer not null,
  rating     integer not null default 1000,
  best       integer not null default 1000,
  wins       integer not null default 0,
  losses     integer not null default 0,
  def_wins   integer not null default 0,
  def_losses integer not null default 0,
  claimed    boolean not null default false,
  primary key (user_id, season)
);
alter table public.arena_stats enable row level security;

drop policy if exists "arena stats read" on public.arena_stats;
create policy "arena stats read" on public.arena_stats
  for select using (auth.role() = 'authenticated');
-- Geschrieben wird nur ueber die Funktionen unten (security definer).

-- ── Protokoll ─────────────────────────────────────────────────────────
create table if not exists public.arena_log (
  id           uuid primary key default gen_random_uuid(),
  season       integer not null,
  attacker     uuid not null references auth.users (id) on delete cascade,
  defender     uuid references auth.users (id) on delete cascade, -- null = Wanderer (Bot)
  attacker_won boolean not null default false,
  resolved     boolean not null default false,
  loss_delta   integer not null default 0,  -- was der Angreifer bei Niederlage abgibt
  win_delta    integer not null default 0,  -- was er bei Sieg gewinnt
  seen         boolean not null default false,
  created_at   timestamptz not null default now()
);
create index if not exists arena_log_attacker_idx on public.arena_log (attacker, created_at desc);
create index if not exists arena_log_defender_idx on public.arena_log (defender, created_at desc);
alter table public.arena_log enable row level security;

drop policy if exists "arena log read own" on public.arena_log;
create policy "arena log read own" on public.arena_log
  for select using (auth.uid() in (attacker, defender));

-- ── Saison ────────────────────────────────────────────────────────────
create or replace function public.arena_season()
returns integer language sql stable as $$
  select greatest(0, floor((current_date - date '2026-12-21') / 28.0)::integer)
$$;

create or replace function public.arena_season_end()
returns timestamptz language sql stable as $$
  select ((date '2026-12-21' + (public.arena_season() + 1) * 28)::timestamp)
         at time zone 'UTC'
$$;

-- Die Zeile des Spielers in der laufenden Saison; die erste Zeile erbt
-- die Haelfte des Abstands zu 1000 aus der Vorsaison.
create or replace function public._arena_row(p_user uuid)
returns public.arena_stats language plpgsql security definer set search_path = public as $$
declare s integer := public.arena_season(); r public.arena_stats; prev integer;
begin
  select * into r from public.arena_stats where user_id = p_user and season = s;
  if found then return r; end if;
  select rating into prev from public.arena_stats
   where user_id = p_user and season < s order by season desc limit 1;
  prev := 1000 + round((coalesce(prev, 1000) - 1000) / 2.0);
  insert into public.arena_stats (user_id, season, rating, best)
  values (p_user, s, prev, prev)
  on conflict (user_id, season) do nothing;
  select * into r from public.arena_stats where user_id = p_user and season = s;
  return r;
end $$;

-- ── Verteidigung setzen ───────────────────────────────────────────────
create or replace function public.arena_set_defense(p_team jsonb, p_power integer)
returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'not_signed_in'; end if;
  insert into public.arena_defense (user_id, team, power, updated_at)
  values (auth.uid(), p_team, greatest(coalesce(p_power, 0), 0), now())
  on conflict (user_id) do update
    set team = excluded.team, power = excluded.power, updated_at = now();
  perform public._arena_row(auth.uid());
end $$;

-- ── Status ────────────────────────────────────────────────────────────
-- Eine Zeile: meine Wertung, mein Rang, Versuche heute, ungesehene Angriffe,
-- ob eine Saisonbelohnung wartet.
create or replace function public.arena_status()
returns table (
  season integer, ends_at timestamptz, rating integer, best integer,
  wins integer, losses integer, def_wins integer, def_losses integer,
  rank integer, attempts_left integer, unseen integer,
  reward_ready boolean, has_defense boolean
) language plpgsql security definer set search_path = public as $$
declare r public.arena_stats; used integer;
begin
  r := public._arena_row(auth.uid());
  select count(*) into used from public.arena_log
   where attacker = auth.uid() and created_at >= date_trunc('day', now());
  return query select
    r.season, public.arena_season_end(), r.rating, r.best,
    r.wins, r.losses, r.def_wins, r.def_losses,
    (select count(*)::integer + 1 from public.arena_stats o
      where o.season = r.season and o.rating > r.rating),
    greatest(0, 8 - used),
    (select count(*)::integer from public.arena_log l
      where l.defender = auth.uid() and not l.seen),
    exists (select 1 from public.arena_stats o
             where o.user_id = auth.uid() and o.season < r.season
               and not o.claimed and o.wins + o.losses >= 3),
    exists (select 1 from public.arena_defense d where d.user_id = auth.uid());
end $$;

-- ── Gegner ────────────────────────────────────────────────────────────
-- Bis zu 3 Verteidiger mit aehnlicher Wertung (nicht ich). Fehlen welche,
-- fuellt der Client mit Wanderern auf.
create or replace function public.arena_opponents()
returns table (user_id uuid, name text, rating integer, power integer, team jsonb)
language plpgsql security definer set search_path = public as $$
declare mine integer;
begin
  mine := (public._arena_row(auth.uid())).rating;
  return query
    select d.user_id, coalesce(p.username, 'Player'),
           coalesce(s.rating, 1000), d.power, d.team
      from public.arena_defense d
      left join public.profiles p on p.id = d.user_id
      left join public.arena_stats s
             on s.user_id = d.user_id and s.season = public.arena_season()
     where d.user_id <> auth.uid()
     order by abs(coalesce(s.rating, 1000) - mine) + (random() * 80)
     limit 3;
end $$;

-- ── Kampf ─────────────────────────────────────────────────────────────
-- Beginn: verbraucht einen der 8 Versuche des Tages und verbucht die
-- NIEDERLAGE gleich (wer abbricht, verliert). p_defender null = Wanderer.
create or replace function public.arena_begin(p_defender uuid)
returns table (log_id uuid, win_gain integer, loss_cost integer)
language plpgsql security definer set search_path = public as $$
declare me public.arena_stats; them public.arena_stats; used integer;
        ra integer; rd integer; e numeric; w integer; l integer; id_ uuid;
begin
  if auth.uid() is null then raise exception 'not_signed_in'; end if;
  if p_defender = auth.uid() then raise exception 'self'; end if;
  select count(*) into used from public.arena_log
   where attacker = auth.uid() and created_at >= date_trunc('day', now());
  if used >= 8 then raise exception 'no_attempts'; end if;

  me := public._arena_row(auth.uid());
  ra := me.rating;
  if p_defender is null then
    rd := ra;
  else
    if not exists (select 1 from public.arena_defense where user_id = p_defender) then
      raise exception 'no_defense';
    end if;
    them := public._arena_row(p_defender);
    rd := them.rating;
  end if;
  e := 1 / (1 + power(10::numeric, (rd - ra) / 400.0));
  w := greatest(3, round(24 * (1 - e))::integer);
  l := greatest(3, round(24 * e)::integer);

  insert into public.arena_log (season, attacker, defender, attacker_won, loss_delta, win_delta)
  values (me.season, auth.uid(), p_defender, false, l, w)
  returning id into id_;

  update public.arena_stats
     set rating = greatest(0, rating - l), losses = losses + 1
   where user_id = auth.uid() and season = me.season;
  if p_defender is not null then
    update public.arena_stats
       set rating = rating + round(l / 2.0)::integer, def_wins = def_wins + 1,
           best = greatest(best, rating + round(l / 2.0)::integer)
     where user_id = p_defender and season = me.season;
  end if;
  return query select id_, w, l;
end $$;

-- Ende: nur ein Sieg aendert noch etwas (die Niederlage steht schon).
-- Einmal, innerhalb einer Stunde, nur vom Angreifer.
create or replace function public.arena_report_win(p_log uuid)
returns void language plpgsql security definer set search_path = public as $$
declare g public.arena_log;
begin
  select * into g from public.arena_log where id = p_log for update;
  if not found or g.attacker <> auth.uid() or g.resolved
     or g.created_at < now() - interval '1 hour' then
    return;
  end if;
  update public.arena_log set resolved = true, attacker_won = true where id = p_log;
  update public.arena_stats
     set rating = rating + g.loss_delta + g.win_delta,
         best = greatest(best, rating + g.loss_delta + g.win_delta),
         wins = wins + 1, losses = greatest(0, losses - 1)
   where user_id = g.attacker and season = g.season;
  if g.defender is not null then
    -- die gutgeschriebene Abwehr zuruecknehmen, dafuer die Niederlage buchen
    update public.arena_stats
       set rating = greatest(0, rating - round(g.loss_delta / 2.0)::integer
                                       - round(g.win_delta / 2.0)::integer),
           def_wins = greatest(0, def_wins - 1), def_losses = def_losses + 1
     where user_id = g.defender and season = g.season;
  end if;
end $$;

-- Das Ergebnis ist da, ein Verlust braucht keinen Aufruf mehr.
create or replace function public.arena_report_loss(p_log uuid)
returns void language sql security definer set search_path = public as $$
  update public.arena_log set resolved = true
   where id = p_log and attacker = auth.uid() and not resolved;
$$;

-- ── Protokoll, Rangliste, Belohnung ───────────────────────────────────
create or replace function public.arena_history()
returns table (
  id uuid, attacker_id uuid, defender_id uuid, attacker_name text,
  defender_name text, attacker_won boolean, delta integer,
  seen boolean, created_at timestamptz
) language sql stable security definer set search_path = public as $$
  select l.id, l.attacker, l.defender,
         coalesce(pa.username, 'Player'), coalesce(pd.username, 'Wanderer'),
         l.attacker_won,
         case when l.attacker_won then l.win_delta else -l.loss_delta end,
         l.seen, l.created_at
    from public.arena_log l
    left join public.profiles pa on pa.id = l.attacker
    left join public.profiles pd on pd.id = l.defender
   where auth.uid() in (l.attacker, l.defender)
   order by l.created_at desc limit 30
$$;

create or replace function public.arena_mark_seen()
returns void language sql security definer set search_path = public as $$
  update public.arena_log set seen = true where defender = auth.uid() and not seen;
$$;

create or replace function public.arena_board()
returns table (user_id uuid, name text, rating integer, wins integer, losses integer, rank integer)
language sql stable security definer set search_path = public as $$
  select s.user_id, coalesce(p.username, 'Player'), s.rating,
         s.wins + s.def_wins, s.losses + s.def_losses,
         (row_number() over (order by s.rating desc, s.best desc))::integer
    from public.arena_stats s
    left join public.profiles p on p.id = s.user_id
   where s.season = public.arena_season() and s.wins + s.losses + s.def_wins + s.def_losses > 0
   order by s.rating desc, s.best desc limit 50
$$;

-- Saisonbelohnung: fuer jede vergangene, noch nicht abgeholte Saison mit
-- mindestens 3 Kaempfen. Gold nach Liga der Endwertung (Bronze <1000,
-- Silber 1000-1099, Gold 1100-1199, Platin 1200-1299, Diamant ab 1300);
-- Rang 1 bis 3 der Saison bekommt 500 oben drauf. Liefert die Summe und die
-- beste Liga (0 Bronze .. 4 Diamant), damit der Client sie nennen kann.
create or replace function public.arena_claim()
returns table (gold integer, league integer)
language plpgsql security definer set search_path = public as $$
declare t integer := 0; best integer := -1; r record; lg integer; g integer; rk integer;
begin
  for r in
    select * from public.arena_stats
     where user_id = auth.uid() and season < public.arena_season()
       and not claimed and wins + losses >= 3
     for update
  loop
    lg := case when r.rating >= 1300 then 4 when r.rating >= 1200 then 3
               when r.rating >= 1100 then 2 when r.rating >= 1000 then 1 else 0 end;
    g := (array[100, 200, 350, 500, 800])[lg + 1];
    select count(*)::integer + 1 into rk from public.arena_stats o
     where o.season = r.season and o.rating > r.rating;
    if rk <= 3 then g := g + 500; end if;
    t := t + g;
    best := greatest(best, lg);
    update public.arena_stats set claimed = true
     where user_id = r.user_id and season = r.season;
  end loop;
  -- auch Saisons ohne Anspruch als erledigt markieren, damit nichts haengt
  update public.arena_stats set claimed = true
   where user_id = auth.uid() and season < public.arena_season() and not claimed;
  return query select t, greatest(best, 0);
end $$;

-- Interne Hilfsfunktion: nur die anderen Funktionen (security definer) rufen
-- sie, kein Client soll Wertungszeilen fuer fremde Spieler anlegen koennen.
revoke execute on function public._arena_row(uuid) from public, anon, authenticated;

grant execute on function
  public.arena_season(), public.arena_season_end(),
  public.arena_set_defense(jsonb, integer), public.arena_status(),
  public.arena_opponents(), public.arena_begin(uuid),
  public.arena_report_win(uuid), public.arena_report_loss(uuid),
  public.arena_history(), public.arena_mark_seen(),
  public.arena_board(), public.arena_claim()
to authenticated;
