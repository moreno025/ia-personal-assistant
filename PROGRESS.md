# Progress

- **Current phase:** 1.4, chat in Next.js with streaming
- **Active OpenSpec change:** none
- **Last closed phase:** 1.3, login and single-user access

## Next step

The UX and UI are decided: see the decisions of 2026-12-30 in `docs/decisions.md`.

Propose the change for phase 1.4 with `/opsx:propose`. It creates `web/` with the login screen (email and password), which keeps and renews the session, and the chat with streaming. Decide how the web app calls the API and what is shown if a streamed reply fails halfway.

## Open problems

- The GitHub Actions workflow has not run yet, including its `database` job: the repository is not on GitHub.
- The API requires a session but is not deployed yet: Vercel Authentication, the second barrier, arrives in 1.7. Check then the size of `cryptography`.
- The nightly review (1.8) is started by a cron, which has no session: decide how it enters.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- A task whose day or week has passed stays pending there and nobody brings it up. The nightly review (1.8) must do it.
- The hosted database still has only invented data. On the free plan, Supabase pauses it after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
