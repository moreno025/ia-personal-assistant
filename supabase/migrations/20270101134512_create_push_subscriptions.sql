create table public.push_subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  endpoint text not null check (endpoint like 'https://%'),
  p256dh text not null,
  auth text not null,
  language text not null check (language in ('es', 'en')),
  notified_for date,
  unique (user_id, endpoint)
);

alter table public.push_subscriptions enable row level security;

revoke all on public.push_subscriptions from anon, authenticated, service_role;
grant select, insert, update, delete on public.push_subscriptions to service_role;

create policy "Users manage their own push subscriptions" on public.push_subscriptions
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
