create table public.phrases (
  id uuid not null,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  text text not null,
  author text,
  work text,
  text_en text,
  author_en text,
  work_en text,
  shown_on date,
  primary key (user_id, id),
  check (text_en is not null or (author_en is null and work_en is null))
);

alter table public.phrases enable row level security;

revoke all on public.phrases from anon, authenticated, service_role;
grant select, insert, delete on public.phrases to service_role;
grant update (text, author, work, text_en, author_en, work_en, shown_on)
  on public.phrases to service_role;

create policy "Users manage their own phrases" on public.phrases
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
