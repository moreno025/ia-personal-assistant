begin;
create extension if not exists pgtap with schema extensions;
select plan(95);

insert into auth.users (id, email) values
  ('00000000-0000-4000-8000-00000000000a', 'ana@example.com'),
  ('00000000-0000-4000-8000-00000000000b', 'blas@example.com');
insert into public.tasks (id, user_id, title, date) values
  ('10000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-00000000000a', 'Ana', '2030-01-14'),
  ('10000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000b', 'Blas', '2030-01-14');
insert into public.messages (user_id, role, content) values
  ('00000000-0000-4000-8000-00000000000a', 'user', 'Ana'),
  ('00000000-0000-4000-8000-00000000000b', 'user', 'Blas');
insert into public.settings (user_id, language, practice, levels, casualness) values
  ('00000000-0000-4000-8000-00000000000a', 'en', true, '{"en": "B1"}', 'buddy'),
  ('00000000-0000-4000-8000-00000000000b', 'fr', true, '{"fr": "A1"}', 'formal');
insert into public.reviews (user_id, date, done, pending, overdue, reasons) values
  ('00000000-0000-4000-8000-00000000000a', '2030-01-14', '[]', '[]', '[]', 'Ana'),
  ('00000000-0000-4000-8000-00000000000b', '2030-01-14', '[]', '[]', '[]', 'Blas');
insert into public.push_subscriptions (user_id, endpoint, p256dh, auth, language) values
  ('00000000-0000-4000-8000-00000000000a', 'https://push.example.com/ana', 'x', 'x', 'es'),
  ('00000000-0000-4000-8000-00000000000b', 'https://push.example.com/blas', 'x', 'x', 'es');
insert into public.memories (id, user_id, kind, content) values
  ('20000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-00000000000a', 'taste', 'Ana'),
  ('20000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000b', 'taste', 'Blas');
insert into public.phrases (id, user_id, text) values
  ('30000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-00000000000a', 'Ana'),
  ('30000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000b', 'Blas');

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
select throws_ok('select * from public.settings', '42501', null, 'anon cannot read settings');
select throws_ok('select * from public.reviews', '42501', null, 'anon cannot read reviews');
select throws_ok('select * from public.push_subscriptions', '42501', null, 'anon cannot read devices');
select throws_ok('select * from public.memories', '42501', null, 'anon cannot read memories');
select throws_ok('select * from public.phrases', '42501', null, 'anon cannot read phrases');
reset role;
set local role authenticated;
select throws_ok('select * from public.tasks', '42501', null, 'a session cannot read tasks');
select throws_ok('select * from public.messages', '42501', null, 'a session cannot read messages');
select throws_ok('select * from public.settings', '42501', null, 'a session cannot read settings');
select throws_ok('select * from public.reviews', '42501', null, 'a session cannot read reviews');
select throws_ok('select * from public.push_subscriptions', '42501', null, 'a session cannot read devices');
select throws_ok('select * from public.memories', '42501', null, 'a session cannot read memories');
select throws_ok('select * from public.phrases', '42501', null, 'a session cannot read phrases');
reset role;

-- A grant added by mistake: Ana must reach only her own rows.
grant all on public.tasks, public.messages, public.settings, public.reviews,
  public.push_subscriptions, public.memories, public.phrases to authenticated;
set local role authenticated;
set local "request.jwt.claims" = '{"sub": "00000000-0000-4000-8000-00000000000a"}';

select results_eq('select title from public.tasks', array['Ana'], 'reads only her tasks');
select results_eq('select content from public.messages', array['Ana'], 'reads only her messages');
select results_eq('select language from public.settings', array['en'], 'reads only her settings');
select results_eq('select reasons from public.reviews', array['Ana'], 'reads only her reviews');
select results_eq('select endpoint from public.push_subscriptions',
  array['https://push.example.com/ana'], 'reads only her devices');
