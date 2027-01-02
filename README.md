# IA Personal Assistant

A personal AI companion that organizes the day, helps to meet goals and encourages with honesty. It is built for a single user, with Python, FastAPI and hexagonal architecture.

**Status:** phase 1.11 (memory of the user) is finished. The user signs in, sees and changes the tasks of each day, and converses with the assistant, which can also propose a schedule to confirm. The app is in Spanish and English, and the assistant can reply in other languages, correct the mistakes of the user and change its tone. The API manages tasks from the panel and by conversation, stores tasks and messages in a database and only accepts its user. It is published in Vercel, can be installed on the phone and works with the computer off. At the time that the user chooses, it saves a review of the day and asks about what was left undone. Each device can receive a notification when that review is ready. The assistant remembers the tastes, concerns and wishes of the user, who can see, correct and delete them. Each day the app shows one of the phrases that the user has written down, without using the model. The repository rejects secrets and migrations that delete data without a reason, and keeps the coding agent away from the databases. See [PROGRESS.md](PROGRESS.md).

## Planned stack

- **API:** Python and FastAPI
- **Model:** Claude Sonnet 5.6, through the API of Anthropic
- **Web:** Next.js with TypeScript, as an installable app (PWA)
- **Data and login:** Supabase
- **Deployment and schedule:** Vercel

## Getting started

You need:

