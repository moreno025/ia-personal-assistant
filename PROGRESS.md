# Progress

- **Current phase:** 1.3, login and single-user access
- **Active OpenSpec change:** none
- **Last closed phase:** 1.2, Supabase with history and `delete_task`

## Next step

Propose the change for phase 1.3 with `/opsx:propose`. Without a valid session, the endpoints must return 401 or 403. The API now takes the user from `USER_ID`: decide how it relates to the session.

## Open problems

- The GitHub Actions workflow has not run yet, including its `database` job: the repository is not on GitHub.
- `/health` and `/chat` have no authentication, and `/chat` costs money. The API must only run locally until phase 1.3, which also decides whether `/health` stays open.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- A task whose day or week has passed stays pending there and nobody brings it up. The nightly review (1.8) must do it.
- The hosted database only has invented data until there is a login. On the free plan, Supabase pauses it after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
