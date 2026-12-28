-- APPLY_ALL 2026-12-26 - alle noch offenen SQL-Dateien in einer sinnvollen Reihenfolge.
-- Reihenfolge: Migrationen 0075-0094, Art-IDs, Balance nach Datum, Roster, Pyramide, Ära II, Arena.
-- NICHT enthalten: monster_lines_a_2026-12-25.sql (Art der Drachen/Eulen/Griffin/Gorilla ist nicht gebacken).
-- Hinweis: Bereits angewendete Teile bitte auskommentieren; ob alles idempotent ist, ist nicht geprueft.


-- ======================================================================
-- >>> supabase/migrations/0075_guild_tower.sql
-- ======================================================================
-- Guilds, stage 7 (user 2026-12-06): the Guild Tower, guild marks, daily quests.
--
-- WHY: players ran out of things to do after the 20 campaign fights, and every
-- expedition needs walking. The tower is an endless ladder of fights that is
-- paid for with MARKS, a currency that comes from time and from play, not
-- from steps. The guild is the door: no guild, no tower.
--
-- MARKS
--   * one fight costs 1 mark; marks come back 1 per hour up to 12 (the passive
--     part never fills the pot past 12; earned marks may sit above it),
--   * the daily quests and the weekly tower reward pay marks too.
--
-- TOWER
--   * every member climbs their OWN ladder: `floor` is the next floor to
--     fight and never resets, so the content never runs out. The app builds
--     the floor's enemies from the floor number alone (same on every device).
--   * a fight is begun (mark spent, result expected) and ended (won or not).
--     Closing the app mid-fight loses the mark, like the boss attempts.
--   * every 5th floor reached adds 2 points to the guild.
--   * each ISO week counts the floors a member cleared. A finished week pays
--     gold per floor plus marks by tier; collected once.
--
-- DAILY QUESTS (per player, per day, 3 kinds): win battles, help guild mates,
-- climb the tower. Each pays marks the moment its goal is reached.
--
-- Everything is a security-definer function: the tables are not readable by
-- the client directly (row level security on, no policies).

create table if not exists public.guild_marks (
  user_id   uuid primary key references auth.users (id) on delete cascade,
  balance   integer not null default 0,
  synced_at timestamptz not null default now()
);
alter table public.guild_marks enable row level security;

create table if not exists public.guild_tower_state (
  user_id       uuid primary key references auth.users (id) on delete cascade,
  floor         integer not null default 1,       -- the next floor to fight
  best          integer not null default 0,       -- the highest floor cleared
  pending       boolean not null default false,
  pending_floor integer not null default 0
);
alter table public.guild_tower_state enable row level security;

create table if not exists public.guild_tower_weeks (
  user_id uuid not null references auth.users (id) on delete cascade,
  week    date not null,
  floors  integer not null default 0,
  claimed boolean not null default false,
  primary key (user_id, week)
);
alter table public.guild_tower_weeks enable row level security;

create table if not exists public.guild_daily (
  user_id  uuid not null references auth.users (id) on delete cascade,
  day      date not null,
  kind     text not null check (kind in ('wins', 'helps', 'tower')),
  goal     integer not null,
  progress integer not null default 0,
  reward   integer not null,
  paid     boolean not null default false,
  primary key (user_id, day, kind)
);
alter table public.guild_daily enable row level security;

-- ── marks ───────────────────────────────────────────────────

-- Brings the passive income up to date and returns the balance.
create or replace function public._marks_sync(p_user uuid)
returns integer language plpgsql security definer set search_path = public as $$
declare r public.guild_marks; hours integer; cap constant integer := 12;
begin
  insert into public.guild_marks (user_id, balance, synced_at)
    values (p_user, cap, now()) on conflict do nothing;
  select * into r from public.guild_marks where user_id = p_user;
  hours := floor(extract(epoch from (now() - r.synced_at)) / 3600)::integer;
  if hours > 0 then
    update public.guild_marks
       set balance = case when balance >= cap then balance
                          else least(cap, balance + hours) end,
           synced_at = synced_at + make_interval(hours => hours)
     where user_id = p_user
     returning * into r;
    -- A full pot does not bank time: restart the clock.
    if r.balance >= cap then
      update public.guild_marks set synced_at = now() where user_id = p_user;
    end if;
  end if;
  return r.balance;
end $$;

create or replace function public._marks_add(p_user uuid, p_n integer)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform public._marks_sync(p_user);
  update public.guild_marks set balance = balance + greatest(p_n, 0) where user_id = p_user;
end $$;

-- ── daily quests ────────────────────────────────────────────

create or replace function public._guild_daily_ensure(p_user uuid)
returns void language sql security definer set search_path = public as $$
  insert into public.guild_daily (user_id, day, kind, goal, reward) values
    (p_user, current_date, 'wins',  3, 2),
    (p_user, current_date, 'helps', 3, 2),
    (p_user, current_date, 'tower', 5, 3)
  on conflict do nothing
$$;

create or replace function public._guild_daily_add(p_user uuid, p_kind text, p_n integer)
returns void language plpgsql security definer set search_path = public as $$
declare q public.guild_daily;
begin
  perform public._guild_daily_ensure(p_user);
  update public.guild_daily
     set progress = least(goal, progress + greatest(p_n, 0))
   where user_id = p_user and day = current_date and kind = p_kind
   returning * into q;
  if found and q.progress >= q.goal and not q.paid then
    update public.guild_daily set paid = true
     where user_id = p_user and day = current_date and kind = p_kind;
    perform public._marks_add(p_user, q.reward);
  end if;
end $$;

create or replace function public.guild_daily_current()
returns table (kind text, goal integer, progress integer, reward integer, paid boolean)
language plpgsql security definer set search_path = public as $$
begin
  if public.my_guild_id() is null then return; end if;
  perform public._guild_daily_ensure(auth.uid());
  return query
    select q.kind, q.goal, q.progress, q.reward, q.paid
      from public.guild_daily q
     where q.user_id = auth.uid() and q.day = current_date order by q.kind;
end $$;

-- The game reports a won battle ('wins') — the only kind it can report; the
-- tower and the helping are counted by their own functions.
create or replace function public.guild_daily_progress(p_kind text, p_n integer)
returns void language plpgsql security definer set search_path = public as $$
begin
  if public.my_guild_id() is null or p_kind <> 'wins' then return; end if;
  perform public._guild_daily_add(auth.uid(), 'wins', least(coalesce(p_n, 1), 5));
end $$;

-- Helping now also moves MY daily "help" quest.
create or replace function public.guild_give_help(p_request uuid)
returns text language plpgsql security definer set search_path = public as $$
declare q public.guild_help_requests; n integer;
begin
  select * into q from public.guild_help_requests where id = p_request;
  if not found or q.expires_at <= now() then return 'expired'; end if;
  if q.guild_id is distinct from public.my_guild_id() or q.requester_id = auth.uid() then
    raise exception 'not_allowed';
  end if;
  if exists (select 1 from public.guild_helps where request_id = p_request and helper_id = auth.uid()) then
    return 'already';
  end if;
  select count(*) into n from public.guild_helps where request_id = p_request;
  if n >= 10 then return 'capped'; end if;
  insert into public.guild_helps (request_id, helper_id) values (p_request, auth.uid());
  perform public._guild_add_points(q.guild_id, 1);
  perform public._guild_quest_add(q.guild_id, 'helps', 1);
  perform public._guild_daily_add(auth.uid(), 'helps', 1);
  return 'ok';
end $$;

-- ── tower ───────────────────────────────────────────────────

-- Where I stand: the next floor, the best one, this week's floors, my marks and
-- the seconds until the next passive mark (0 when the pot is full).
create or replace function public.guild_tower_state()
returns table (floor integer, best integer, week_floors integer, marks integer, next_mark_secs integer)
language plpgsql security definer set search_path = public as $$
declare s public.guild_tower_state; m integer; wf integer; secs integer; sy timestamptz;
begin
  if public.my_guild_id() is null then return; end if;
  insert into public.guild_tower_state (user_id) values (auth.uid()) on conflict do nothing;
  select * into s from public.guild_tower_state where user_id = auth.uid();
  m := public._marks_sync(auth.uid());
  select coalesce(max(w.floors), 0) into wf from public.guild_tower_weeks w
   where w.user_id = auth.uid() and w.week = date_trunc('week', now())::date;
  select synced_at into sy from public.guild_marks where user_id = auth.uid();
  secs := case when m >= 12 then 0
               else greatest(0, 3600 - extract(epoch from (now() - sy))::integer) end;
  return query select s.floor, s.best, wf, m, secs;
end $$;

-- Starts a fight: spends a mark and expects one result.
create or replace function public.guild_tower_begin()
returns integer language plpgsql security definer set search_path = public as $$
declare s public.guild_tower_state; m integer;
begin
  if public.my_guild_id() is null then raise exception 'no_guild'; end if;
  insert into public.guild_tower_state (user_id) values (auth.uid()) on conflict do nothing;
  m := public._marks_sync(auth.uid());
  if m < 1 then raise exception 'no_marks'; end if;
  update public.guild_marks set balance = balance - 1 where user_id = auth.uid();
  update public.guild_tower_state
     set pending = true, pending_floor = floor
   where user_id = auth.uid()
   returning * into s;
  return s.floor;
end $$;

-- The result of the fight that was begun. A win moves the ladder up.
create or replace function public.guild_tower_end(p_won boolean)
returns integer language plpgsql security definer set search_path = public as $$
declare s public.guild_tower_state; g uuid := public.my_guild_id();
        w date := date_trunc('week', now())::date;
begin
  if g is null then return 0; end if;
  select * into s from public.guild_tower_state where user_id = auth.uid();
  if not found or not s.pending then return coalesce(s.floor, 1); end if;
  if not coalesce(p_won, false) then
    update public.guild_tower_state set pending = false where user_id = auth.uid();
    return s.floor;
  end if;
  update public.guild_tower_state
     set pending = false, floor = pending_floor + 1,
         best = greatest(best, pending_floor)
   where user_id = auth.uid()
   returning * into s;
  insert into public.guild_tower_weeks (user_id, week, floors)
    values (auth.uid(), w, 1)
    on conflict (user_id, week) do update set floors = guild_tower_weeks.floors + 1;
  if (s.floor - 1) % 5 = 0 then
    perform public._guild_add_points(g, 2);
  end if;
  perform public._guild_daily_add(auth.uid(), 'tower', 1);
  return s.floor;
end $$;

-- Collects gold and marks for every finished week that was not paid yet:
-- 15 gold per floor, plus 3 / 6 / 10 marks from 10 / 25 / 50 floors.
create or replace function public.guild_tower_claim()
returns table (gold integer, marks integer)
language plpgsql security definer set search_path = public as $$
declare g_total integer; m_total integer;
begin
  with t as (
    update public.guild_tower_weeks w set claimed = true
     where w.user_id = auth.uid() and w.claimed = false and w.floors > 0
       and w.week < date_trunc('week', now())::date
     returning w.floors)
  select coalesce(sum(floors * 15), 0)::integer,
         coalesce(sum(case when floors >= 50 then 10 when floors >= 25 then 6
                           when floors >= 10 then 3 else 0 end), 0)::integer
    into g_total, m_total from t;
  if m_total > 0 then perform public._marks_add(auth.uid(), m_total); end if;
  return query select g_total, m_total;
end $$;

-- This week's floors for everyone in my guild.
create or replace function public.guild_tower_board()
returns table (user_id uuid, name text, week_floors integer, floor integer)
language sql stable security definer set search_path = public as $$
  select m.user_id, coalesce(p.username, 'Player'),
         coalesce(w.floors, 0), coalesce(s.floor, 1)
    from public.guild_members m
    left join public.profiles p on p.id = m.user_id
    left join public.guild_tower_weeks w
      on w.user_id = m.user_id and w.week = date_trunc('week', now())::date
    left join public.guild_tower_state s on s.user_id = m.user_id
   where m.guild_id = public.my_guild_id() and coalesce(w.floors, 0) > 0
   order by coalesce(w.floors, 0) desc limit 50
