# Progress

- **Current phase:** 1.9, push notifications
- **Active OpenSpec change:** `phase-1-9-push-notifications`
- **Last closed phase:** 1.8, nightly review

## Next step

Continue applying `phase-1-9-push-notifications`, approved on January 1, 2027, from task 5.6. Groups 1 to 4, the code, and 5.1 to 5.5 are done: the hosted database and Vercel are ready.

## Open problems

- Phase 1.8 was closed by decision of the user without seeing the schedule start on its own (1.4) or a review on a real night with the computer off (8.6). `vercel schedules executions list nightly.review --since 1d` shows the runs. If it fails, it is corrected in a new change, with Supabase Cron as the alternative. Task 5.8 of phase 1.9 depends on it.
- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. The user confirmed it again after reviewing the settings panel of 1.6: the interface is improved later. It has no phase yet.
- The login of the app is the only barrier. If it is not enough some day, add a second factor of Supabase.
- Vercel Services, which keeps the API private, is in beta. Going back to two projects would change `vercel.json`, the protection and `API_URL`.
- Deleted tasks are only hidden, but the API can still delete rows of `tasks`, because the published version needs it. When 1.8 is published, a later migration must remove that permission.
- Vercel Schedules, which starts the nightly review, is in beta. The alternative is Supabase Cron, which needs a public address for the review.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use.
- The first request after some 15 minutes without use takes about 4 seconds, because both functions have to start. The web app waits 15 for the API.
- A notification can be lost, and is never repeated. Changing `VAPID_PRIVATE_KEY` turns them off in every device: each one has to turn them on again.
- If a notification is pressed during a reply, the review is not shown until the app is loaded again.
- On the free plan, Supabase pauses the hosted database after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
- A plan is stored in `messages.plan` with the shape of its class. If that shape changes, the old ones must still be readable, or the conversation will not load.