- [uv](https://docs.astral.sh/uv/). It installs Python 3.13 or later if it is missing.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), for the local database.
- [Node.js](https://nodejs.org) 24, for the web app and the local database.
- [gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1 or later, to commit. See [Protect the commits](#protect-the-commits).

### Start the database

With Docker Desktop open, from the root of the repository:

```bash
npx supabase@3.7.0 start
```

The first time it downloads several images, applies the migrations and creates an invented user, `dev@example.com`, whose password is `local-password`. It keeps running until `npx supabase@3.7.0 stop`, which keeps the data. Its dashboard is in <http://127.0.0.1:55323>.

The local database accepts connections from the whole network, and its keys are the same in every installation. Use it only with invented data. On Windows, block the other devices once, from PowerShell as administrator:

```powershell
New-NetFirewallRule -DisplayName "Supabase local ia-personal-assistant" -Direction Inbound -Action Block -Protocol TCP -LocalPort 55320-55323
```

If your local database was created before that user had a password, paste `supabase/seed.sql` in the SQL editor of the **local** dashboard and run it. It keeps the data and can be repeated. Never run it in the hosted project: it would create an account with a public password.

Do not start it with `--network-id`: in Docker Desktop for Windows it does not close the ports, and the tests of the access rules fail.

### Start the API

Create your local configuration from the example. Git ignores `api/.env`.

```bash
cp api/.env.example api/.env
```

The chat uses the API of Anthropic, which is a paid service. In the [Claude Console](https://platform.claude.com):

1. Create an account and [add credit](https://platform.claude.com/spending/billing).
2. Set a [monthly spending limit](https://platform.claude.com/spending/spend-limits) of 10 USD.
3. Create an API key and write it in `ANTHROPIC_API_KEY`, only in `api/.env`. If it is also defined in the system, that value takes precedence and other tools could use it.

Write the secret key that `npx supabase@3.7.0 status` shows (`sb_secret_...`) in `SUPABASE_SECRET_KEY`. The other values of the database in the example are already those of the local one.

The notifications need a pair of keys, which are free and need no account. Create it in your own terminal:

```bash
npx web-push generate-vapid-keys
```

Write only the private one in `VAPID_PRIVATE_KEY`: the API calculates the public one. In `VAPID_CONTACT`, write how the push services can contact you.

Start the API. It restarts when the code changes:

```bash
uv run --directory api uvicorn main:app --reload
```

- Health: <http://127.0.0.1:8000/health>
- Interactive documentation, only in development: <http://127.0.0.1:8000/docs>

Every endpoint except `/health` needs an access token. Obtain one with the email and password of the user:

```bash
uv run --directory api python get_token.py
```

In the documentation, press "Authorize", paste the token and confirm. It lasts one hour in the local database and 15 minutes in the hosted project; then the API responds 401 and you need another one. A token gives access to your data: do not share it.

To try the chat, choose `POST /chat` and "Try it out", write a message such as "Mañana tengo dentista a las 10" and press "Execute". The assistant can create, view, move, complete, skip and delete tasks, and propose a plan for a day; before deleting or saving a plan, it asks for confirmation. It reads the last 20 messages, and also remembers up to 50 things about the user, such as tastes, concerns and wishes: it saves them while talking and says so, and asks first if they are delicate. Everything is stored in the database.

The response has one event per line. `text` is a piece of the reply, `discard` means that the text before it is not part of the reply, and the last line is always `done`, with the whole reply and the plan that it proposes, if any, or `error`. In that case the terminal shows the cause, and `changes_saved` tells whether something may already be saved. This page waits until the end to show them, after the notice "can't parse JSON", which is not an error.

| Variable | Required | Values |
| --- | --- | --- |
| `APP_ENV` | Yes | `development` or `production` |
| `ANTHROPIC_API_KEY` | Yes | Secret key of the Claude Console |
| `CHAT_MODEL` | Yes | Anthropic model that replies, such as `claude-sonnet-5-6` |
| `TIME_ZONE` | Yes | Time zone of the user, with its IANA name, such as `Europe/Madrid` |
| `SUPABASE_URL` | Yes | Address of the Supabase project. It must use HTTPS, except in the local machine, where it must be `127.0.0.1` and not `localhost`: it is compared with the issuer of the tokens |
| `SUPABASE_SECRET_KEY` | Yes | Secret key of the project (`sb_secret_...`). It ignores the access rules of the database: only for the API |
| `USER_ID` | Yes | Id of the only user in Supabase, a UUID. Only their sessions are accepted, and only their data is used |
| `VAPID_PRIVATE_KEY` | Yes | Secret key that signs the notifications, of 43 characters. Changing it turns them off in every device |
| `VAPID_CONTACT` | Yes | Address for the push services: `mailto:` and an email, or `https://` and a domain without a path or a final `/` |

The nightly review saves what was done and what was not, and the assistant writes a message about it. In Vercel it starts on its own. To try it in the local machine, with the time of today that you choose, which must not be before the one in the settings:

```bash
uv run --directory api python cron.py 22:30
```

It uses the real model, and only writes one message per day. Then it notifies the devices that have the notifications on, once each.

To use the hosted database, change `SUPABASE_URL`, `SUPABASE_SECRET_KEY` and `USER_ID`. In its dashboard, sign-up must be disabled, the only account must be yours, with a long and unique password, and the access tokens must last 900 seconds.

### Start the web app

The web app calls the API, so keep the database and the API running. From the root of the repository, install its packages and create its local configuration. Git ignores `web/.env.local`.

```bash
npm ci --prefix web
cp web/.env.example web/.env.local
```

Write the publishable key that `npx supabase@3.7.0 status` shows (`sb_publishable_...`) in `SUPABASE_PUBLISHABLE_KEY`. The addresses of the example are already the local ones. Start it:

```bash
npm run dev --prefix web
```

Open <http://127.0.0.1:3000> and sign in with the invented user of the local database. The home shows the tasks of a day, which can be added, changed, completed, skipped and deleted, and the overdue ones. On a wide screen, "Hablar" opens the chat; on a narrow one, the tabs "Chat" and "Hoy" choose what to see. Ask the chat to organize a day to receive a plan, and save it with its button. "Ajustes" opens the settings: the theme and the language of the app, and the language, practice mode, level, tone and time of the nightly review of the assistant, which can also be changed by talking to it. Its second tab, "Recuerdos", shows what the assistant remembers about the user, to correct it or delete it for good. The third one, "Frases", keeps up to 500 phrases, which can be added, corrected and deleted: each day one of them appears under the greeting, the same in every device.

"Ajustes" also turns the notifications of the nightly review on in that browser, and sends a test. On the iPhone they need iOS 16.4 or later and the app added to the home screen, so they can only be tried in the published app. Brave blocks them until the push service of Google is allowed in its privacy settings.

| Variable | Required | Values |
| --- | --- | --- |
| `API_URL` | Yes, except in Vercel, which provides it | Address of the API. It must use HTTPS, except in the local machine |
| `SUPABASE_URL` | Yes | The same address as in the API |
| `SUPABASE_PUBLISHABLE_KEY` | Yes | Publishable key of the project (`sb_publishable_...`). With the secret one the web app does not start |

The web app does not start or build if one of them is missing or not valid, and the error names it without its value. Restart it after changing them.

### Protect the commits

Each commit is checked before it is created: it is rejected if it contains a secret or a real `.env` file. To install gitleaks on Windows, from PowerShell:

```powershell
$version = "8.30.1"
$folder = "$env:LOCALAPPDATA\Programs\gitleaks"
$zip = "$env:TEMP\gitleaks.zip"
Invoke-WebRequest "https://github.com/gitleaks/gitleaks/releases/download/v$version/gitleaks_${version}_windows_x64.zip" -OutFile $zip
(Get-FileHash $zip).Hash -eq "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"
```

If it shows `True`, the file is the published one. Extract it and add its folder to your path:

```powershell
Expand-Archive $zip $folder -Force
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$folder", "User")
```

In other systems, follow [its instructions](https://github.com/gitleaks/gitleaks#installing). Open a new terminal, check it with `gitleaks version` and turn on the check, once in each copy of the repository:

```bash
git config core.hooksPath .githooks
```

If it finds an invented value, allow that exact value in `.gitleaks.toml`. If the secret is real and it has left the computer, change it: deleting it from the code is not enough.

A commit is also rejected if its files, their names or its message contain something of your private list, such as your email address. Create `.private-words` in the root of the repository, with a word or phrase per line. Git ignores it, and without it no commit is possible. Avoid short words, because they are also found inside longer ones.

GitHub repeats the check of the secrets over the whole history in each pull request. It does not know your private list, so review the text of the pull request yourself.

### Work with a coding agent

The common instructions are in `AGENTS.md`. Claude Code also loads `.claude/settings.json`, which needs version 2.1.295 or later: it runs `scripts/agent_guard.py` before each tool and blocks the real `.env` files, the commands that reach a database and the commits without check. If the guard fails, everything is blocked: correct it in an editor.

It prevents mistakes, not bad intentions: a command can still reach a file without naming it.

### Check the code

Run every check (format, lint, types, tests, migrations and protection of the commits) from the root of the repository. The first command installs the packages of the web app and is only needed once:

```bash
npm ci --prefix web
uv run --project api python scripts/check.py
```

With the local database running, this also checks its access rules and the code that uses it. It never uses the database of `api/.env`:

```bash
uv run --project api python scripts/check.py --database
```

To fix the format:

```bash
uv run --project api ruff format api scripts
```

### Change the database

The structure only changes with files in `supabase/migrations/`. Create one, write its SQL and apply it to the local database:

```bash
npx supabase@3.7.0 migration new NAME
npx supabase@3.7.0 migration up
```

The checks reject a migration that deletes data or turns off the access rules, unless the line above the statement says why:

```sql
-- destructive: replaced by planned_on in the previous migration
alter table public.tasks drop column old_date;
```

### Publish the app

The web app and the API are one Vercel project, described in `vercel.json`. Only the web app has a public address: it reaches the API through a private connection. Every change that reaches `main` is published on its own, and the other branches are not. Publish only from Git, never with `vercel deploy`, which could send local files.

To create the project, in this order, so that the first version already has what it needs:

1. Check the hosted database: every migration is applied, sign-up is disabled and the only account has a long password that is not used anywhere else.
2. Create an empty project in Vercel, on the free plan, and keep its default protection, Standard Protection.
3. Add these variables, only for Production:

   | Variable | Used by | Value |
   | --- | --- | --- |
   | `APP_ENV` | API | `production`, which hides the interactive documentation |
   | `ANTHROPIC_API_KEY` | API | A key only for this project, different from the local one |
   | `CHAT_MODEL` | API | The same as in the local machine |
   | `TIME_ZONE` | API | The same as in the local machine |
   | `SUPABASE_URL` | API and web app | Address of the hosted project |
   | `SUPABASE_SECRET_KEY` | API | Secret key of the hosted project |
   | `USER_ID` | API | Id of the user in the hosted project |
   | `VAPID_PRIVATE_KEY` | API | The private key of another pair, only for this project. Keep it in a password manager |
   | `VAPID_CONTACT` | API | The same as in the local machine |
   | `SUPABASE_PUBLISHABLE_KEY` | Web app | Publishable key of the hosted project |

   Do not add `API_URL`: Vercel provides it while the app runs. Changing a variable only affects the versions published later.
4. Connect the GitHub repository. This publishes the first version.

To publish a change, open a pull request, wait for its checks, apply its migrations to the hosted database, if it has any, and merge it. An open app says that there is a new version when the user returns to it.

**Nightly review:** Vercel starts `api/cron.py` every 15 minutes from 18:00 to 23:45, and the API decides whether the time in the settings has arrived. `vercel schedules list` shows it, and `vercel schedules executions list nightly.review --since 1d` shows its runs. It does not need any other variable. A run also fails if a notification does not leave, and the next one tries again when it is certain that it did not.

**Migrations:** they are applied before publishing, and going back to a previous version does not undo them. Each one must work with the published version and with the next one. To remove or rename something in use, first publish a version that no longer uses it, and remove it in a later one.

**Going back:** if a version fails, use Instant Rollback in the Vercel dashboard. The free plan only returns to the previous version. After that, new changes in `main` are not published until a version is promoted by hand from the dashboard.

To try both services together as Vercel runs them, stop the web app and the API, keep the database running and start:

```bash
vercel dev --local --listen 127.0.0.1:3000
```

Open <http://localhost:3000>, not `127.0.0.1`: with that address the page does not respond.

### Evaluate the assistant

The tests use a fake model. The evals send example phrases to the real one and check the resulting tasks, settings and memories, the language of the reply and its corrections. Run them after changing the instructions, the tools or the model. A full run costs about 0.30 USD, so the command above does not include them:

```bash
uv run --directory api python -m evals.run
```

They do not use the database. `--repeat 3` runs each case three times, and `--only no_day` runs a single case.

## Documentation

- [Requirements and phases](docs/requirements.md)
- [Decisions](docs/decisions.md)
- [Repository structure](docs/structure.md)

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) in `openspec/`.