$$;

grant execute on function
  public.guild_daily_current(), public.guild_daily_progress(text, integer),
  public.guild_give_help(uuid), public.guild_tower_state(),
  public.guild_tower_begin(), public.guild_tower_end(boolean),
  public.guild_tower_claim(), public.guild_tower_board()
to authenticated;



-- ======================================================================
-- >>> supabase/migrations/0076_analytics_and_account_delete.sql
-- ======================================================================
-- Analytics events + account deletion (store requirement).
--
-- analytics_events: append-only funnel log written by the app
-- (lib/core/analytics/game_analytics.dart). Players may insert their OWN rows
-- and nothing else; nobody reads them through the client.
create table if not exists public.analytics_events (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  name       text not null check (char_length(name) <= 48),
  props      jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists analytics_events_name_time on public.analytics_events (name, created_at);
alter table public.analytics_events enable row level security;
drop policy if exists analytics_insert_own on public.analytics_events;
create policy analytics_insert_own on public.analytics_events
  for insert to authenticated with check (user_id = auth.uid());

-- delete_my_account(): removes the caller's auth user; every player table
-- references auth.users with ON DELETE CASCADE, so all their data goes too.
create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = public, auth
as $$
begin
  if auth.uid() is null then
    raise exception 'not signed in';
  end if;
  delete from auth.users where id = auth.uid();
end;
$$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;



-- ======================================================================
-- >>> supabase/migrations/0077_guild_help.sql
-- ======================================================================
-- Guilds, stage 3 (user 2026-11-13): help tips.
--
-- A member asks the guild for help with a running timer (a building under
-- construction, an egg being bred or hatched, a monster in the Healing Hut).
-- Each guild mate can help ONCE per request; every help cuts a percentage off
-- the REMAINING time (no minimum — percent only).
--
-- The helper never touches the owner's rows. A help is its own row; the
-- owner's game collects the new ones (guild_take_helps) and shortens its own
-- timer, so the owner's client can never overwrite a help with stale data.
--
-- No table here has a read/write policy on purpose: with RLS on and no policy
-- nothing can be read or written directly — every access goes through the
-- functions below, which check guild membership.

create table if not exists public.guild_help_requests (
  id           uuid primary key default gen_random_uuid(),
  guild_id     uuid not null references public.guilds (id) on delete cascade,
  requester_id uuid not null references auth.users (id) on delete cascade,
  kind         text not null check (kind in ('build', 'breed', 'heal')),
  target_id    text not null,                       -- building / breeding job / creature id
  label        text not null default '' check (char_length(label) <= 60),
  expires_at   timestamptz not null,                -- when the timer would end anyway
  created_at   timestamptz not null default now(),
  unique (requester_id, kind, target_id)
);
create index if not exists guild_help_requests_guild_idx
  on public.guild_help_requests (guild_id, expires_at);

create table if not exists public.guild_helps (
  request_id uuid not null references public.guild_help_requests (id) on delete cascade,
  helper_id  uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  applied_at timestamptz,                            -- set when the owner's game took it
  primary key (request_id, helper_id)
);

alter table public.guild_help_requests enable row level security;
alter table public.guild_helps enable row level security;

-- Ask for help. Asking again for the same target starts a fresh request.
create or replace function public.guild_request_help(
  p_kind text, p_target text, p_label text, p_expires timestamptz
) returns uuid language plpgsql security definer set search_path = public as $$
declare g uuid := public.my_guild_id(); r uuid;
begin
  if g is null then raise exception 'not_in_guild'; end if;
  if p_expires <= now() then raise exception 'already_done'; end if;
  delete from public.guild_help_requests
   where requester_id = auth.uid() and kind = p_kind and target_id = p_target;
  insert into public.guild_help_requests (guild_id, requester_id, kind, target_id, label, expires_at)
    values (g, auth.uid(), p_kind, p_target, left(coalesce(p_label, ''), 60), p_expires)
    returning id into r;
  return r;
end $$;

-- Help one request. Returns 'ok', 'already', 'capped' (10 helps is the most a
-- request takes) or 'expired'. A help is worth a guild point.
create or replace function public.guild_give_help(p_request uuid)
returns text language plpgsql security definer set search_path = public as $$
declare q public.guild_help_requests; n integer;
begin
  select * into q from public.guild_help_requests where id = p_request;
  if not found or q.expires_at <= now() then return 'expired'; end if;
  if q.guild_id is distinct from public.my_guild_id() or q.requester_id = auth.uid() then
    raise exception 'not_allowed';
  end if;
  if exists (select 1 from public.guild_helps where request_id = p_request and helper_id = auth.uid()) then
    return 'already';
  end if;
  select count(*) into n from public.guild_helps where request_id = p_request;
  if n >= 10 then return 'capped'; end if;
  insert into public.guild_helps (request_id, helper_id) values (p_request, auth.uid());
  update public.guilds set points = points + 1 where id = q.guild_id;
  return 'ok';
end $$;

-- What my guild mates are waiting on: not mine, not expired, not full, and not
-- yet helped by me.
create or replace function public.guild_open_requests()
returns table (
  id uuid, requester_id uuid, requester_name text, kind text, label text,
  helps integer, expires_at timestamptz
) language sql stable security definer set search_path = public as $$
  select q.id, q.requester_id, coalesce(p.username, 'Player'), q.kind, q.label,
         (select count(*)::integer from public.guild_helps h where h.request_id = q.id),
         q.expires_at
    from public.guild_help_requests q
    left join public.profiles p on p.id = q.requester_id
   where q.guild_id = public.my_guild_id()
     and q.requester_id <> auth.uid()
     and q.expires_at > now()
     and (select count(*) from public.guild_helps h where h.request_id = q.id) < 10
     and not exists (select 1 from public.guild_helps h
                      where h.request_id = q.id and h.helper_id = auth.uid())
   order by q.created_at
$$;

-- My own live requests and how many helps each has so far.
create or replace function public.guild_my_requests()
returns table (kind text, target_id text, helps integer)
language sql stable security definer set search_path = public as $$
  select q.kind, q.target_id,
         (select count(*)::integer from public.guild_helps h where h.request_id = q.id)
    from public.guild_help_requests q
   where q.requester_id = auth.uid() and q.expires_at > now()
$$;

-- The owner's game collects helps it has not applied yet. Returns one row per
-- target with how many new helps there are, and marks them taken.
create or replace function public.guild_take_helps()
returns table (kind text, target_id text, n integer)
language sql security definer set search_path = public as $$
  with taken as (
    update public.guild_helps h
       set applied_at = now()
      from public.guild_help_requests q
     where h.request_id = q.id and q.requester_id = auth.uid() and h.applied_at is null
    returning q.kind as k, q.target_id as t
  )
  select k, t, count(*)::integer from taken group by k, t
$$;

grant execute on function
  public.guild_request_help(text, text, text, timestamptz),
  public.guild_give_help(uuid), public.guild_open_requests(),
  public.guild_my_requests(), public.guild_take_helps()
to authenticated;



-- ======================================================================
-- >>> supabase/migrations/0078_trading_post_6x6.sql
-- ======================================================================
-- Trade Center rebuilt as a walled market compound (2026-12-13): 4 x 3 -> 6 x 6.
-- Entrance: the arched passage in the west; the courtyard is walkable for monsters.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 6, grid_h = 6
 where id = 'trading_post';



-- ======================================================================
-- >>> supabase/migrations/0079_remove_large_era1_camps.sql
-- ======================================================================
-- Era I has ONE camp per raw (user 2026-12-14): the Large Wood Camp and the
-- Large Stone Camp are deleted. A placed one becomes the small camp (it keeps
-- its top-left corner; the small footprint 3 x 3 fits inside the old one).
-- Idempotent: a second run touches nothing.
begin;

do $$
declare
  col record;
  m   record;
begin
  for m in
    select * from (values
      ('large_wood_camp',  'small_wood_camp'),
      ('large_stone_camp', 'small_quarry'),
      ('large_quarry',     'small_quarry')
    ) as t(old_id, new_id)
  loop
    for col in
      select c.table_name, c.column_name
        from information_schema.columns c
        join information_schema.tables tb
          on tb.table_schema = c.table_schema
         and tb.table_name   = c.table_name
       where c.table_schema = 'public'
         and tb.table_type  = 'BASE TABLE'
         and c.data_type in ('text', 'character varying')
         and c.column_name in ('building_type_id', 'building_id', 'target_id')
         and c.table_name <> 'building_defs'
    loop
      execute format(
        'update public.%I set %I = %L where %I = %L',
        col.table_name, col.column_name, m.new_id, col.column_name, m.old_id);
    end loop;

    delete from public.building_defs where id = m.old_id;
  end loop;
end $$;

commit;



-- ======================================================================
-- >>> supabase/migrations/0080_wood_camp_4x4.sql
-- ======================================================================
-- The Wood Camp (Holzfäller) rebuilt as a walled sawmill yard (2026-12-14): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'small_wood_camp';



-- ======================================================================
-- >>> supabase/migrations/0081_hatchery_6x5.sql
-- ======================================================================
-- The Hatchery rebuilt as two half-timbered houses with a gallery, a glasshouse and a big yard (2026-12-15): 4 x 3 -> 6 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 6, grid_h = 5
 where id = 'hatchery';



-- ======================================================================
-- >>> supabase/migrations/0082_stone_camp_4x4.sql
-- ======================================================================
-- The Stone Camp (Steinmetz) rebuilt as a stonemason yard (2026-12-14): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'small_quarry';



-- ======================================================================
-- >>> supabase/migrations/0083_builders_hall_name.sql
-- ======================================================================
-- The Builder Camp is now the Builders Hall (2026-12-16): new name, rebuilt as a hall with a
-- crane tower and a thatched plan shed. Same id (builder_camp) and the same 5 x 5 footprint.
update public.building_defs
   set name = 'Builders Hall'
 where id = 'builder_camp';



-- ======================================================================
-- >>> supabase/migrations/0084_breeding_farm_5x5.sql
-- ======================================================================
-- The Breeding Hut rebuilt as the Breeding Farm (2026-12-16): a half-timbered farmhouse with an egg stall, a fountain and a fenced yard. 4 x 4 -> 5 x 5, new name.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set name = 'Breeding Farm', grid_w = 5, grid_h = 5
 where id = 'breeding_hut';



-- ======================================================================
-- >>> supabase/migrations/0085_fish_shop_4x4.sql
-- ======================================================================
-- The Fisher's Hut (fish_shop) rebuilt as a 4 x 4 dock house (2026-12-17): 3 x 3 -> 4 x 4.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 4
 where id = 'fish_shop';



-- ======================================================================
-- >>> supabase/migrations/0086_storehouse_5x5.sql
-- ======================================================================
-- The Storehouse rebuilt as a 5 x 5 warehouse compound (2026-12-17): 4 x 3 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'storehouse';



-- ======================================================================
-- >>> supabase/migrations/0087_gold_vault_4x5.sql
-- ======================================================================
-- The Gold Vault rebuilt as a 4 x 5 walled treasury (2026-12-17): 4 x 4 -> 4 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 4, grid_h = 5
 where id = 'gold_vault';



-- ======================================================================
-- >>> supabase/migrations/0088_guild_hall_5x5.sql
-- ======================================================================
-- The Guild Hall rebuilt as a 5 x 5 half-timbered L-hall round a court (2026-12-20): 4 x 4 -> 5 x 5.
-- A placed one keeps its top-left corner and grows to the south-east.
update public.building_defs
   set grid_w = 5, grid_h = 5
 where id = 'guild_hall';



-- ======================================================================
-- >>> supabase/migrations/0089_large_house_3x3.sql
-- ======================================================================
-- The Large House rebuilt as a 3 x 3 townhouse with a stair tower and a fenced
-- garden (2026-12-20): 2 x 5 -> 3 x 3 (9 cells instead of 10). A placed one keeps
-- its top-left corner.
update public.building_defs
   set grid_w = 3, grid_h = 3
 where id = 'large_house';



-- ======================================================================
-- >>> supabase/migrations/0090_builders_hall_5x7.sql
-- ======================================================================
-- The Builders Hall rebuilt 1:1 after the picture (2026-12-16/20): hall with crane
-- tower, plan shed and barn yard, 5 x 5 -> 5 x 7 (35 cells instead of 25). A placed
-- one keeps its top-left corner.
update public.building_defs
   set grid_w = 5, grid_h = 7
 where id = 'builder_camp';



-- ======================================================================
-- >>> supabase/migrations/0091_remove_thinker_circle.sql
-- ======================================================================
-- The Thinker Circle is gone (user 2026-12-20). Its job - the Workshop, the
-- only door to Crafting - stays, under the new id `workshop`: same numbers,
-- no picture (the Thinker Circle's model is deleted; a new Workshop model is
-- still to be made). A placed one keeps its place, level and workers.
-- Idempotent: a second run touches nothing.
begin;

do $$
declare
  col record;
begin
  if exists (select 1 from public.building_defs where id = 'thinker_circle') then
    -- 1. the definition row, copied under the new id
    create temp table _ws on commit drop as
      select * from public.building_defs where id = 'thinker_circle';
    update _ws set id = 'workshop';
    delete from public.building_defs where id = 'workshop';
    insert into public.building_defs select * from _ws;

    -- 2. every table that names a building
    for col in
      select c.table_name, c.column_name
        from information_schema.columns c
        join information_schema.tables tb
          on tb.table_schema = c.table_schema
         and tb.table_name   = c.table_name
       where c.table_schema = 'public'
         and tb.table_type  = 'BASE TABLE'
         and c.data_type in ('text', 'character varying')
         and c.column_name in ('building_type_id', 'building_id', 'target_id')
         and c.table_name <> 'building_defs'
    loop
      execute format(
        'update public.%I set %I = %L where %I = %L',
        col.table_name, col.column_name, 'workshop', col.column_name,
        'thinker_circle');
    end loop;

    -- 3. the path nodes that unlock it
    update public.path_nodes
       set rewards = replace(rewards::text, '"thinker_circle"', '"workshop"')::jsonb
     where rewards::text like '%"thinker_circle"%';

    delete from public.building_defs where id = 'thinker_circle';
  end if;
end $$;

commit;



-- ======================================================================
-- >>> supabase/migrations/0092_building_plot_6x6.sql
-- ======================================================================
-- Building Plot becomes 6x6 (user 2026-12-21: most buildings are 5-7 cells a
-- side). The map is now 360x216 cells = 60x36 whole plots (tool/map_shape.py),
-- the start plot sits at (18,12). Existing settlements are NOT moved by this:
-- their buildings stand on the old 200x120 lattice, see the map migration note.
update public.building_defs
   set grid_w = 6, grid_h = 6
 where id = 'building_plot';



-- ======================================================================
-- >>> supabase/migrations/0093_arena.sql
-- ======================================================================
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



-- ======================================================================
-- >>> supabase/migrations/0094_training_grounds_5x7.sql
-- ======================================================================
-- The Training Grounds rebuilt 1:1 after the picture (2026-12-22): L-shaped half-timbered
-- hall with a round tower and a walled drill yard, 3 x 3 -> 5 x 7 (35 cells instead of 9).
-- A placed one keeps its top-left corner.
update public.building_defs
   set grid_w = 5, grid_h = 7
 where id = 'training_grounds';



-- ======================================================================
-- >>> supabase/frostpup_otter_art.sql
-- ======================================================================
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



-- ======================================================================
-- >>> supabase/fire_starter_tiger_infernoclaw.sql
-- ======================================================================
-- Der Feuer-Tiger ist der Feuer-Starter: er sitzt auf der Art-ID 'infernoclaw' (episch, Feuer = Starter-Regel).
-- Der Phoenix bekommt 'blazeling' zurück. IDs bleiben, Besitz/Fähigkeiten/Bild-URLs laufen weiter.
-- Ersetzt supabase/tiger_fire_starter.sql (die den Tiger fälschlich auf 'blazeling' gelegt hat).
update public.species_defs
set name = 'Emberkit',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Emberkit"'), '{1,name}', '"Flameprowl"'), '{2,name}', '"Infernotiger"')
where id = 'infernoclaw';

update public.species_defs
set name = 'Cinderchick',
    stages = jsonb_set(jsonb_set(jsonb_set(stages::jsonb,
      '{0,name}', '"Cinderchick"'), '{1,name}', '"Flamewing"'), '{2,name}', '"Solarphoenix"')
where id = 'blazeling';



-- ======================================================================
-- >>> supabase/balance_systeme_gesamt_2026-12-09.sql
-- ======================================================================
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



-- ======================================================================
-- >>> supabase/balance_pfad_haerter_2026-12-12.sql
-- ======================================================================
-- Pfad Ära I, härtere Kurve (User 2026-12-12: "ab Kampf 4 kein Durchmarsch, Boss herausfordernd").
-- Ersetzt die Gegnerlisten der Knoten 3–20 aus balance_systeme_gesamt_2026-12-09.sql.
-- Messung (Probe campaign, 120 Läufe, alle 3 Starter, Erstversuch):
--   Pfad-only: Knoten 3–4 ~70 %, 5–6 24–35 %, 7–15 31–67 %, 16–19 9–22 %, Boss 7 %
--   Nebenaktivität (+2 Lv, volle Party): 3–4 ~90 %, 5–6 39–47 %, 10–15 35–87 %, 16–19 44–75 %, Boss 40 %
-- Knoten 1–2 sind Tutorial (Stat-Faktor im Code), hier nicht angefasst.
update public.path_nodes set enemies = '[{"level":6,"speciesId":"pebblet"}]'::jsonb where node_order = 3 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"zappuppy"}]'::jsonb where node_order = 4 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"snowmote"}]'::jsonb where node_order = 5 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"vineguard"},{"level":5,"speciesId":"shadowmouse"}]'::jsonb where node_order = 6 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"prismalynx"},{"level":7,"speciesId":"droplet"}]'::jsonb where node_order = 7 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"waveshark"},{"level":10,"speciesId":"sparkit"}]'::jsonb where node_order = 8 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"waveshark"},{"level":11,"speciesId":"emberkit"}]'::jsonb where node_order = 9 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"vineguard"},{"level":8,"speciesId":"frostpup"}]'::jsonb where node_order = 10 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":10,"speciesId":"umbros"}]'::jsonb where node_order = 11 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"tidewhisker"},{"level":12,"speciesId":"cragmole"}]'::jsonb where node_order = 12 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"permafrost"},{"level":11,"speciesId":"mossgator"}]'::jsonb where node_order = 13 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"thunderwake"},{"level":11,"speciesId":"thornwood"}]'::jsonb where node_order = 14 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"infernoclaw"},{"level":11,"speciesId":"voltglider"}]'::jsonb where node_order = 15 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":11,"speciesId":"tidelord"},{"level":10,"speciesId":"glacielle"}]'::jsonb where node_order = 16 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"tidelord"},{"level":11,"speciesId":"nightblade"},{"level":10,"speciesId":"blazeling"}]'::jsonb where node_order = 17 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"prismalynx"},{"level":12,"speciesId":"permafrost"},{"level":10,"speciesId":"cinderhawk"}]'::jsonb where node_order = 18 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"thunderwake"},{"level":11,"speciesId":"glimmergnaw"},{"level":11,"speciesId":"tidewhisker"}]'::jsonb where node_order = 19 and not is_boss;
update public.path_nodes set enemies = '[{"level":16,"speciesId":"solarion"},{"level":13,"speciesId":"vineguard"}]'::jsonb where node_order = 20 and is_boss;



