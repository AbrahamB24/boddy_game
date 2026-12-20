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
