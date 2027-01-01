---
name: supabase-migration
description: Create or change a table, policy or any other part of the database structure with a Supabase migration, test it locally and apply it to the hosted project.
---

# Supabase migration

The user runs every command that touches a database, local or hosted. Give them the commands, say what each one does and what they should see, and wait for the result. Example to follow: `supabase/migrations/20261222202837_create_tasks_and_messages.sql`.

## 1. Before writing SQL

- Check that the change is in the specs of the active OpenSpec change. Create only the tables that its phase uses.
- Never edit a migration that is already in the hosted database: correct it with a new one. `npx supabase@3.7.0 migration list --remote` shows them.
- Check the breaking changes in <https://supabase.com/changelog.md>.

## 2. Write it

Create the file with `npx supabase@3.7.0 migration new NAME`, which gives it its date. It only creates a file. Without an interactive terminal it waits for SQL in the standard input: close it with `< /dev/null`.

Every table needs:

- `user_id uuid not null references auth.users (id) on delete cascade` and `created_at timestamptz not null default now()`.
- The user in the primary key if the API saves rows with an id that it receives. Otherwise, saving could overwrite the row of another user.
- An index that starts with `user_id`, for its usual query.
- Checks for the shape of a row. The limits of the business stay in `domain/`.
- `enable row level security`, `revoke all` from `anon`, `authenticated` and `service_role`, and a grant to `service_role` with only the operations that the API uses. Revoke the sequences from the public roles too.
- A policy for `authenticated` with `(select auth.uid()) = user_id` in `using` and in `with check`.

If a statement deletes data or turns off the access rules, tell the user what is lost and write the reason in the line above. Without it, the checks fail:

```sql
-- destructive: replaced by planned_on in the previous migration
alter table public.tasks drop column old_date;
```

Views need `security_invoker = true`. Avoid `security definer` functions.

## 3. Test it

- Apply it to the local database: `npx supabase@3.7.0 migration up`.
- Add to `supabase/tests/access.test.sql` that the public roles are rejected, that a user cannot reach rows of another one even with a grant, and each check. Update the number in `plan`.
- Run the same behavior tests for the memory adapter and the Supabase one, and test that the rows of another user cannot be read, changed or deleted.
- Check everything: `uv run --project api python scripts/check.py --database`.

`db reset` deletes the local data: warn about it before suggesting it.

## 4. Apply it to the hosted database

Only when the feature that uses it works locally. The credentials are typed in the terminal of the user, never in the conversation.

1. Once per machine: `npx supabase@3.7.0 login` and `npx supabase@3.7.0 link --project-ref REF`.
2. See what is pending: `npx supabase@3.7.0 migration list --remote`.
3. Apply it: `npx supabase@3.7.0 db push --remote`. It asks for confirmation.
4. Repeat step 2 and check the security advisors in the dashboard.