-- ======================================================================
-- >>> supabase/balance_gold_2026-12-16.sql
-- ======================================================================
-- Gold balance 2026-12-16 (balance-tester). NOT APPLIED — run it by hand.
-- Why and the measurements: docs/balancing.md §9b,
-- raw data docs/qa/balance/2026-12-16-gold/.
--
-- Three independent parts; each can be run on its own.

-- ── 1. Survival record gold 15 → 3 per floor ─────────────────────────────
-- The gold cap is the Castle's 2 000 (not 100), so nothing trims record gold,
-- and Survival takes 6 monsters whatever the campaign party is: an Era-I
-- 6 x Lv 10 team's first run paid 3 150 gold (engine probe), more than every
-- other Era-I source together. 3 → 630 for that run.
-- The code default is 3 as well; this row only makes it live without a deploy.
-- Undo: the same statement with 15.
update public.game_config
set value = jsonb_set(value, '{survivalGoldPerFloor}', '3'::jsonb, true)
where key = 'tuning_campaign';

-- ── 2. Guild boss payout: at most 300 counted points per member and week ──
-- Bug: 3 attempts PER DAY at up to 100 points each, 2 gold per point, but the
-- bar is only 300 points per member (at least 3 000). In a full guild the boss
-- falls after ~300 points a member (≈ 900 gold a week); in a guild of one it
-- never falls and every attempt keeps paying — measured ~3 300 gold a week
-- with an Era-I team of 6, four times a full guild and ~15 x the daily target.
-- Now: the first 300 points of a member's week count, 1 gold each, +150 when
-- the boss fell (≤ 450 gold a week, whatever the guild's size). The damage on
-- the shared bar itself is unchanged. Undo: the function from
-- migrations/0074_guild_boss_ranking.sql.
create or replace function public.guild_boss_claim()
returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  with t as (
    update public.guild_boss_members m set claimed = true
      from public.guild_bosses b
     where m.guild_id = b.guild_id and m.week = b.week and m.user_id = auth.uid()
       and m.claimed = false and m.damage > 0
       and (b.defeated_at is not null or m.week < date_trunc('week', now())::date)
     returning least(m.damage, 300) * 1
               + case when b.defeated_at is not null then 150 else 0 end as gold)
  select coalesce(sum(gold), 0)::integer into total from t;
  return total;
end $$;

grant execute on function public.guild_boss_claim() to authenticated;

-- ── 3. Boss node 20 pays its gold again ──────────────────────────────────
-- The code's reward curve (nodePackRewards) gives the region boss
-- 60 x 1.8^(region-1) gold, packed as one pack_gold_50; the live node lost it
-- when its rewards were rewritten. Adds the pack, leaves every other reward.
update public.path_nodes
set rewards = jsonb_set(
  coalesce(rewards, '{}'::jsonb),
  '{items}',
  coalesce(rewards -> 'items', '{}'::jsonb) || '{"pack_gold_50": 1}'::jsonb,
  true
)
where id = 'node_20';

-- ── 4. Gold Vault matters, Trade Center to era II (user 2026-12-16) ───────
-- Castle gold room 2 000 -> 400 (still x1.25/level); Gold Vault 100 -> 2 000
-- per vault (x1.25/level, was x1.15) and up to 2 vaults. Saving is now what the
-- Vault is for: the Castle alone fills in ~2 days of income.
-- Undo: castle 2000 / vault 100 and levelFactor 1.15 / max_count 1.
update public.building_defs
set effects = (
  select jsonb_agg(
    case when e->>'type' = 'storage' and e->>'key' = 'gold'
         then jsonb_set(e, '{value}', '400'::jsonb) else e end)
  from jsonb_array_elements(effects) e)
where id = 'castle';

update public.building_defs
set max_count = 2,
    effects = (
  select jsonb_agg(
    case when e->>'type' = 'storage' and e->>'key' = 'gold'
         then jsonb_set(jsonb_set(e, '{value}', '2000'::jsonb), '{levelFactor}', '1.25'::jsonb)
         else e end)
  from jsonb_array_elements(effects) e)
where id = 'gold_vault';

-- Trade Center: era II onward only (era I has no market). Also drop it from
-- any era-I path node so it cannot unlock early.
update public.building_defs
set era_ids = '["era_2","era_3","era_4","era_5","era_6","era_7","era_8"]'::jsonb
where id = 'trading_post';

update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
      coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                where b <> '"trading_post"'::jsonb), '[]'::jsonb))
