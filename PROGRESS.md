# Progress

- **Current phase:** 1.8, nightly review
- **Active OpenSpec change:** `phase-1-8-nightly-review`
- **Last closed phase:** 1.7, deployment, PWA and notice of a new version

## Next step

The code of the active change is finished. It works with the local database, and its migration is applied to the hosted one. Missing: a run of the schedule on its own (1.4), the second pull request (8.5) and the first real night (8.6).

## Open problems

- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. The user confirmed it again after reviewing the settings panel of 1.6: the interface is improved later. It has no phase yet.
- The login of the app is the only barrier. If it is not enough some day, add a second factor of Supabase.
- Vercel Services, which keeps the API private, is in beta. Going back to two projects would change `vercel.json`, the protection and `API_URL`.
- Deleted tasks are only hidden, but the API can still delete rows of `tasks`, because the published version needs it. When 1.8 is published, a later migration must remove that permission.
- Vercel Schedules, which starts the nightly review, is in beta. The alternative is Supabase Cron, which needs a public address for the review.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- The first request after some 15 minutes without use takes about 4 seconds, because both functions have to start. The web app waits 15 for the API.
- The nightly review is only seen when the user opens the app: there are no notifications yet.
- On the free plan, Supabase pauses the hosted database after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
- A plan is stored in `messages.plan` with the shape of its class. If that shape changes, the old ones must still be readable, or the conversation will not load.
