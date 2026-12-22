create table public.tasks (
  id uuid not null,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  title text not null,
  date date not null,
  time time,
  duration_minutes integer,
  whole_week boolean not null default false,
  status text not null default 'pending' check (status in ('pending', 'done')),
  times_postponed integer not null default 0 check (times_postponed >= 0),
  -- With only the id, saving a task could overwrite the one of another user.
  primary key (user_id, id),
  constraint tasks_whole_week_check
    check (not whole_week or (time is null and extract(isodow from date) = 1))
);

create index tasks_user_id_date_idx on public.tasks (user_id, date);

create table public.messages (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  input_tokens integer,
  output_tokens integer,
  deletion_requests uuid[] not null default '{}'
);

create index messages_user_id_id_idx on public.messages (user_id, id);

alter table public.tasks enable row level security;
alter table public.messages enable row level security;

-- Supabase can grant access to new tables by default.
revoke all on public.tasks, public.messages from anon, authenticated, service_role;
revoke all on sequence public.messages_id_seq from anon, authenticated;
grant select, insert, update, delete on public.tasks to service_role;
grant select, insert on public.messages to service_role;

-- Without a grant these policies have no effect. They limit a grant added by mistake.
create policy "Users manage their own tasks" on public.tasks
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Users manage their own messages" on public.messages
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