where rewards ? 'buildings' and rewards->'buildings' @> '"trading_post"'::jsonb;



-- ======================================================================
-- >>> supabase/balance_aera1_2026-12-16.sql
-- ======================================================================
-- Ära I mit allen drei Startern (balance-tester 2026-12-16, docs/balancing.md §13).
-- NICHT automatisch angewendet — bitte selbst im SQL-Editor ausführen.
-- Reihenfolge: nach balance_pfad_haerter_2026-12-12.sql (ersetzt dessen Gegnerlisten 3–19).
-- Hinweis: era1_building_level_10_2026-12.sql ist live offenbar schon angewendet
-- (building_defs zeigen Kappe 10, Dump 2026-12-16); es muss nicht erneut laufen.

-- ── 1. Aufbau-Dials (tuning_settlement) ─────────────────────────────────────
--   baseBuildSlots      1   → 2     "mehrere Dinge parallel" ab Minute 1
--   buildingCostGrowth  1.5 → 1.35  L10 ≈ 15× statt 38× der L1-Kosten
--   buildingTimeGrowth  2.0 → 1.8   L10 eines 6-min-Gebäudes ≈ 11 h statt 26 h
--   (baseQueueSlots bleibt 1: mit 2 füllt ein aktiver Spieler alle 19 Gebäude
--    schon an Tag 6 auf L5 — kein langer Schwanz mehr.)
-- Die Bauzeit-Kappen L1 60 s / L2 4 min und die neue Ziel-Leiter sind Code
-- (kein DB-Wert), sie kommen mit dem App-Update.
update public.game_config
   set value = value || '{
         "baseBuildSlots": 2,
         "buildingCostGrowth": 1.35,
         "buildingTimeGrowth": 1.8
       }'::jsonb
 where key = 'tuning_settlement';

-- ── 2. Pfad Ära I, typ-ausgewogen (Knoten 3–20) ─────────────────────────────
-- Gewählt aus Gewinnkurven pro Starter (curves2.json, 100 Kämpfe je Punkt,
-- echte CombatEngine, Live-Arten): bis Knoten 4 leicht für alle drei Starter,
-- ab Knoten 5 liegt das Level mit 50 % Sieg (L50) über dem Pfad-only-Level,
-- Knoten 16–19 bei Teamlevel 10 ~62–86 %, Boss (vorher solarion 16 + vineguard 13)
-- jetzt solarion 15 + vineguard 12: bei Lv 10 Feuer 44 / Wasser 72 / Pflanze 43 %. Der alte Pfad war je Starter
-- schief (Feuer: Knoten 5 trivial, Wasser: Knoten 4/5 fast unschaffbar,
-- Pflanze: Knoten 8/14 Durchmarsch).
update public.path_nodes set enemies = '[{"level":4,"speciesId":"sparkit"}]'::jsonb where node_order = 3 and not is_boss;
update public.path_nodes set enemies = '[{"level":5,"speciesId":"sparkit"}]'::jsonb where node_order = 4 and not is_boss;
update public.path_nodes set enemies = '[{"level":6,"speciesId":"cragmole"},{"level":5,"speciesId":"shadowmouse"}]'::jsonb where node_order = 5 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"emberkit"},{"level":8,"speciesId":"mossgator"}]'::jsonb where node_order = 6 and not is_boss;
update public.path_nodes set enemies = '[{"level":9,"speciesId":"glimmergnaw"},{"level":8,"speciesId":"umbros"}]'::jsonb where node_order = 7 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"prismalynx"},{"level":9,"speciesId":"umbros"}]'::jsonb where node_order = 8 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"blazeling"},{"level":10,"speciesId":"sprout"}]'::jsonb where node_order = 9 and not is_boss;
update public.path_nodes set enemies = '[{"level":10,"speciesId":"cinderhawk"},{"level":9,"speciesId":"mossgator"}]'::jsonb where node_order = 10 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"prismalynx"},{"level":10,"speciesId":"nightblade"}]'::jsonb where node_order = 11 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"voltglider"},{"level":12,"speciesId":"glacielle"}]'::jsonb where node_order = 12 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"cragmole"},{"level":12,"speciesId":"nightblade"}]'::jsonb where node_order = 13 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"glimmergnaw"},{"level":11,"speciesId":"umbros"}]'::jsonb where node_order = 14 and not is_boss;
update public.path_nodes set enemies = '[{"level":13,"speciesId":"cinderhawk"},{"level":12,"speciesId":"mossgator"}]'::jsonb where node_order = 15 and not is_boss;
update public.path_nodes set enemies = '[{"level":12,"speciesId":"cragmole"},{"level":12,"speciesId":"nightblade"},{"level":11,"speciesId":"glacielle"}]'::jsonb where node_order = 16 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"thunderwake"},{"level":11,"speciesId":"permafrost"},{"level":10,"speciesId":"cragmole"}]'::jsonb where node_order = 17 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"monolith"},{"level":11,"speciesId":"umbros"},{"level":10,"speciesId":"permafrost"}]'::jsonb where node_order = 18 and not is_boss;
update public.path_nodes set enemies = '[{"level":11,"speciesId":"cinderhawk"},{"level":11,"speciesId":"tidelord"},{"level":10,"speciesId":"mossgator"}]'::jsonb where node_order = 19 and not is_boss;
update public.path_nodes set enemies = '[{"level":15,"speciesId":"solarion"},{"level":12,"speciesId":"vineguard"}]'::jsonb where node_order = 20 and is_boss;

-- ── 3. Tote Pfad-Belohnungen ────────────────────────────────────────────────
-- Knoten 6 gibt large_wood_camp, Knoten 7 large_quarry aus — beide Gebäude gibt
-- es nicht mehr (Sägewerk/Steinmetz ersetzen sie). Nur diese Ids werden entfernt.
update public.path_nodes
   set rewards = jsonb_set(
         rewards, '{buildings}',
         coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                    where b #>> '{}' not in ('large_wood_camp', 'large_quarry')), '[]'::jsonb))
 where node_order in (6, 7) and rewards ? 'buildings';



-- ======================================================================
-- >>> supabase/era2_moves_2026-12-20.sql
-- ======================================================================
-- 2026-12-20 (User): Butcher Shop + Combat School gehoeren in Aera II,
-- die Clay Refinery (refinery_e2) wird geloescht.
-- Danach keine Pfad-Knoten-Belohnung mehr fuer diese drei Gebaeude.
update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('butcher_shop', 'combat_school', 'refinery_e2')))
 where rewards->'buildings' ?| array['butcher_shop', 'combat_school', 'refinery_e2'];

update public.building_defs set era_ids = '["era_2"]'::jsonb
 where id in ('butcher_shop', 'combat_school');

delete from public.building_defs where id = 'refinery_e2';

-- Ära III und weiter sind geloescht; Ära II liegt in der Reserve (Code:
-- kReservedEras, Gebaeude bleiben definiert, sind aber nicht baubar).
delete from public.building_defs
 where era_ids ?| array['era_3','era_4','era_5','era_6','era_7','era_8'];



-- ======================================================================
-- >>> supabase/caravanserai_into_trade_center_2026-12-20.sql
-- ======================================================================
-- ═══════════════════════════════════════════════════════════════════════════
-- Karawanserei -> Handelsposten (Trade Center)  ·  User 2026-12-20
--
-- "Karawanserei in den Handelsposten übernehmen, ein Gebäude, in welchem ich
--  handle und die Waren aussende. Karawanserei löschen. Wir sprechen nicht von
--  Karawanen, sondern von Transporten."
--
-- Im Supabase SQL-Editor als EIN Skript ausführen, danach App neu laden.
-- Idempotent: ein zweiter Lauf ändert nichts.
--
-- Was passiert:
--   1. Die Transport-Effekte der Karawanserei (Arbeitsplatz `caravan` und
--      `caravanSlots`) wandern mit ihren LIVE-Werten auf `trading_post`.
--      Die Effekt-Schlüssel behalten ihre alten Namen (caravan/caravanSlots) —
--      nur die Anzeige heisst jetzt „Transport".
--   2. Platzierte Karawansereien werden gelöscht (Spieler bauen ggf. den
--      Handelsposten, der schon Ära II ist).
--   3. Die Def und alle Pfad-Belohnungen, die sie freischalten, fallen weg.
--
-- Code-Default: building_effects.dart ('trading_post'), Def entfernt aus
-- building_definitions.dart.
-- ═══════════════════════════════════════════════════════════════════════════

begin;

-- 1. Effekte anhängen, aber nur einmal.
update public.building_defs t
set effects = t.effects || coalesce((
      select jsonb_agg(e)
      from public.building_defs c, jsonb_array_elements(c.effects) e
      where c.id = 'caravanserai'
        and e->>'type' in ('workshop', 'caravanSlots')
    ), '[]'::jsonb)
where t.id = 'trading_post'
  and exists (select 1 from public.building_defs where id = 'caravanserai')
  and not t.effects @> '[{"type":"caravanSlots"}]'::jsonb;

-- 2. Platzierte Karawansereien entfernen.
delete from public.placed_buildings where building_type_id = 'caravanserai';

-- 3. Aus Pfad-Belohnungen streichen, dann die Def selbst löschen.
update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
      coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
                where b <> '"caravanserai"'::jsonb), '[]'::jsonb))
where rewards ? 'buildings' and rewards->'buildings' @> '"caravanserai"'::jsonb;

delete from public.building_defs where id = 'caravanserai';

commit;

-- Kontrolle: Handelsposten hat jetzt Handel + Transport; Karawanserei weg.
select id, jsonb_array_length(effects) as effekte
from public.building_defs
where id in ('trading_post', 'caravanserai');



-- ======================================================================
-- >>> supabase/scout_post_slots_2026-12-22.sql
-- ======================================================================
-- Scout Post: Slots über Stufe 1-80 verteilt (User 2026-12-22).
--   Expeditions-Slots je Post: 2 auf Stufe 1, +1 auf 4/20/40/60 -> max. 6
--   Monster-Plätze: 1 auf Stufe 1, +1 auf 19 Stufen -> max. 20
-- Code-Default steht in building_effects.dart, die DB-Zeile gewinnt aber.
update public.building_defs b
   set effects = (
         select jsonb_agg(
                  case
                    when e->>'type' = 'expeditionSlots'
                      then jsonb_set(e, '{levelSteps}',
                        '{"4":1,"20":1,"40":1,"60":1}'::jsonb)
                    when e->>'type' = 'workshop'
                         and e->>'resource' = 'expedition'
                      then jsonb_set(e, '{slotSteps}',
                        '{"3":1,"6":1,"9":1,"12":1,"15":1,"18":1,"21":1,"24":1,"28":1,"32":1,"36":1,"40":1,"45":1,"50":1,"55":1,"60":1,"66":1,"72":1,"78":1}'::jsonb)
                    else e end
                  order by ord)
           from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
       ),
       updated_at = now()
 where b.id = 'scout_post';



