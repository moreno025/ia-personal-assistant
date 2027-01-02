create table public.memories (
  id uuid not null,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  kind text not null check (kind in ('taste', 'concern', 'wish', 'about')),
  content text not null,
  reason text,
  primary key (user_id, id)
);

alter table public.memories enable row level security;

revoke all on public.memories from anon, authenticated, service_role;
grant select, insert, delete on public.memories to service_role;
grant update (kind, content, reason, updated_at) on public.memories to service_role;

create policy "Users manage their own memories" on public.memories
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- The published version does not know this column, so it has a default.
alter table public.messages
  add column asks_to_remember boolean not null default false,
  add constraint messages_asks_to_remember_check
    check (not asks_to_remember or role = 'assistant');
