# Progress

- **Current phase:** 1.8, nightly review
- **Active OpenSpec change:** `phase-1-8-nightly-review`
- **Last closed phase:** 1.7, deployment, PWA and notice of a new version

## Next step

Continue the tasks of the active change. The minimal schedule is published and reaches the database; 1.4 still needs a run on its own.

## Open problems

- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. The user confirmed it again after reviewing the settings panel of 1.6: the interface is improved later. It has no phase yet.
- The login of the app is the only barrier. If it is not enough some day, add a second factor of Supabase.
- Vercel Services, which keeps the API private, is in beta. Going back to two projects would change `vercel.json`, the protection and `API_URL`.
- The nightly review (1.8) is started by a cron, which has no session, and the API has no public address: decide its public path. It must be an explicit exception in `web/deployment.test.ts`.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- The first request after some 15 minutes without use takes about 4 seconds, because both functions have to start. The web app waits 15 for the API.
- The panel shows the overdue tasks, but nobody brings them up if the user does not open it. The nightly review (1.8) must do it.
- On the free plan, Supabase pauses the hosted database after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
- A plan is stored in `messages.plan` with the shape of its class. If that shape changes, the old ones must still be readable, or the conversation will not load.
