# Progress

- **Current phase:** 1.6, language of the assistant and of the interface, practice mode and casualness
- **Active OpenSpec change:** none
- **Last closed phase:** 1.5, tasks and agenda dashboard, and `plan_day`

## Next step

Propose phase 1.6.

## Open problems

- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. It has no phase yet.
- The GitHub Actions workflow has not run yet, including its `database` job: the repository is not on GitHub.
- The API requires a session but is not deployed yet: Vercel Authentication, the second barrier, arrives in 1.7. Check then the size of `cryptography`.
- Streaming, and finishing a reply after the browser disconnects, are only checked locally. Check both on Vercel in 1.7, and the streaming on an iPhone.
- The nightly review (1.8) is started by a cron, which has no session: decide how it enters.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- The panel shows the overdue tasks, but nobody brings them up if the user does not open it. The nightly review (1.8) must do it.
- The hosted database still has only invented data. On the free plan, Supabase pauses it after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
- A plan is stored in `messages.plan` with the shape of its class. If that shape changes, the old ones must still be readable, or the conversation will not load.