select results_eq('select content from public.memories', array['Ana'], 'reads only her memories');
select results_eq('select text from public.phrases', array['Ana'], 'reads only her phrases');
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
select throws_ok(
  $$insert into public.settings (user_id, language, practice, levels, casualness) values
    (gen_random_uuid(), 'es', false, '{}', 'buddy')$$,
  '42501', null, 'cannot create settings of another user');
select throws_ok(
  $$update public.settings set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her settings to another user');
select throws_ok(
  $$insert into public.reviews (user_id, date, done, pending, overdue) values
    ('00000000-0000-4000-8000-00000000000b', '2030-01-15', '[]', '[]', '[]')$$,
  '42501', null, 'cannot create reviews of another user');
select throws_ok(
  $$update public.reviews set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her reviews to another user');
select throws_ok(
  $$insert into public.push_subscriptions (user_id, endpoint, p256dh, auth, language) values
    ('00000000-0000-4000-8000-00000000000b', 'https://push.example.com/other', 'x', 'x', 'es')$$,
  '42501', null, 'cannot create devices of another user');
select throws_ok(
  $$update public.push_subscriptions set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her devices to another user');
select throws_ok(
  $$insert into public.memories (id, user_id, kind, content) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000b', 'taste', 'Otra')$$,
  '42501', null, 'cannot create memories of another user');
select throws_ok(
  $$update public.memories set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her memories to another user');
select throws_ok(
  $$insert into public.phrases (id, user_id, text) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000b', 'Otra')$$,
  '42501', null, 'cannot create phrases of another user');
select throws_ok(
  $$update public.phrases set user_id = '00000000-0000-4000-8000-00000000000b'$$,
  '42501', null, 'cannot give her phrases to another user');
update public.tasks set title = 'Changed';
update public.messages set content = 'Changed';
update public.settings set language = 'it';
update public.reviews set reasons = 'Changed';
update public.push_subscriptions set language = 'en';
update public.memories set content = 'Changed';
update public.phrases set text = 'Changed';
delete from public.tasks;
delete from public.messages;
delete from public.settings;
delete from public.reviews;
delete from public.push_subscriptions;
delete from public.memories;
delete from public.phrases;
reset role;

select results_eq('select title from public.tasks where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the tasks of another user');
select results_eq('select content from public.messages where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the messages of another user');
select results_eq('select language from public.settings where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['fr'], 'cannot change or delete the settings of another user');
select results_eq('select reasons from public.reviews where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the reviews of another user');
select results_eq('select language from public.push_subscriptions where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['es'], 'cannot change or delete the devices of another user');
select results_eq('select content from public.memories where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the memories of another user');
select results_eq('select text from public.phrases where user_id = ''00000000-0000-4000-8000-00000000000b''',
  array['Blas'], 'cannot change or delete the phrases of another user');
select is(
  has_table_privilege('service_role', 'public.settings', 'select')
    and has_table_privilege('service_role', 'public.settings', 'insert')
    and has_table_privilege('service_role', 'public.settings', 'update')
    and not has_table_privilege('service_role', 'public.settings', 'delete'),
  true, 'the API reads and saves settings, but does not delete them');
select is(
  has_table_privilege('service_role', 'public.reviews', 'select')
    and has_table_privilege('service_role', 'public.reviews', 'insert')
    and has_column_privilege('service_role', 'public.reviews', 'reasons', 'update')
    and not has_table_privilege('service_role', 'public.reviews', 'delete'),
  true, 'the API reads and saves reviews, but does not delete them');
select is(
  (select array_agg(column_name::text) from information_schema.column_privileges
    where table_schema = 'public' and table_name = 'reviews'
      and grantee = 'service_role' and privilege_type = 'UPDATE'),
  array['reasons'], 'the API only changes the reasons of a review');
select is(
  has_table_privilege('service_role', 'public.push_subscriptions', 'select')
    and has_table_privilege('service_role', 'public.push_subscriptions', 'insert')
    and has_table_privilege('service_role', 'public.push_subscriptions', 'update')
    and has_table_privilege('service_role', 'public.push_subscriptions', 'delete'),
  true, 'the API reads, saves and deletes devices');
select is(
  has_table_privilege('service_role', 'public.memories', 'select')
    and has_table_privilege('service_role', 'public.memories', 'insert')
    and has_table_privilege('service_role', 'public.memories', 'delete'),
  true, 'the API reads, saves and deletes memories');
select is(
  (select array_agg(column_name::text order by column_name::text)
    from information_schema.column_privileges
    where table_schema = 'public' and table_name = 'memories'
      and grantee = 'service_role' and privilege_type = 'UPDATE'),
  array['content', 'kind', 'reason', 'updated_at'],
  'the API cannot change the owner or the identifier of a memory');
select is(
  has_table_privilege('service_role', 'public.phrases', 'select')
    and has_table_privilege('service_role', 'public.phrases', 'insert')
    and has_table_privilege('service_role', 'public.phrases', 'delete'),
  true, 'the API reads, saves and deletes phrases');
select is(
  (select array_agg(column_name::text order by column_name::text)
    from information_schema.column_privileges
    where table_schema = 'public' and table_name = 'phrases'
      and grantee = 'service_role' and privilege_type = 'UPDATE'),
  array['author', 'author_en', 'shown_on', 'text', 'text_en', 'work', 'work_en'],
  'the API cannot change the owner or the identifier of a phrase');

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
select lives_ok(
  $$insert into public.settings (user_id, language, practice, levels, casualness) values
    ('00000000-0000-4000-8000-00000000000a', 'it', false, '{}', 'unfiltered')$$,
  'accepts settings without levels');
select throws_ok(
  $$insert into public.settings (user_id, language, practice, levels, casualness) values
    ('00000000-0000-4000-8000-00000000000a', 'it', false, '{}', 'buddy')$$,
  '23505', null, 'rejects a second row for the same user');
select throws_ok(
  $$update public.settings set language = 'de'$$,
  '23514', null, 'rejects an unknown language');
select throws_ok(
  $$update public.settings set casualness = 'other'$$,
  '23514', null, 'rejects an unknown casualness');
select throws_ok(
  $$update public.settings set levels = '[]'$$,
  '23514', null, 'rejects levels that are not an object');

-- What the nightly review needs.
select lives_ok(
  $$insert into public.reviews (user_id, date, done, pending, overdue) values
    ('00000000-0000-4000-8000-00000000000a', '2030-01-15', '[]', '[{}]', '[]')$$,
  'accepts a review without reasons');
select throws_ok(
  $$insert into public.reviews (user_id, date, done, pending, overdue) values
    ('00000000-0000-4000-8000-00000000000a', '2030-01-15', '[]', '[]', '[]')$$,
  '23505', null, 'rejects a second review of the same day');
select throws_ok(
  $$update public.reviews set done = '{}'$$,
  '23514', null, 'rejects completed tasks that are not a list');
select throws_ok(
  $$update public.reviews set pending = '{}'$$,
  '23514', null, 'rejects undone tasks that are not a list');
select throws_ok(
  $$update public.reviews set overdue = '{}'$$,
  '23514', null, 'rejects overdue tasks that are not a list');
select lives_ok(
  $$insert into public.messages (user_id, role, content, review_date) values
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x', '2030-01-15')$$,
  'accepts the message of a review');
select throws_ok(
  $$insert into public.messages (user_id, role, content, review_date) values
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x', '2030-01-15')$$,
  '23505', null, 'rejects a second message for the same review');
select lives_ok(
  $$insert into public.messages (user_id, role, content, review_date) values
    ('00000000-0000-4000-8000-00000000000b', 'assistant', 'x', '2030-01-15')$$,
  'accepts the message of another user for the same day');
select throws_ok(
  $$insert into public.messages (user_id, role, content, review_date) values
    ('00000000-0000-4000-8000-00000000000a', 'user', 'x', '2030-01-16')$$,
  '23514', null, 'rejects a review written by the user');

-- The devices that receive notifications.
select lives_ok(
  $$insert into public.push_subscriptions (user_id, endpoint, p256dh, auth, language) values
    ('00000000-0000-4000-8000-00000000000a', 'https://push.example.com/new', 'x', 'x', 'en')$$,
  'accepts a device that was never notified');
select throws_ok(
  $$insert into public.push_subscriptions (user_id, endpoint, p256dh, auth, language) values
    ('00000000-0000-4000-8000-00000000000a', 'https://push.example.com/new', 'x', 'x', 'es')$$,
  '23505', null, 'rejects the same device twice');
select lives_ok(
  $$insert into public.push_subscriptions (user_id, endpoint, p256dh, auth, language) values
    ('00000000-0000-4000-8000-00000000000b', 'https://push.example.com/new', 'x', 'x', 'es')$$,
  'accepts the same device for another user');
select throws_ok(
  $$update public.push_subscriptions set language = 'fr'$$,
  '23514', null, 'rejects a language that the interface does not have');
select throws_ok(
  $$update public.push_subscriptions set endpoint = 'http://push.example.com/' || id$$,
  '23514', null, 'rejects an address that is not secure');

-- What the assistant remembers.
select throws_ok(
  $$insert into public.memories (id, user_id, kind, content) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'other', 'x')$$,
  '23514', null, 'rejects an unknown kind of memory');
select lives_ok(
  $$insert into public.memories (id, user_id, kind, content) values
    ('20000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000a', 'wish', 'x')$$,
  'accepts the identifier of a memory of another user');
select lives_ok(
  $$insert into public.messages (user_id, role, content, asks_to_remember) values
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x', true)$$,
  'accepts a reply that asks to remember something');
select throws_ok(
  $$insert into public.messages (user_id, role, content, asks_to_remember) values
    ('00000000-0000-4000-8000-00000000000a', 'user', 'x', true)$$,
  '23514', null, 'rejects a message of the user that asks to remember something');

-- The phrases and their versions.
select lives_ok(
  $$insert into public.phrases (id, user_id, text, text_en, author_en, work_en) values
    ('30000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-00000000000a', 'x', 'x', 'x', 'x')$$,
  'accepts both versions, and the identifier of a phrase of another user');
select throws_ok(
  $$insert into public.phrases (id, user_id, text, author_en) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', 'x')$$,
  '23514', null, 'rejects an English author without its text');
select throws_ok(
  $$insert into public.phrases (id, user_id, text, work_en) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', 'x')$$,
  '23514', null, 'rejects an English work without its text');

-- The rows that the previous version writes, without the new columns.
select results_eq(
  $$select review_time from public.settings
    where user_id = '00000000-0000-4000-8000-00000000000a'$$,
  array['22:30'::time], 'settings saved without a time are reviewed at 22:30');
select lives_ok(
  $$insert into public.messages (user_id, role, content) values
    ('00000000-0000-4000-8000-00000000000a', 'user', 'x'),
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x'),
    ('00000000-0000-4000-8000-00000000000a', 'assistant', 'x')$$,
  'accepts any number of messages that are not a review');
select results_eq(
  $$select asks_to_remember from public.messages
    where user_id = '00000000-0000-4000-8000-00000000000b' and content = 'Blas'$$,
  array[false], 'messages saved without the column do not ask to remember');
select lives_ok(
  $$insert into public.tasks (id, user_id, title, date, status) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', 'done')$$,
  'accepts a completed task without its instant');
select lives_ok(
  $$insert into public.tasks (id, user_id, title, date, status, closed_at) values
    (gen_random_uuid(), '00000000-0000-4000-8000-00000000000a', 'x', '2030-01-14', 'pending', now())$$,
  'accepts a task set back to pending that keeps its instant');

select * from finish();
rollback;
