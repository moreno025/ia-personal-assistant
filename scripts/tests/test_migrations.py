import pytest

from migrations import Finding, find_destructive


@pytest.mark.parametrize(
    "sql",
    [
        "drop table public.tasks;",
        "DROP TABLE IF EXISTS public.tasks;",
        "drop\n  table public.tasks",
        "drop schema private cascade;",
        "alter table public.tasks drop column old_date;",
        "alter table public.tasks drop old_date;",
        "alter table public.tasks drop if exists old_date;",
        "alter table public.tasks drop constraint a, drop column old_date;",
        "truncate public.tasks;",
        "truncate table public.tasks;",
        "delete from public.tasks;",
        "delete from tasks using (select id from old where id = 1) as o;",
        "with a as (delete from tasks returning id) select id from a where id = 1;",
        "update public.tasks set status = 'done';",
        "update only public.tasks as t set status = 'done';",
        "alter table public.tasks disable row level security;",
        "create function f() returns void as $$ begin delete from tasks; end $$;",
    ],
)
def test_destructive_statements_are_found(sql: str) -> None:
    assert len(find_destructive(sql)) == 1


@pytest.mark.parametrize(
    "sql",
    [
        "create table a (id uuid references b (id) on delete cascade);",
        "create table a (id uuid references b (id) on update set null);",
        "grant select, insert, update, delete on public.tasks to service_role;",
        "revoke truncate on public.tasks from anon;",
        "alter table public.tasks drop constraint tasks_status_check;",
        "alter table public.tasks alter column day drop not null;",
        "alter table public.tasks alter column day drop default;",
        "delete from public.tasks where status = 'skipped';",
        "update public.tasks set status = 'done' where id = 1;",
        "insert into a values (1) on conflict (id) do update set id = 1;",
        "create policy p on public.tasks for update using (true);",
        "-- drop table public.tasks;\nselect 1;",
        "/* drop table\n public.tasks; */ select 1;",
        "comment on table public.tasks is 'never; drop table it''s used';",
        "alter table public.tasks enable row level security;",
        "",
    ],
)
def test_harmless_statements_are_accepted(sql: str) -> None:
    assert find_destructive(sql) == []


def test_the_line_of_the_problem_is_given() -> None:
    sql = "select 1;\n\n-- a comment; with a semicolon\nalter table a\n  drop column b;"
    assert find_destructive(sql) == [Finding(5, "deletes a column")]


def test_a_written_reason_is_accepted() -> None:
    sql = "select 1;\n-- destructive: replaced by planned_on\ndrop table old;"
    assert find_destructive(sql) == []


@pytest.mark.parametrize(
    "comment",
    ["-- destructive:", "-- destructive:   ", "-- destructive", "-- old table"],
)
def test_a_comment_without_a_reason_is_not_enough(comment: str) -> None:
    assert len(find_destructive(f"{comment}\ndrop table old;")) == 1


def test_a_reason_only_covers_the_next_statement() -> None:
    sql = "-- destructive: not used\ndrop table a;\ndrop table b;"
    assert find_destructive(sql) == [Finding(3, "deletes a table or a schema")]