-- ======================================================================
-- >>> supabase/balance_level80_2026-12-22.sql
-- ======================================================================
-- ═══════════════════════════════════════════════════════════════════════════
-- Bøddy — 80 Gebäude-Level, max. 20 Monster pro Gebäude (docs/balancing.md §14)
-- ANZUWENDEN im Supabase SQL-Editor (vom User). Idempotent: setzt nur Werte,
-- mehrfaches Ausführen ändert nichts weiter.
-- Generiert von test/gen_level80_sql_test.dart aus kFallbackBuildingDefs —
-- nicht von Hand ändern, sondern Code ändern und neu generieren.
--
-- Was es tut, je Gebäude des Code-Rosters:
--   • metadata.maxLevelPerEra = Ära × 10 (Burg: Level = Ära); costPerEra nur,
--     wo die Zeile keine hat;
--   • Arbeitsplätze (slots + slotSteps) nach den drei Kurven früh/gleich/spät,
--     20 bei Level 80; Lehm-Camps: 1 Platz auf L1, mult ×6 bzw. ×10;
--   • Leiter-Effekte (Heil-/Bau-/Trainings-/Werkbank-/Zucht-/Brut-/Karawanen-
--     plätze, Warteschlangen, Jagdlängen, Handel, Wohnplätze) bis Level 80;
--   • max_count = 1 nur für Builders Hall und Workshop (war 0 = unbegrenzt).
-- Zeilen, die es im Code-Roster nicht mehr gibt (lux_*, *_e3+ …), bleiben
-- unberührt — die entfernt building_roster.sql.
-- ═══════════════════════════════════════════════════════════════════════════
begin;
-- castle
update public.building_defs b set
  metadata = '{}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"2":5.0,"3":5.0,"4":5.0,"5":5.0,"6":5.0,"7":5.0,"8":5.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'castle';
-- small_wood_camp
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'wood' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_wood_camp';
-- small_quarry
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'stone' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_quarry';
-- small_house
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"5":1.0,"10":1.0,"15":1.0,"20":1.0,"25":1.0,"30":1.0,"35":1.0,"40":1.0,"45":1.0,"50":1.0,"55":1.0,"60":1.0,"65":1.0,"70":1.0,"75":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'small_house';
-- large_house
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":132.0,"stone":88.0},"2":{"wood":125.0,"stone":84.0,"frame":209.0},"3":{"wood":238.0,"stone":159.0,"daub":397.0},"4":{"wood":453.0,"stone":302.0,"plaster":754.0},"5":{"wood":860.0,"stone":573.0,"truss":1434.0},"6":{"wood":1634.0,"stone":1089.0,"clinker":2724.0},"7":{"wood":3105.0,"stone":2070.0,"glasswork":5175.0},"8":{"wood":5900.0,"stone":3933.0,"vault":9833.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"4":7.0,"7":9.0,"10":11.0,"15":2.0,"20":2.0,"25":2.0,"30":2.0,"35":2.0,"40":2.0,"45":2.0,"50":2.0,"55":2.0,"60":2.0,"65":2.0,"70":2.0,"75":2.0,"80":2.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'large_house';
-- fish_shop
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'fish' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'fish_shop';
-- builder_camp
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":144.0,"stone":96.0},"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  max_count = 1,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'construction' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'queueSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"8":1.0,"18":1.0,"40":1.0,"70":1.0}}'::jsonb
    when t.e->>'type' = 'buildSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"10":1.0,"30":1.0,"55":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'builder_camp';
-- healing_hut
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":72.0,"stone":48.0},"2":{"wood":68.0,"stone":46.0,"frame":114.0},"3":{"wood":130.0,"stone":87.0,"daub":217.0},"4":{"wood":247.0,"stone":165.0,"plaster":412.0},"5":{"wood":469.0,"stone":313.0,"truss":782.0},"6":{"wood":891.0,"stone":594.0,"clinker":1486.0},"7":{"wood":1694.0,"stone":1129.0,"glasswork":2823.0},"8":{"wood":3218.0,"stone":2145.0,"vault":5363.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'heal_speed' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'healSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"3":1.0,"6":1.0,"9":1.0,"15":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}}'::jsonb
    when t.e->>'type' = 'healQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"2":1.0,"5":1.0,"8":1.0,"12":1.0,"20":1.0,"30":1.0,"45":1.0,"60":1.0,"75":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'healing_hut';
-- breeding_hut
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'breeding' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'breeding' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"4":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'breeding_hut';
-- hatchery
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'hatching' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'breeding' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"11":1.0,"21":1.0,"36":1.0,"51":1.0,"66":1.0,"80":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'hatchery';
-- scout_post
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'expedition' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'huntOptions' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"3":1.0,"7":1.0,"11":1.0}}'::jsonb
    when t.e->>'type' = 'expeditionSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"4":1.0,"20":1.0,"40":1.0,"60":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'scout_post';
-- storehouse
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'storage_room' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'storehouse';
-- gold_vault
update public.building_defs b set
  metadata = '{"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'storage_room' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'gold_vault';
-- clay_camp_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":228.0,"stone":152.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'clay' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1},"mult":4.8,"levelFactor":1.05}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'clay_camp_e2';
-- clay_works_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":182.0,"stone":122.0,"frame":304.0},"3":{"wood":347.0,"stone":231.0,"daub":578.0},"4":{"wood":658.0,"stone":439.0,"plaster":1097.0},"5":{"wood":1251.0,"stone":834.0,"truss":2085.0},"6":{"wood":2377.0,"stone":1585.0,"clinker":3962.0},"7":{"wood":4516.0,"stone":3011.0,"glasswork":7527.0},"8":{"wood":8581.0,"stone":5721.0,"vault":14302.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'clay' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1},"mult":13.0,"levelFactor":1.05}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'clay_works_e2';
-- refinery_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":319.0,"stone":213.0},"3":{"wood":303.0,"stone":202.0,"daub":505.0},"4":{"wood":576.0,"stone":384.0,"plaster":960.0},"5":{"wood":1095.0,"stone":730.0,"truss":1824.0},"6":{"wood":2080.0,"stone":1387.0,"clinker":3467.0},"7":{"wood":3952.0,"stone":2635.0,"glasswork":6586.0},"8":{"wood":7509.0,"stone":5006.0,"vault":12514.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'frame' then t.e || '{"slots":1,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'refinery_e2';
-- pen_a_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":25.0,"levelSteps":{"4":3.0,"8":3.0,"12":3.0,"16":3.0,"20":3.0,"24":3.0,"28":3.0,"32":3.0,"36":3.0,"40":3.0,"44":3.0,"48":3.0,"52":3.0,"56":3.0,"60":3.0,"64":3.0,"68":3.0,"72":3.0,"76":3.0,"80":3.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'pen_a_e2';
-- pen_b_e2
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":148.0,"stone":99.0,"frame":247.0},"3":{"wood":282.0,"stone":188.0,"daub":469.0},"4":{"wood":535.0,"stone":357.0,"plaster":892.0},"5":{"wood":1017.0,"stone":678.0,"truss":1694.0},"6":{"wood":1931.0,"stone":1288.0,"clinker":3219.0},"7":{"wood":3670.0,"stone":2446.0,"glasswork":6116.0},"8":{"wood":6972.0,"stone":4648.0,"vault":11620.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'housing' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":35.0,"levelSteps":{"4":4.0,"8":4.0,"12":4.0,"16":4.0,"20":4.0,"24":4.0,"28":4.0,"32":4.0,"36":4.0,"40":4.0,"44":4.0,"48":4.0,"52":4.0,"56":4.0,"60":4.0,"64":4.0,"68":4.0,"72":4.0,"76":4.0,"80":4.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'pen_b_e2';
-- trading_post
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'trade_rate' then t.e || '{"slots":1,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1}}'::jsonb
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'caravan' then t.e || '{"slots":1,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1}}'::jsonb
    when t.e->>'type' = 'trade' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":5.0,"levelSteps":{"2":0.25,"3":0.25,"4":0.25,"5":0.25,"6":0.25,"7":0.25,"8":0.25,"9":0.25,"10":0.25,"11":0.25,"12":0.25,"13":0.25,"14":0.25,"15":0.25,"16":0.25,"17":0.25,"18":0.25,"19":0.25,"20":0.25,"21":0.25,"22":0.25,"23":0.25,"24":0.25,"25":0.25,"26":0.25,"27":0.25,"28":0.25,"29":0.25,"30":0.25,"31":0.25,"32":0.25,"33":0.25,"34":0.25,"35":0.25,"36":0.25,"37":0.25,"38":0.25,"39":0.25,"40":0.25,"41":0.25,"42":0.25,"43":0.25,"44":0.25,"45":0.25,"46":0.25,"47":0.25,"48":0.25,"49":0.25,"50":0.25,"51":0.25,"52":0.25,"53":0.25,"54":0.25,"55":0.25,"56":0.25,"57":0.25,"58":0.25,"59":0.25,"60":0.25,"61":0.25,"62":0.25,"63":0.25,"64":0.25,"65":0.25,"66":0.25,"67":0.25,"68":0.25,"69":0.25,"70":0.25,"71":0.25,"72":0.25,"73":0.25,"74":0.25,"75":0.25,"76":0.25,"77":0.25,"78":0.25,"79":0.25,"80":0.25}}'::jsonb
    when t.e->>'type' = 'caravanSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"15":1.0,"30":1.0,"50":1.0,"70":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'trading_post';
-- workshop
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  max_count = 1,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'research' then t.e || '{"slots":1,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}}'::jsonb
    when t.e->>'type' = 'craftSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"12":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    when t.e->>'type' = 'craftQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":2.0,"levelSteps":{"4":1.0,"10":1.0,"16":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'workshop';
-- training_grounds
update public.building_defs b set
  metadata = '{"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb || coalesce(b.metadata, '{}'::jsonb) || '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80}}'::jsonb,
  effects = (
    select coalesce(jsonb_agg(case
    when t.e->>'type' = 'workshop' and t.e->>'resource' = 'training' then t.e || '{"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}}'::jsonb
    when t.e->>'type' = 'trainSlots' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":1.0,"levelSteps":{"5":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}'::jsonb
    when t.e->>'type' = 'trainQueue' and coalesce(t.e->>'key', '') = '' then (t.e - 'levelFactor') || '{"value":0.0,"levelSteps":{"2":1.0,"6":1.0,"12":1.0,"25":1.0,"40":1.0,"60":1.0,"75":1.0}}'::jsonb
    else t.e end order by t.ord), '[]'::jsonb)
    from jsonb_array_elements(b.effects) with ordinality as t(e, ord)
  )
where b.id = 'training_grounds';
commit;



-- ======================================================================
-- >>> supabase/delete_butcher_combat_2026-12-23.sql
-- ======================================================================
-- 2026-12-23 (User, Gebaeude-Review): Butcher Shop und Combat School sind geloescht.
-- Das Faehigkeiten-Lernen laeuft jetzt ueber die Training Grounds (trainSlots/trainQueue).
-- Platzierte Exemplare werden entfernt, der Grundpreis (Aera II) wird erstattet:
--   butcher_shop : wood 151, stone 101, frame 18, clay 9
--   combat_school: wood 101, stone  67, frame 12, clay 6
-- (Stufen-Upgrades werden nicht erstattet.)
with gone as (
  select settlement_id,
         sum(case building_type_id when 'butcher_shop' then 151 else 101 end) as wood,
         sum(case building_type_id when 'butcher_shop' then 101 else 67  end) as stone,
         sum(case building_type_id when 'butcher_shop' then 18  else 12  end) as frame,
         sum(case building_type_id when 'butcher_shop' then 9   else 6   end) as clay
    from public.placed_buildings
   where building_type_id in ('butcher_shop', 'combat_school')
   group by settlement_id
)
update public.resources r
   set wood  = r.wood  + g.wood,
       stone = r.stone + g.stone,
       goods = jsonb_set(jsonb_set(coalesce(r.goods, '{}'::jsonb),
                 '{frame}', to_jsonb(coalesce((r.goods->>'frame')::numeric, 0) + g.frame)),
                 '{clay}',  to_jsonb(coalesce((r.goods->>'clay')::numeric, 0) + g.clay))
  from gone g
 where r.settlement_id = g.settlement_id;

