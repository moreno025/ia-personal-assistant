-- The published version does not know these columns: each one is optional or has a
-- default, and no check links status and closed_at.
alter table public.tasks
  add column closed_at timestamptz,
  add column deleted_at timestamptz;

alter table public.settings
  add column review_time time not null default '22:30';

alter table public.messages
  add column review_date date,
  add constraint messages_review_date_check
    check (review_date is null or role = 'assistant'),
  add constraint messages_user_id_review_date_key unique (user_id, review_date);

create table public.reviews (
  user_id uuid not null references auth.users (id) on delete cascade,
  date date not null,
  created_at timestamptz not null default now(),
  done jsonb not null check (jsonb_typeof(done) = 'array'),
  pending jsonb not null check (jsonb_typeof(pending) = 'array'),
  overdue jsonb not null check (jsonb_typeof(overdue) = 'array'),
  reasons text,
  primary key (user_id, date)
);

alter table public.reviews enable row level security;

revoke all on public.reviews from anon, authenticated, service_role;
grant select, insert on public.reviews to service_role;
-- What was saved that night does not change. Only the reasons arrive later.
grant update (reasons) on public.reviews to service_role;

create policy "Users manage their own reviews" on public.reviews
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
