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
