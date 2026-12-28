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
