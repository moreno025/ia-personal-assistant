begin;
create extension if not exists pgtap with schema extensions;
select plan(26);

insert into auth.users (id, email) values
  ('00000000-0000-4000-8000-00000000000a', 'ana@example.com'),
  ('00000000-0000-4000-8000-00000000000b', 'blas@example.com');
insert into public.tasks (id, user_id, title, date) values
  ('10000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-00000000000a', 'Ana', '2030-01-14'),
  ('10000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000b', 'Blas', '2030-01-14');
insert into public.messages (user_id, role, content) values
  ('00000000-0000-4000-8000-00000000000a', 'user', 'Ana'),
  ('00000000-0000-4000-8000-00000000000b', 'user', 'Blas');

-- Public roles, as the migration leaves them.
select is(
  (select count(*) from pg_tables where schemaname = 'public' and not rowsecurity),
  0::bigint, 'every table has row level security');
select is(
  (select count(*) from information_schema.role_table_grants
    where table_schema = 'public' and grantee in ('anon', 'authenticated', 'PUBLIC')),
  0::bigint, 'no table grants anything to the public roles');

select is(
  has_sequence_privilege('anon', 'public.messages_id_seq', 'select, usage, update')
    or has_sequence_privilege('authenticated', 'public.messages_id_seq', 'select, usage, update'),
  false, 'no sequence grants anything to the public roles');

set local role anon;
select throws_ok('select * from public.tasks', '42501', null, 'anon cannot read tasks');
select throws_ok('select * from public.messages', '42501', null, 'anon cannot read messages');
reset role;
set local role authenticated;
select throws_ok('select * from public.tasks', '42501', null, 'a session cannot read tasks');
select throws_ok('select * from public.messages', '42501', null, 'a session cannot read messages');
reset role;

-- A grant added by mistake: Ana must reach only her own rows.
grant all on public.tasks, public.messages to authenticated;
set local role authenticated;
set local "request.jwt.claims" = '{"sub": "00000000-0000-4000-8000-00000000000a"}';

select results_eq('select title from public.tasks', array['Ana'], 'reads only her tasks');
select results_eq('select content from public.messages', array['Ana'], 'reads only her messages');
select lives_ok(
  $$insert into public.tasks (id, user_id, title, date) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'Otra', '2030-01-14')$$,
  'creates her own tasks');
select throws_ok(
  $$insert into public.tasks (id, user_id, title, date) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000b', 'Otra', '2030-01-14')$$,
  '42501', null, 'cannot create tasks of another user');
select throws_ok(
  $$insert into public.messages (user_id, role, content) values
    ('00000000-0000-4000-8000-00000000000b', 'user', 'Otra')$$,
  '42501', null, 'cannot create messages of another user');
select throws_ok(
  $$update public.tasks set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her tasks to another user');
select throws_ok(
  $$update public.messages set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her messages to another user');
update public.tasks set title = 'Changed';
update public.messages set content = 'Changed';
delete from public.tasks;
delete from public.messages;
reset role;

select results_eq('select title from public.tasks where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the tasks of another user');
select results_eq('select content from public.messages where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the messages of another user');

-- The shape of the rows.
select throws_ok(
  $$insert into public.tasks (id, user_id, title, date, status) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', 'other')$$,
  '23514', null, 'rejects an unknown status');
select lives_ok(
  $$insert into public.tasks (id, user_id, title, date, status) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', 'skipped')$$,
  'accepts a skipped task');
select throws_ok(
  $$insert into public.tasks (id, user_id, title, date, time, whole_week) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', '10:00', true)$$,
  '23514', null, 'rejects a week with a time');
select throws_ok(
  $$insert into public.tasks (id, user_id, title, date, whole_week) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-15', true)$$,
  '23514', null, 'rejects a week that does not start on Monday');
select lives_ok(
  $$insert into public.tasks (id, user_id, title, date, whole_week) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', true)$$,
  'accepts a week that starts on Monday');
select throws_ok(
  $$insert into public.messages (user_id, role, content) values
    ('00000000-0000-4000-8000-00000000000a', 'system', 'x')$$,
  '23514', null, 'rejects an unknown role');
select lives_ok(
  $$insert into public.messages (user_id, role, content, plan) values
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x', '{}')$$,
  'accepts a reply with a plan');
select throws_ok(
  $$insert into public.messages (user_id, role, content, plan) values
    ('00000000-0000-4000-8000-00000000000a', 'user', 'x', '{}')$$,
  '23514', null, 'rejects a plan in a message of the user');
select throws_ok(
  $$insert into public.messages (user_id, role, content, plan) values
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x', '[]')$$,
  '23514', null, 'rejects a plan that is not an object');
select throws_ok(
  $$insert into public.tasks (id, user_id, title, date) values
    (gen_random_uuid(), gen_random_uuid(), 'x', '2030-01-14')$$,
  '23503', null, 'rejects an owner that does not exist');

select * from finish();
rollback;
