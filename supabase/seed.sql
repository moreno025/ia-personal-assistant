-- Invented user of the local database, with the id that api/.env.example expects.
insert into auth.users (id, email)
values ('00000000-0000-4000-8000-000000000001', 'dev@example.com')
on conflict (id) do nothing;