delete from public.placed_buildings
 where building_type_id in ('butcher_shop', 'combat_school');

update public.path_nodes
   set rewards = jsonb_set(rewards, '{buildings}',
         (select coalesce(jsonb_agg(b), '[]'::jsonb)
            from jsonb_array_elements(rewards->'buildings') b
           where b #>> '{}' not in ('butcher_shop', 'combat_school')))
 where rewards->'buildings' ?| array['butcher_shop', 'combat_school'];

delete from public.building_defs where id in ('butcher_shop', 'combat_school');

-- Training Grounds uebernehmen die Lektionen-Plaetze.
update public.building_defs
   set effects = coalesce(effects, '[]'::jsonb) ||
     '[{"type":"trainSlots","value":1.0,"levelSteps":{"5":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}},
       {"type":"trainQueue","value":0.0,"levelSteps":{"2":1.0,"6":1.0,"12":1.0,"25":1.0,"40":1.0,"60":1.0,"75":1.0}}]'::jsonb
 where id = 'training_grounds';



-- ======================================================================
-- >>> building_roster.sql
-- ======================================================================
-- ═══════════════════════════════════════════════════════════════════════════
-- Bøddy — building roster, generated from kFallbackBuildingDefs.
-- Paste into the Supabase SQL editor. REPLACES every building def.
-- 24 buildings.
-- ═══════════════════════════════════════════════════════════════════════════
-- Ensure every column toDefRow() writes exists (idempotent — mirrors migration
-- 0024_def_tables.sql). Fixes "column metadata does not exist".
alter table public.building_defs
  add column if not exists image_url          text,
  add column if not exists color              text,
  add column if not exists grid_w             int  not null default 1,
  add column if not exists grid_h             int  not null default 1,
  add column if not exists resource_cost      jsonb not null default '{}'::jsonb,
  add column if not exists construction_hours double precision not null default 0,
  add column if not exists era_ids            jsonb not null default '[]'::jsonb,
  add column if not exists is_main_building   boolean not null default false,
  add column if not exists is_unique          boolean not null default false,
  add column if not exists is_road            boolean not null default false,
  add column if not exists is_build_plot      boolean not null default false,
  add column if not exists required_tech_id   text,
  add column if not exists population         int not null default 0,
  add column if not exists max_count          int not null default 0,
  add column if not exists effects            jsonb not null default '[]'::jsonb,
  add column if not exists metadata           jsonb not null default '{}'::jsonb;

begin;
delete from public.building_defs;
insert into public.building_defs
  (id, name, image_url, color, grid_w, grid_h, resource_cost, construction_hours, era_ids, is_main_building, is_unique, is_road, is_build_plot, required_tech_id, population, max_count, effects, metadata)
values
  ('castle', 'Castle', NULL, 'FF7C5CBF', 10, 10, '{}'::jsonb, 0.0, '[]'::jsonb, true, true, false, false, NULL, 5, 1, '[{"type":"production","key":"wood","value":20.0,"levelFactor":1.5},{"type":"production","key":"stone","value":20.0,"levelFactor":1.5},{"type":"housing","value":5.0,"levelSteps":{"2":5.0,"3":5.0,"4":5.0,"5":5.0,"6":5.0,"7":5.0,"8":5.0}},{"type":"production","key":"gold","value":1.0,"levelFactor":1.5},{"type":"storage","key":"wood","value":500.0,"levelFactor":1.25},{"type":"storage","key":"stone","value":500.0,"levelFactor":1.25},{"type":"storage","key":"fish","value":500.0,"levelFactor":1.25},{"type":"storage","key":"gold","value":400.0,"levelFactor":1.25},{"type":"storage","key":"frame","value":500.0,"era":2,"levelFactor":1.25},{"type":"storage","key":"clay","value":500.0,"era":2,"levelFactor":1.25},{"type":"production","key":"clay","value":10.0,"era":2,"levelFactor":1.5},{"type":"storage","key":"meat","value":500.0,"era":2,"levelFactor":1.25},{"type":"production","key":"meat","value":5.0,"era":2,"levelFactor":1.5},{"type":"storage","key":"daub","value":500.0,"era":3,"levelFactor":1.25},{"type":"storage","key":"lime","value":500.0,"era":3,"levelFactor":1.25},{"type":"production","key":"lime","value":10.0,"era":3,"levelFactor":1.5},{"type":"storage","key":"wine","value":500.0,"era":3,"levelFactor":1.25},{"type":"production","key":"wine","value":5.0,"era":3,"levelFactor":1.5},{"type":"storage","key":"plaster","value":500.0,"era":4,"levelFactor":1.25},{"type":"storage","key":"ore","value":500.0,"era":4,"levelFactor":1.25},{"type":"production","key":"ore","value":10.0,"era":4,"levelFactor":1.5},{"type":"storage","key":"spices","value":500.0,"era":4,"levelFactor":1.25},{"type":"production","key":"spices","value":5.0,"era":4,"levelFactor":1.5},{"type":"storage","key":"truss","value":500.0,"era":5,"levelFactor":1.25},{"type":"storage","key":"coal","value":500.0,"era":5,"levelFactor":1.25},{"type":"production","key":"coal","value":10.0,"era":5,"levelFactor":1.5},{"type":"storage","key":"salt","value":500.0,"era":5,"levelFactor":1.25},{"type":"production","key":"salt","value":5.0,"era":5,"levelFactor":1.5},{"type":"storage","key":"clinker","value":500.0,"era":6,"levelFactor":1.25},{"type":"storage","key":"sand","value":500.0,"era":6,"levelFactor":1.25},{"type":"production","key":"sand","value":10.0,"era":6,"levelFactor":1.5},{"type":"storage","key":"coffee","value":500.0,"era":6,"levelFactor":1.25},{"type":"production","key":"coffee","value":5.0,"era":6,"levelFactor":1.5},{"type":"storage","key":"glasswork","value":500.0,"era":7,"levelFactor":1.25},{"type":"storage","key":"crystal","value":500.0,"era":7,"levelFactor":1.25},{"type":"production","key":"crystal","value":10.0,"era":7,"levelFactor":1.5},{"type":"storage","key":"tea","value":500.0,"era":7,"levelFactor":1.25},{"type":"production","key":"tea","value":5.0,"era":7,"levelFactor":1.5},{"type":"storage","key":"vault","value":500.0,"era":8,"levelFactor":1.25},{"type":"storage","key":"aether","value":500.0,"era":8,"levelFactor":1.25},{"type":"production","key":"aether","value":10.0,"era":8,"levelFactor":1.5},{"type":"storage","key":"perfume","value":500.0,"era":8,"levelFactor":1.25},{"type":"production","key":"perfume","value":5.0,"era":8,"levelFactor":1.5}]'::jsonb, '{"maxLevelPerEra":{"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8}}'::jsonb),
  ('guild_hall', 'Guild Hall', NULL, 'FF8E5BB5', 5, 5, '{}'::jsonb, 0.0, '[]'::jsonb, false, false, false, false, NULL, 0, 1, '[]'::jsonb, '{"category":"civic"}'::jsonb),
  ('road', 'Road', NULL, 'FF6B6455', 1, 1, '{}'::jsonb, 0.0, '[]'::jsonb, false, false, true, false, NULL, 0, 0, '[]'::jsonb, '{}'::jsonb),
  ('building_plot', 'Building Plot', NULL, 'FF8D6E4A', 6, 6, '{"wood":350.0}'::jsonb, 0.0, '["era_1"]'::jsonb, false, false, false, true, NULL, 0, 0, '[]'::jsonb, '{}'::jsonb),
  ('small_wood_camp', 'Small Wood Camp', NULL, 'FF6B8E4E', 4, 4, '{"wood":120.0,"stone":80.0}'::jsonb, 0.1, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"wood","mult":0.2,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb),
  ('small_quarry', 'Small Stone Camp', NULL, 'FF7A8288', 4, 4, '{"wood":120.0,"stone":80.0}'::jsonb, 0.1, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"stone","mult":0.2,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":120.0,"stone":80.0},"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb),
  ('small_house', 'Small House', NULL, 'FF795548', 2, 2, '{"wood":84.0,"stone":56.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 12, 0, '[{"type":"housing","value":2.0,"levelSteps":{"5":1.0,"10":1.0,"15":1.0,"20":1.0,"25":1.0,"30":1.0,"35":1.0,"40":1.0,"45":1.0,"50":1.0,"55":1.0,"60":1.0,"65":1.0,"70":1.0,"75":1.0,"80":1.0}},{"type":"production","key":"gold","value":0.25,"levelFactor":1.12}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb),
  ('large_house', 'Large House', NULL, 'FF795548', 3, 3, '{"wood":132.0,"stone":88.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 17, 0, '[{"type":"housing","value":5.0,"levelSteps":{"4":7.0,"7":9.0,"10":11.0,"15":2.0,"20":2.0,"25":2.0,"30":2.0,"35":2.0,"40":2.0,"45":2.0,"50":2.0,"55":2.0,"60":2.0,"65":2.0,"70":2.0,"75":2.0,"80":2.0}},{"type":"production","key":"gold","value":0.25,"levelFactor":1.1}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":132.0,"stone":88.0},"2":{"wood":125.0,"stone":84.0,"frame":209.0},"3":{"wood":238.0,"stone":159.0,"daub":397.0},"4":{"wood":453.0,"stone":302.0,"plaster":754.0},"5":{"wood":860.0,"stone":573.0,"truss":1434.0},"6":{"wood":1634.0,"stone":1089.0,"clinker":2724.0},"7":{"wood":3105.0,"stone":2070.0,"glasswork":5175.0},"8":{"wood":5900.0,"stone":3933.0,"vault":9833.0}}}'::jsonb),
  ('fish_shop', '🐟 Fish Shop', NULL, 'FF8D6E4A', 4, 4, '{"wood":108.0,"stone":72.0}'::jsonb, 0.1, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"fish","mult":0.5,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb),
  ('builder_camp', 'Builders Hall', NULL, 'FF546E7A', 5, 7, '{"wood":144.0,"stone":96.0}'::jsonb, 0.13333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"construction","resource":"construction","mult":0.5,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}},{"type":"queueSlots","value":0.0,"levelSteps":{"8":1.0,"18":1.0,"40":1.0,"70":1.0}},{"type":"buildSlots","value":1.0,"levelSteps":{"10":1.0,"30":1.0,"55":1.0}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":144.0,"stone":96.0},"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb),
  ('healing_hut', 'Hospital', NULL, 'FF4FAE6B', 7, 6, '{"wood":72.0,"stone":48.0}'::jsonb, 0.03333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"medicine","resource":"heal_speed","mult":0.002,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}},{"type":"healSlots","value":1.0,"levelSteps":{"3":1.0,"6":1.0,"9":1.0,"15":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}},{"type":"healQueue","value":0.0,"levelSteps":{"2":1.0,"5":1.0,"8":1.0,"12":1.0,"20":1.0,"30":1.0,"45":1.0,"60":1.0,"75":1.0}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":72.0,"stone":48.0},"2":{"wood":68.0,"stone":46.0,"frame":114.0},"3":{"wood":130.0,"stone":87.0,"daub":217.0},"4":{"wood":247.0,"stone":165.0,"plaster":412.0},"5":{"wood":469.0,"stone":313.0,"truss":782.0},"6":{"wood":891.0,"stone":594.0,"clinker":1486.0},"7":{"wood":1694.0,"stone":1129.0,"glasswork":2823.0},"8":{"wood":3218.0,"stone":2145.0,"vault":5363.0}}}'::jsonb),
  ('breeding_hut', 'Breeding Farm', NULL, 'FFE91E63', 5, 5, '{"wood":108.0,"stone":72.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"breeding","resource":"breeding","mult":1.0,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}},{"type":"breeding","value":1.0,"levelSteps":{"4":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb),
  ('hatchery', 'Hatchery', NULL, 'FFF06292', 6, 5, '{"wood":108.0,"stone":72.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"breeding","resource":"hatching","mult":1.0,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}},{"type":"breeding","value":1.0,"levelSteps":{"5":1.0,"11":1.0,"21":1.0,"36":1.0,"51":1.0,"66":1.0,"80":1.0}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb),
  ('scout_post', 'Scout Post', NULL, 'FF7E9E5B', 6, 6, '{"wood":84.0,"stone":56.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 2, '[{"type":"workshop","stat":"speed","resource":"expedition","mult":0.1,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1},"mults":{"travel":0.0015,"carry":0.01,"goods":0.0}},{"type":"huntOptions","value":1.0,"levelFactor":1.0,"levelSteps":{"3":1.0,"7":1.0,"11":1.0}},{"type":"expeditionSlots","value":2.0,"levelFactor":1.0,"levelSteps":{"4":1.0,"20":1.0,"40":1.0,"60":1.0}}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb),
  ('storehouse', 'Storehouse', NULL, 'FF9A7B4F', 5, 5, '{"wood":108.0,"stone":72.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 4, '[{"type":"workshop","stat":"logistics","resource":"storage_room","mult":10.0,"slots":1,"levelFactor":1.25,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1},"mults":{"wood":10.0,"stone":10.0,"fish":10.0,"meat":10.0,"clay":10.0,"frame":10.0}},{"type":"storage","key":"wood","value":500.0,"levelFactor":1.25},{"type":"storage","key":"stone","value":500.0,"levelFactor":1.25},{"type":"storage","key":"fish","value":500.0,"levelFactor":1.25},{"type":"storage","key":"meat","value":500.0,"levelFactor":1.25},{"type":"storage","key":"clay","value":500.0,"levelFactor":1.25},{"type":"storage","key":"frame","value":500.0,"levelFactor":1.25}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":108.0,"stone":72.0},"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb),
  ('gold_vault', 'Gold Vault', NULL, 'FFC9A227', 4, 5, '{"wood":84.0,"stone":56.0}'::jsonb, 0.08333333333333333, '["era_1"]'::jsonb, false, false, false, false, NULL, 0, 2, '[{"type":"workshop","stat":"logistics","resource":"storage_room","mult":40.0,"slots":1,"levelFactor":1.25,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1},"mults":{"gold":40.0}},{"type":"storage","key":"gold","value":2000.0,"levelFactor":1.25}]'::jsonb, '{"maxLevelPerEra":{"1":10,"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"1":{"wood":84.0,"stone":56.0},"2":{"wood":80.0,"stone":53.0,"frame":133.0},"3":{"wood":152.0,"stone":101.0,"daub":253.0},"4":{"wood":288.0,"stone":192.0,"plaster":480.0},"5":{"wood":547.0,"stone":365.0,"truss":912.0},"6":{"wood":1040.0,"stone":693.0,"clinker":1733.0},"7":{"wood":1976.0,"stone":1317.0,"glasswork":3293.0},"8":{"wood":3754.0,"stone":2503.0,"vault":6257.0}}}'::jsonb),
  ('clay_camp_e2', 'Small Clay Camp', NULL, 'FFB5651D', 4, 3, '{"wood":228.0,"stone":152.0}'::jsonb, 0.12, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"clay","mult":4.8,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":228.0,"stone":152.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb),
  ('clay_works_e2', 'Large Clay Camp', NULL, 'FFB5651D', 4, 4, '{"wood":182.0,"stone":122.0,"frame":304.0}'::jsonb, 0.2, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"clay","mult":13.0,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":182.0,"stone":122.0,"frame":304.0},"3":{"wood":347.0,"stone":231.0,"daub":578.0},"4":{"wood":658.0,"stone":439.0,"plaster":1097.0},"5":{"wood":1251.0,"stone":834.0,"truss":2085.0},"6":{"wood":2377.0,"stone":1585.0,"clinker":3962.0},"7":{"wood":4516.0,"stone":3011.0,"glasswork":7527.0},"8":{"wood":8581.0,"stone":5721.0,"vault":14302.0}}}'::jsonb),
  ('refinery_e2', 'Clay Refinery', NULL, 'FF5C6BC0', 4, 4, '{"wood":319.0,"stone":213.0}'::jsonb, 0.24, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 0, '[{"type":"workshop","stat":"production","resource":"frame","mult":4.8,"slots":1,"levelFactor":1.05,"slotSteps":{"2":1,"3":1,"4":1,"6":1,"9":1,"12":1,"15":1,"18":1,"22":1,"26":1,"31":1,"36":1,"41":1,"46":1,"52":1,"58":1,"64":1,"70":1,"77":1}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":319.0,"stone":213.0},"3":{"wood":303.0,"stone":202.0,"daub":505.0},"4":{"wood":576.0,"stone":384.0,"plaster":960.0},"5":{"wood":1095.0,"stone":730.0,"truss":1824.0},"6":{"wood":2080.0,"stone":1387.0,"clinker":3467.0},"7":{"wood":3952.0,"stone":2635.0,"glasswork":6586.0},"8":{"wood":7509.0,"stone":5006.0,"vault":12514.0}}}'::jsonb),
  ('pen_a_e2', 'Clay Small House', NULL, 'FF795548', 3, 4, '{"wood":103.0,"stone":68.0,"frame":171.0}'::jsonb, 0.1, '["era_2"]'::jsonb, false, false, false, false, NULL, 25, 0, '[{"type":"housing","value":25.0,"levelSteps":{"4":3.0,"8":3.0,"12":3.0,"16":3.0,"20":3.0,"24":3.0,"28":3.0,"32":3.0,"36":3.0,"40":3.0,"44":3.0,"48":3.0,"52":3.0,"56":3.0,"60":3.0,"64":3.0,"68":3.0,"72":3.0,"76":3.0,"80":3.0}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":103.0,"stone":68.0,"frame":171.0},"3":{"wood":195.0,"stone":130.0,"daub":325.0},"4":{"wood":370.0,"stone":247.0,"plaster":617.0},"5":{"wood":704.0,"stone":469.0,"truss":1173.0},"6":{"wood":1337.0,"stone":891.0,"clinker":2228.0},"7":{"wood":2540.0,"stone":1694.0,"glasswork":4234.0},"8":{"wood":4827.0,"stone":3218.0,"vault":8045.0}}}'::jsonb),
  ('pen_b_e2', 'Clay Large House', NULL, 'FF795548', 3, 5, '{"wood":148.0,"stone":99.0,"frame":247.0}'::jsonb, 0.1, '["era_2"]'::jsonb, false, false, false, false, NULL, 35, 0, '[{"type":"housing","value":35.0,"levelSteps":{"4":4.0,"8":4.0,"12":4.0,"16":4.0,"20":4.0,"24":4.0,"28":4.0,"32":4.0,"36":4.0,"40":4.0,"44":4.0,"48":4.0,"52":4.0,"56":4.0,"60":4.0,"64":4.0,"68":4.0,"72":4.0,"76":4.0,"80":4.0}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":148.0,"stone":99.0,"frame":247.0},"3":{"wood":282.0,"stone":188.0,"daub":469.0},"4":{"wood":535.0,"stone":357.0,"plaster":892.0},"5":{"wood":1017.0,"stone":678.0,"truss":1694.0},"6":{"wood":1931.0,"stone":1288.0,"clinker":3219.0},"7":{"wood":3670.0,"stone":2446.0,"glasswork":6116.0},"8":{"wood":6972.0,"stone":4648.0,"vault":11620.0}}}'::jsonb),
  ('trading_post', 'Trade Center', NULL, 'FFC9A227', 6, 6, '{"wood":114.0,"stone":76.0,"frame":190.0}'::jsonb, 0.1, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"trade","resource":"trade_rate","mult":0.00003,"slots":1,"levelFactor":1.05,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1}},{"type":"workshop","stat":"carry","resource":"caravan","mult":0.1,"slots":1,"levelFactor":1.05,"slotSteps":{"6":1,"15":1,"23":1,"32":1,"41":1,"50":1,"59":1,"67":1,"76":1},"mults":{"carry":0.003,"travel":0.002}},{"type":"trade","value":5.0,"levelSteps":{"2":0.25,"3":0.25,"4":0.25,"5":0.25,"6":0.25,"7":0.25,"8":0.25,"9":0.25,"10":0.25,"11":0.25,"12":0.25,"13":0.25,"14":0.25,"15":0.25,"16":0.25,"17":0.25,"18":0.25,"19":0.25,"20":0.25,"21":0.25,"22":0.25,"23":0.25,"24":0.25,"25":0.25,"26":0.25,"27":0.25,"28":0.25,"29":0.25,"30":0.25,"31":0.25,"32":0.25,"33":0.25,"34":0.25,"35":0.25,"36":0.25,"37":0.25,"38":0.25,"39":0.25,"40":0.25,"41":0.25,"42":0.25,"43":0.25,"44":0.25,"45":0.25,"46":0.25,"47":0.25,"48":0.25,"49":0.25,"50":0.25,"51":0.25,"52":0.25,"53":0.25,"54":0.25,"55":0.25,"56":0.25,"57":0.25,"58":0.25,"59":0.25,"60":0.25,"61":0.25,"62":0.25,"63":0.25,"64":0.25,"65":0.25,"66":0.25,"67":0.25,"68":0.25,"69":0.25,"70":0.25,"71":0.25,"72":0.25,"73":0.25,"74":0.25,"75":0.25,"76":0.25,"77":0.25,"78":0.25,"79":0.25,"80":0.25}},{"type":"caravanSlots","value":1.0,"levelSteps":{"5":1.0,"15":1.0,"30":1.0,"50":1.0,"70":1.0}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb),
  ('workshop', 'Workshop', NULL, 'FF5C6BC0', 3, 3, '{"wood":137.0,"stone":91.0,"frame":228.0}'::jsonb, 0.16, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"crafting","resource":"research","mult":40.0,"slots":1,"levelFactor":1.05,"slotSteps":{"4":1,"8":1,"12":1,"16":1,"20":1,"24":1,"29":1,"33":1,"37":1,"41":1,"45":1,"49":1,"53":1,"58":1,"62":1,"66":1,"70":1,"74":1,"78":1}},{"type":"craftSlots","value":1.0,"levelSteps":{"5":1.0,"12":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}},{"type":"craftQueue","value":2.0,"levelSteps":{"4":1.0,"10":1.0,"16":1.0,"25":1.0,"40":1.0,"55":1.0,"70":1.0}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":137.0,"stone":91.0,"frame":228.0},"3":{"wood":260.0,"stone":173.0,"daub":433.0},"4":{"wood":494.0,"stone":329.0,"plaster":823.0},"5":{"wood":938.0,"stone":626.0,"truss":1564.0},"6":{"wood":1783.0,"stone":1189.0,"clinker":2971.0},"7":{"wood":3387.0,"stone":2258.0,"glasswork":5646.0},"8":{"wood":6436.0,"stone":4291.0,"vault":10726.0}}}'::jsonb),
  ('training_grounds', 'Training Grounds', NULL, 'FFD84315', 5, 7, '{"wood":114.0,"stone":76.0,"frame":190.0}'::jsonb, 0.12, '["era_2"]'::jsonb, false, false, false, false, NULL, 0, 1, '[{"type":"workshop","stat":"construction","resource":"training","mult":0.0,"slots":1,"slotSteps":{"7":1,"14":1,"20":1,"25":1,"30":1,"34":1,"38":1,"42":1,"46":1,"50":1,"53":1,"57":1,"60":1,"63":1,"67":1,"70":1,"73":1,"76":1,"79":1}},{"type":"trainSlots","value":1.0,"levelSteps":{"5":1.0,"10":1.0,"20":1.0,"35":1.0,"50":1.0,"65":1.0,"80":1.0}},{"type":"trainQueue","value":0.0,"levelSteps":{"2":1.0,"6":1.0,"12":1.0,"25":1.0,"40":1.0,"60":1.0,"75":1.0}}]'::jsonb, '{"maxLevelPerEra":{"2":20,"3":30,"4":40,"5":50,"6":60,"7":70,"8":80},"costPerEra":{"2":{"wood":114.0,"stone":76.0,"frame":190.0},"3":{"wood":217.0,"stone":144.0,"daub":361.0},"4":{"wood":412.0,"stone":274.0,"plaster":686.0},"5":{"wood":782.0,"stone":521.0,"truss":1303.0},"6":{"wood":1486.0,"stone":990.0,"clinker":2476.0},"7":{"wood":2823.0,"stone":1882.0,"glasswork":4705.0},"8":{"wood":5363.0,"stone":3575.0,"vault":8939.0}}}'::jsonb);
commit;



-- ======================================================================
-- >>> supabase/aufbau_pyramide_2026-12-24.sql
-- ======================================================================
-- Aufbau-Pyramide 2026-12-24 (generated by test/gen_aufbau_pyramide_sql_test.dart).
-- NOT applied. Apply building_roster.sql FIRST, then this file.
-- Settlements restart (buildings, goods, plots); monsters, items and
-- profile progress stay (user 2026-12-24).
begin;

delete from public.placed_buildings;
insert into public.placed_buildings
  (settlement_id, building_type_id, grid_x, grid_y,
   construction_seconds_required, construction_seconds_built, is_complete)
select id, 'castle', 25, 19, 0, 0, true from public.settlements;
update public.resources set goods = '{}'::jsonb;
update public.profiles set expansions_unlocked = 0;

update public.path_nodes set rewards = rewards || '{"expansions":1}'::jsonb where id = 'node_4';
update public.path_nodes set rewards = rewards || '{"expansions":1}'::jsonb where id = 'node_10';
update public.path_nodes set rewards = rewards || '{"expansions":1}'::jsonb where id = 'node_13';
update public.path_nodes set rewards = rewards || '{"expansions":1}'::jsonb where id = 'node_16';
update public.path_nodes set rewards = rewards || '{"expansions":1}'::jsonb where id = 'node_19';

insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_20', 'Battle 20', 20, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":1,"pack_stone_10":1}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_21', 'Battle 21', 21, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":3,"pack_stone_10":2},"buildings":["clay_camp_e2"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_22', 'Battle 22', 22, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":4,"pack_stone_10":3},"buildings":["refinery_e2"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_23', 'Battle 23', 23, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":5,"pack_stone_10":4},"expansions":1}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_24', 'Battle 24', 24, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":7,"pack_stone_10":5,"pack_meat_10":2},"buildings":["pen_a_e2"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_25', 'Battle 25', 25, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":8,"pack_stone_10":6}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_26', 'Battle 26', 26, null, false, '[]'::jsonb, '{"items":{"pack_wood_10":9,"pack_stone_10":7,"pack_clay_10":1},"buildings":["clay_works_e2"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_27', 'Battle 27', 27, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":1,"pack_stone_10":7,"pack_clay_10":1},"expansions":1}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_28', 'Battle 28', 28, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":1,"pack_stone_10":8,"pack_clay_10":1},"buildings":["pen_b_e2"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_29', 'Battle 29', 29, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":1,"pack_stone_10":9,"pack_clay_10":1,"pack_meat_10":2}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_30', 'Battle 30', 30, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":1,"pack_stone_100":1,"pack_clay_10":1},"buildings":["workshop"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_31', 'Battle 31', 31, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":1,"pack_clay_10":1},"expansions":1}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_32', 'Battle 32', 32, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":1,"pack_clay_10":2}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_33', 'Battle 33', 33, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":1,"pack_clay_10":2}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_34', 'Battle 34', 34, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":1,"pack_clay_10":2,"pack_meat_10":2}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_35', 'Battle 35', 35, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":1,"pack_clay_10":2},"expansions":1}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_36', 'Battle 36', 36, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":2,"pack_clay_10":2},"buildings":["training_grounds"]}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_37', 'Battle 37', 37, null, false, '[]'::jsonb, '{"items":{"pack_wood_100":2,"pack_stone_100":2,"pack_clay_10":2}}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;
insert into public.path_nodes (id, name, node_order, area_id, is_boss, enemies, rewards) values ('node_38', 'Boss 38', 38, null, true, '[]'::jsonb, '{"items":{"pack_wood_500":1,"pack_stone_100":4,"pack_clay_10":5,"pack_meat_50":1,"pack_gold_100":1,"pack_frame_10":6},"expansions":1}'::jsonb) on conflict (id) do update set rewards = public.path_nodes.rewards || excluded.rewards;

commit;



-- ======================================================================
-- >>> supabase/balance_aera2_2026-12-25.sql
-- ======================================================================
-- Balance Ära II (balance-tester 2026-12-25) — NOT applied. Run in the SQL editor
-- AFTER aufbau_pyramide_2026-12-24.sql (re-running that file wipes node_20's gold
-- again: it shallow-merges "items").
-- docs/balancing.md §16.
--
-- 1) ERA-II SOFTLOCK: every era-II building cost Brick (frame), the Brickworks
--    (refinery_e2) is the only Brick producer and cost 266 Brick itself, and no
--    node before boss 38 pays Brick. Nothing in era II was buildable.
--    The two pyramid starters now pay their era-II band in wood + stone only
--    (same total as before: k × 1.9 × 120 wood / 80 stone), matching the code
--    (_rosterCost bootstrap in building_definitions.dart).
begin;

update public.building_defs
set resource_cost = '{"wood":228,"stone":152}'::jsonb,
    metadata = jsonb_set(metadata, '{costPerEra,2}', '{"wood":228,"stone":152}'::jsonb)
where id = 'clay_camp_e2';

update public.building_defs
set resource_cost = '{"wood":319,"stone":213}'::jsonb,
    metadata = jsonb_set(metadata, '{costPerEra,2}', '{"wood":319,"stone":213}'::jsonb)
where id = 'refinery_e2';

-- 2) Dead / misleading path rewards (live only, the code path never had them):
--    node 18 hands out two buildings that no longer exist; node 1 lists the
--    era-II Workshop as a battle-1 reward (it cannot be built in era I, and it
--    made the Workshop free the moment era II starts instead of at node 30).
update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
  coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
            where b #>> '{}' not in ('special_materials_e1', 'special_treasury_e1')), '[]'::jsonb))
where id = 'node_18';

update public.path_nodes
set rewards = jsonb_set(rewards, '{buildings}',
  coalesce((select jsonb_agg(b) from jsonb_array_elements(rewards->'buildings') b
            where b #>> '{}' <> 'workshop'), '[]'::jsonb))
where id = 'node_1';

-- 3) Boss node 20 lost its gold AGAIN: aufbau_pyramide_2026-12-24.sql upserts
--    node_20 with `rewards || excluded.rewards`, a SHALLOW merge — its "items"
--    object replaced the whole items map, so the pack_gold_50 that
--    balance_gold_2026-12-16.sql §3 had put back was wiped. Deep-merge it back
--    into items (idempotent, keeps the wood/stone packs). Code fallback: the
--    region boss pays 60 x 1.8^(region-1) gold (nodePackRewards).
update public.path_nodes
set rewards = jsonb_set(
  coalesce(rewards, '{}'::jsonb),
  '{items}',
  coalesce(rewards -> 'items', '{}'::jsonb) || '{"pack_gold_50": 1}'::jsonb,
  true
)
where id = 'node_20';

commit;

-- Check:
-- select id, is_boss, rewards->'items' from path_nodes where id = 'node_20';
-- select id, resource_cost, metadata->'costPerEra'->'2' from building_defs where id in ('clay_camp_e2','refinery_e2');
-- select id, rewards->'buildings' from path_nodes where id in ('node_1','node_18');



-- ======================================================================
-- >>> supabase/balance_arena_2026-12-25.sql
-- ======================================================================
-- Arena-Balance 2026-12-25 (balance-systems). Idempotent: ersetzt nur die
-- Funktion arena_claim aus 0093_arena.sql. Herleitung: docs/balancing.md §15.
--
-- Befund: "Rang 1-3 der Saison bekommt 500 Gold oben drauf" zaehlt jeden
-- Spieler, der die Arena einmal geoeffnet hat (arena_status legt die Zeile an).
-- Bei der heutigen Spielerzahl ist damit JEDER mit drei Kaempfen in den Top 3:
-- 500 Gold extra pro Saison fuer alle, mehr als die Liga selbst zahlt
-- (Silber 200, Jade 350). Pro Tag waeren das ~18 Gold zusaetzlich zu ~220
-- wiederkehrendem Gold (Ziel 200-250, §9b) - fuer eine "Platzierung" ohne
-- Gegner.
--
-- Aenderung: der Top-3-Aufschlag gilt nur, wenn die Saison mindestens 10
-- gewertete Spieler hatte (je >= 3 Angriffe, wie fuer die Liga-Belohnung
-- selbst). Die Liga-Belohnung (100/200/350/500/800) bleibt unveraendert.
-- Die Wanderer-Staerke (Client, arena_service.dart) ist der zweite Teil des
-- Befunds und braucht keine SQL.

-- Teil 2: arena_status zeigte den Rang unter ALLEN Zeilen der Saison, auch
-- unter Spielern ohne einen einzigen Kampf (die Zeile entsteht schon beim
-- Oeffnen der Arena, Wertung 1000). Live gesehen 2026-12-25: nach der ersten
-- Niederlage (988) "#3 this season" hinter zwei Spielern, die nie gekaempft
-- haben; vorher "#1" ohne Kampf. Jetzt zaehlt der Rang wie die Rangliste
-- (arena_board) nur Spieler mit mindestens einem Kampf.

begin;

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
      where o.season = r.season and o.rating > r.rating
        and o.wins + o.losses + o.def_wins + o.def_losses > 0),
    greatest(0, 8 - used),
    (select count(*)::integer from public.arena_log l
      where l.defender = auth.uid() and not l.seen),
    exists (select 1 from public.arena_stats o
             where o.user_id = auth.uid() and o.season < r.season
               and not o.claimed and o.wins + o.losses >= 3),
    exists (select 1 from public.arena_defense d where d.user_id = auth.uid());
end $$;

create or replace function public.arena_claim()
returns table (gold integer, league integer)
language plpgsql security definer set search_path = public as $$
declare t integer := 0; best integer := -1; r record; lg integer; g integer;
        rk integer; ranked integer;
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
    -- Rang nur unter gewerteten Spielern, und der Aufschlag nur in einer
    -- Saison mit echter Rangliste (mind. 10 gewertete Spieler).
    select count(*)::integer into ranked from public.arena_stats o
     where o.season = r.season and o.wins + o.losses >= 3;
    select count(*)::integer + 1 into rk from public.arena_stats o
     where o.season = r.season and o.wins + o.losses >= 3 and o.rating > r.rating;
    if rk <= 3 and ranked >= 10 then g := g + 500; end if;
    -- Option (User-Entscheid): statt der Zeile oben den Aufschlag ganz
    -- streichen, dann diese Zeile auskommentiert lassen und die obere loeschen.
    t := t + g;
    best := greatest(best, lg);
    update public.arena_stats set claimed = true
     where user_id = r.user_id and season = r.season;
  end loop;
  update public.arena_stats set claimed = true
   where user_id = auth.uid() and season < public.arena_season() and not claimed;
  return query select t, greatest(best, 0);
end $$;

grant execute on function public.arena_claim(), public.arena_status() to authenticated;

commit;

