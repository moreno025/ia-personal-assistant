# Progress

- **Current phase:** 1.4, chat in Next.js with streaming
- **Active OpenSpec change:** `phase-1-4-web-chat`, approved; groups 1 to 6 of 7 are done
- **Last closed phase:** 1.3, login and single-user access

## Next step

The UX and UI are decided: see the decisions of 2026-12-30 in `docs/decisions.md`.

Continue with group 7 of `phase-1-4-web-chat`, the final check. Start with task 7.1.

## Open problems

- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. It has no phase yet.
- The GitHub Actions workflow has not run yet, including its `database` job: the repository is not on GitHub.
- The API requires a session but is not deployed yet: Vercel Authentication, the second barrier, arrives in 1.7. Check then the size of `cryptography`.
- The nightly review (1.8) is started by a cron, which has no session: decide how it enters.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- A task whose day or week has passed stays pending there and nobody brings it up. The nightly review (1.8) must do it.
- The hosted database still has only invented data. On the free plan, Supabase pauses it after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
