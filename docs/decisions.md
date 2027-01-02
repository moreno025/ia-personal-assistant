# Decisions

Project-wide decisions, newest last. Decisions of a single change live in its `design.md`.

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-12-22 | One repository for the API, the web app and the database | One change can touch all of them, with one memory and one set of specs |
| 2026-12-22 | The adapter folders are `inbound/` and `outbound/`, not `in/` and `out/` | `in` is a reserved word in Python and cannot be imported |
| 2026-12-22 | `uv` manages Python and its dependencies | It locks exact versions, like npm does with `package-lock.json` |
| 2026-12-22 | `mypy` in strict mode checks the types | The project starts from scratch, so strictness is cheap now |
| 2026-12-22 | Everything in the repository is in English: files, names, code, comments, specs and commits | It will be a public GitHub repository. The app interface and the conversations with the user stay in Spanish |
| 2026-12-22 | The AI model costs 10 EUR per month at most | It is a personal project. The provider is chosen in phase 0.3, with current prices and this limit |
| 2026-12-22 | Only `api/main.py` reads the configuration, and passes each part what it needs | Use cases and adapters can be tested without environment variables |
| 2026-12-22 | A required variable has no default: the API does not start without it | An oversight is noticed at startup, not in the middle of a request |
| 2026-12-22 | The interactive documentation is not available in production | The app is private and does not need to describe its endpoints to anyone else |
| 2026-12-22 | The model provider is Anthropic, with Claude Sonnet 5.6 (`claude-sonnet-5-6`) | It fits a personal assistant and the monthly limit for now; the model changes with `CHAT_MODEL`, and the cost is reviewed with real token counts |
| 2026-12-22 | The log never contains messages, replies or keys, only token counts and errors | The conversations are private |
| 2026-12-22 | Tasks store the date and time of the user's calendar; instants, such as creation dates, are stored in UTC | "Dentist at 10" must stay at 10 when the clocks change, and a task without time is a day, not an instant |
| 2026-12-22 | `api/evals/run.py` also reads the configuration, besides `api/main.py` | It is a second entry point: it uses the real model with invented tasks |
| 2026-12-22 | `delete_task` moves from phase 1.1 to 1.2 | It needs a confirmation, and the assistant does not remember the previous message until then |
| 2026-12-22 | The code shows the existing tasks and the model decides whether a new one is repeated | Only the model compares meanings, but an instruction to look first can be ignored |
| 2026-12-22 | A task can be for a day or for any day of a week, from Monday to Sunday. Without a day, it is for the current week | Writing something down must not require deciding the day |
| 2026-12-22 | There are two Supabase databases with the same migrations: a local one, for development and tests, and a hosted one | Tests and mistakes never touch the real data |
| 2026-12-22 | The API uses the secret key of Supabase and its adapters filter every request by the user. The public roles have no access to any table | The key ignores RLS, but it is simple, fits Vercel and works without a session, which the cron needs. Only the API touches the data, so its rules are in one place |
| 2026-12-22 | The code enforces the confirmation before deleting: only the next message can confirm it | The model interprets whether the user agrees, but its mistake must not be enough to delete something |
| 2026-12-22 | All messages are stored and the model receives the last 20 | It is enough to follow a conversation and keeps the cost within the limit |
| 2026-12-22 | The API checks the signature of each session with the public keys of Supabase, instead of asking Supabase | It is fast and does not depend on Supabase for every request. A token already issued works until it expires: 15 minutes in the hosted project |
| 2026-12-22 | The user signs in with email and password, and only the user in `USER_ID` can enter | It works the same in every device and does not depend on receiving emails. A valid session of another account is not enough |
| 2026-12-22 | `GET /health` is the only endpoint without a session, and a test fails if another one is open | It tells whether the API is running, without data or cost |
| 2026-12-22 | `api/get_token.py` also reads the configuration, as a third entry point | It signs in to the same project as the API, without more variables |
| 2026-12-30 | The look is an original Japanese-style landscape: a pond, mountains and a cherry tree. Titles use a serif typeface and the rest a sans-serif one | It must feel calm, not like an office tool. The repository is public, so the drawings are our own |
| 2026-12-30 | There are two themes at first, chosen by the user: Pond, light and green with pink details, and Snow, dark. Colors are CSS variables | They cover light and dark. Another theme is new values, not new screens |
| 2026-12-30 | On the phone, the app opens in the chat, with the landscape and the greeting above. Tabs at the bottom arrive with their content: Chat, Today, Garden and More | Talking is the fastest way to use it on the phone, and an empty tab is of no use |
| 2026-12-30 | On the desktop, the center is the landscape and, from 1.5, the day. The chat is closed and a button opens it on the right | The chat is a tool of the app there, not its center. Until 1.5 the center only has the landscape and the greeting |
| 2026-12-30 | The assistant saves what the user says and the screens are for seeing and correcting it | Many kinds of data fit in a few sections |
| 2026-12-30 | The provisional avatar is a koi that lives in the pond and moves while the assistant thinks | It fits the landscape, and phase 3.3 can replace it without redoing the screens |
| 2026-12-30 | A reply that is cut off stays visible, marked as incomplete, with a retry button. When the session expires, the draft is kept. Deleting asks with two buttons that name the action | The user never loses text or mistakes a partial reply for a complete one |
| 2026-12-30 | The interface will be in Spanish and English, chosen separately from the language of the assistant. Its texts are in one place from 1.4 and English arrives in 1.6 | The user can practice a language without changing the app. Collecting the texts later would mean reviewing every screen |
| 2026-12-30 | `POST /chat` answers with a stream of JSON events, one per line. Once a message is accepted the status is 200 and a failure is the last event | The first words are seen at once, and the web app has only one way to know that a reply failed |
| 2026-12-30 | A message that has started is processed to the end and stored, even if the client disconnects | Locking the phone must not leave a task saved without its reply in the conversation |
| 2026-12-30 | The web app keeps the session in cookies that the code of the page cannot read, and only its server uses Supabase and the token | Code injected in the page could not take the session away. The page does not know the address of the API either |
| 2026-12-30 | The web app only deletes a session that Supabase or the API rejects. If Supabase does not respond in 5 seconds, the answer is "not available" and the session stays | A temporary failure must not force the user to sign in again |
| 2026-12-30 | The checks and the build use invented configuration, written in `scripts/check.py` and in the workflow | The configuration is always validated, without secrets and without depending on the local file |
| 2026-12-31 | The panel shows one day, with arrows to change it. Tasks are created and edited in a form | It is the simplest view that works on the phone and on the desktop. Weeks, months and dragging can come later |
| 2026-12-31 | A plan only gives a time to tasks that have none, between 9:00 and 21:00 unless the user says otherwise | An appointment must not move by mistake. The usual schedule of the user arrives in 2.1 |
| 2026-12-31 | A plan is shown as a card with two buttons, and what is saved is exactly what was shown. Only the next message can confirm it | The same protection as deleting: the mistake of the model must not be enough to change the day |
| 2026-12-31 | A task can be skipped: it was not done and will not be, but it is kept | Deleting it would hide from the weekly analysis (2.4) what was not done |
| 2026-12-31 | Overdue tasks have their own list, to complete, move, skip or delete them. The nightly review (1.8) will ask about them | A task whose day has passed must not be forgotten. The question needs the cron and the notifications |
| 2026-12-31 | There can be up to 20 evals instead of 15 | The new tools need their own cases, and the current ones have found real mistakes |
| 2026-12-31 | The assistant can reply in Spanish, English, French or Italian, and keeps a level for each practiced language. The user practices English now, and French and Italian later | Going back to a language must not ask for the level again |
| 2026-12-31 | Corrections go at the end of the reply, apart from the rest, 2 at most and explained in Spanish | They must not interrupt the conversation, and the explanation has to be understood at any level |
| 2026-12-31 | The casualness is buddy at first. Unfiltered can swear about the situation, but never insults the user, and delicate matters soften any level | It changes the words, never the honesty or the confirmations |
| 2026-12-31 | The preferences of the assistant are in the database, and the theme and the language of the interface in cookies of each browser | The API needs the first ones in every message, and the login needs the others before there is a session |
| 2026-12-31 | A settings panel, opened from the bar, gathers every preference and the button to sign out | They are used little, and the bar and the chat stay free for the rest |
| 2026-12-31 | There can be up to 26 evals instead of 20 | The language, the corrections and the settings need their own cases |
| 2026-12-31 | The web app and the API are published together, as one Vercel project in Dublin, and the API has no public address | The database is in Ireland, both parts always have the same version, and nobody can call the API from the internet. In exchange, the web server has the keys of the API in its environment, although it does not read them |
| 2026-12-31 | The login of the app is the only barrier in the main address. Vercel Authentication in production is discarded | The user prefers to sign in once. Sign-up is disabled, the API only accepts its user and is not on the internet. In exchange, the password must be long and unique |
| 2026-12-31 | Each change that reaches `main` is published on its own, `main` only accepts pull requests with the checks passed, and the other branches are not published | Nothing without checks reaches the user, and there is only one hosted database |
| 2026-12-31 | An open app says that there is a newer version and offers to update, without reloading on its own | An installed app can stay open for days, and a reload could interrupt a reply |
| 2026-12-31 | The clock of the nightly review is Vercel Schedules, which runs the private service `api/cron.py`, instead of Supabase Cron | The API keeps having no public address and there is no new secret. In exchange, it is in beta and can start up to 15 minutes late. Supabase Cron, with a public path and its own secret, is the alternative |
| 2026-12-31 | The review is at 22:30 by default, and the user can choose any quarter of an hour from 18:00 to 23:00 | The day is almost over, and there is time left to try again on the same day if something fails |
| 2026-12-31 | The review of the day is saved on its own, without waiting for the answer of the user. Telling why something was not done is optional, and the assistant asks once | A day without an answer must not be lost for the weekly analysis (2.4), and insisting would be tiring |
| 2026-12-31 | Tasks keep when they were completed or skipped (`closed_at`). There is no `updated_at` | Any edit changes `updated_at`, so it does not say when something was done |
| 2026-12-31 | A deleted task is hidden and kept in the database (`deleted_at`). Only tasks work this way | It serves for future statistics. The future `memories` must really be deleted |
| 2026-12-31 | There can be up to 30 evals instead of 26 | The message of the review and its answers need their own cases |
| 2027-01-01 | The notifications work on the iPhone and on the desktop, but phase 1.9 is closed when they are proved on the iPhone | The phone is where a review is missed. The desktop is checked too, without delaying the phase |
| 2027-01-01 | A notification of the review can be lost, but is never repeated | The message is still in the chat, and repeating it would be annoying |
| 2027-01-01 | The notification has a fixed text, in the language of the interface of each device, without tasks or other data | It can be read on a locked screen |
| 2027-01-01 | A device that is off receives the notification if it is turned on within 12 hours | The review is still useful the next morning, but not in the afternoon |
| 2027-01-01 | The settings have a button to send a test notification | It proves a device without waiting for the night |
| 2027-01-01 | The coding agent has no access to any database, not even to read: the user runs its commands | The text of a command does not show all the SQL that it runs, and the hosted database has personal data |
| 2027-01-01 | The guard of the agent blocks when it fails or has doubts | A false alarm costs a message, and a leak means changing a key |
| 2027-01-01 | Secrets are looked for with gitleaks, before each commit and in GitHub | The repository is public, and GitHub only stops the formats that it knows and when they are already leaving |
| 2027-01-01 | A migration that deletes data needs a comment with its reason | It is seen in the pull request, and it cannot be an oversight |
| 2027-01-01 | The words that must not be published are in `.private-words`, which Git ignores, and without it no commit is possible | Storing the list would publish it, and a check must not be missing in silence |
| 2027-01-01 | The common instructions are in `AGENTS.md`, and `CLAUDE.md` imports it | Other agents read it, and there is only one copy |
| 2027-01-01 | Before stage 2 come the memory of the user (1.11, RF13) and the phrase of the day (1.12, RF14). Then, 2.1 | The goals of stage 2 need to know the user and why things matter to them |
| 2027-01-01 | Searching everything (RF12) waits until stage 2 is finished, and the memory of 1.11 uses neither RAG nor a vector database | What is remembered fits in the context of the model, with a limit that controls the cost |
| 2027-01-01 | The new themes and the more detailed illustration (RF19) still have no phase | The current look is accepted as a first version |
| 2027-01-01 | The assistant saves memories without asking, but always says so. Health, money and data about other people need the permission of the user first | Asking each time would be tiring, and saving in silence would take the control away from the user |
| 2027-01-01 | What the user wants to do some day, without a date, is a memory and not a task | A wish would fill the week with things that are not for this week |
| 2027-01-01 | There can be 50 memories of 200 characters, with the reason included. When they are full, nothing is forgotten on its own | The limit controls the cost of reading them, and only the user decides what is lost |
| 2027-01-01 | A new detail or a clear change corrects the memory, without keeping the previous text | Two memories that contradict each other would confuse the model |
| 2027-01-01 | Deleting a memory removes its row, but the messages of the chat do not change, and the app says so | The same fact can be in many messages, and promising to erase it everywhere would not be true |
| 2027-01-01 | The assistant does not write on its own initiative about what it remembers | It is used only when it helps with what the user is talking about |
| 2027-01-01 | There can be up to 40 evals instead of 30 | The memories need their own cases |
| 2027-01-02 | The memories are read only when needed: for ideas or advice, if the user asks for them, and before changing one. The other messages only have their number | Sending a full list with each message could take the cost from 8 to 22 USD per month |
| 2027-01-02 | There is no phase to save tokens for now: the real cost is reviewed from February 2, 2027 | With the current use the estimate is below the limit, and sending fewer messages, summarizing them or a cache of one hour save little |
| 2027-01-02 | The phrase of the day does not use the model: the user writes the phrases in a tab of the settings panel, and not by talking | A tool would add tokens to every message, and the code is enough |
| 2027-01-02 | The phrase is drawn among those never shown and, without them, among the half that has gone longest without being shown | Pure chance repeats soon, and a new phrase could take months to appear in a long list |
| 2027-01-02 | Phrases are shown as they were written, in any language of the interface. Only the list that the user already had gets an English version | Asking for a translation each time would make adding a phrase slower |
| 2027-01-02 | The list that the user already had is loaded once with SQL that is not in the repository | It is personal data and the repository is public. Importing in the app would be used once |
