# Progress

- **Current phase:** 1.2, Supabase: tables, migrations and RLS, with history and `delete_task`
- **Active OpenSpec change:** none
- **Last closed phase:** 1.1, task tools in memory and with tests

## Next step

Propose the change for phase 1.2 with `/opsx:propose`. It replaces `MemoryTasks` with Supabase and creates the `supabase-migration` skill described in the requirements.

## Open problems

- The GitHub Actions workflow has not run yet: the repository is not on GitHub.
- `/health` and `/chat` have no authentication, and `/chat` costs money. The API must only run locally until phase 1.3, which also decides whether `/health` stays open.
- With tools, 30 messages per day cost about 14 USD per month, measured with the evals, and history is still missing. The limit is 10 EUR: decide on prompt caching in phase 1.2.
- A task whose day or week has passed stays pending there and nobody brings it up. The nightly review (1.8) must do it.
