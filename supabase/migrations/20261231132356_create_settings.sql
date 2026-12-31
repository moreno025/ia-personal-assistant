create table public.settings (
  user_id uuid primary key references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  language text not null check (language in ('es', 'en', 'fr', 'it')),
  practice boolean not null,
  levels jsonb not null check (jsonb_typeof(levels) = 'object'),
  casualness text not null check (casualness in ('formal', 'buddy', 'unfiltered'))
);

alter table public.settings enable row level security;

revoke all on public.settings from anon, authenticated, service_role;
grant select, insert, update on public.settings to service_role;

create policy "Users manage their own settings" on public.settings
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
