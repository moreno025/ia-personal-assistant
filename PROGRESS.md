# Progress

- **Current phase:** 1.11, memory of the user (RF13), approved on January 1, 2027
- **Active OpenSpec change:** `phase-1-11-user-memory`, everything written and checked locally. Only publishing it is missing
- **Last closed phase:** 1.10, coding agent harness

## Next step

Continue 1.11 with task 6.5: the pull request, the migration in the hosted database, merging, and a short test in the published app.

Afterwards: 1.12, phrase of the day (RF14), and then 2.1, the base schedule and `calculate_free_slots`. Searching everything (RF12) waits until stage 2 is finished.

## Open problems

- Phases 1.8 and 1.9 were closed by decision of the user without seeing the schedule start on its own, a review on a real night with the computer off, or its notification on the iPhone. A test notification did arrive on the locked iPhone. `vercel schedules executions list nightly.review --since 1d` shows the runs. If something fails, it is corrected in a new change, with Supabase Cron as the alternative for the schedule.
- Technical debt: the look of 1.4 is accepted as a first version, but it must get closer to the visual reference of the user, a Japanese-style planner: a richer and more detailed illustration, with small animations. The drawings must still be our own. The user confirmed it again after reviewing the settings panel of 1.6: the interface is improved later. It has no phase yet.
- The guard of the coding agent only reads the text of each command. It can miss a file that is not named, and it can block a harmless command that only mentions one.
- The login of the app is the only barrier. If it is not enough some day, add a second factor of Supabase.
- Vercel Services, which keeps the API private, is in beta. Going back to two projects would change `vercel.json`, the protection and `API_URL`.
- Deleted tasks are only hidden, but the API can still delete rows of `tasks`, because the published version needs it. When 1.8 is published, a later migration must remove that permission.
- Vercel Schedules, which starts the nightly review, is in beta. The alternative is Supabase Cron, which needs a public address for the review.
- With history and prompt caching, 30 messages per day cost about 8 USD per month, estimated from a measured conversation. The limit is 10 EUR: check it with real use. With the memories of 1.11, read only when needed, it is estimated from 8.5 to 12.3 USD. The user wants to look soon for ways to save tokens in the conversation: it has no phase yet, and the measurement in the design of 1.11 is the starting point.
- The first request after some 15 minutes without use takes about 4 seconds, because both functions have to start. The web app waits 15 for the API.
- A notification can be lost, and is never repeated. Changing `VAPID_PRIVATE_KEY` turns them off in every device: each one has to turn them on again.
- If a notification is pressed during a reply, the review is not shown until the app is loaded again.
- On the free plan, Supabase pauses the hosted database after about a week with little activity; it is restored from the dashboard.
- The local database accepts connections from the whole network. The firewall rule of the README closes it on Windows.
- A plan is stored in `messages.plan` with the shape of its class. If that shape changes, the old ones must still be readable, or the conversation will not load.
