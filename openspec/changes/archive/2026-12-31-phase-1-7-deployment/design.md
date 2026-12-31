# Design

## Context

- Two applications in one repository: `api/` (FastAPI, `main:app`) and `web/` (Next.js). The browser only talks to Next.js, which calls the API from its server (`web/lib/server/api.ts`).
- `web/next.config.ts` calls `readConfig()`, which requires `API_URL`, and so does `web/proxy.ts` through `readSession`.
- `POST /chat` answers in a thread that finishes even if nobody reads (`_start_reply` in `api/adapters/inbound/http.py`). That is enough in a server that is always on.
- The database is in Ireland (`eu-west-1`). The repository is public in GitHub, and its workflow passes on Linux.

See `proposal.md` for the motivation and `specs/` for the behavior. The user chose on December 31, 2026: one Vercel project with a private API, Dublin, publishing from `main` without versions of the branches, only the login of the app as a barrier, and creating the Vercel project themselves once the code is in `main`.

Checked in the documentation of Vercel on the same day: Services is in beta on every plan; the free plan limits a function to 300 seconds and Python to 500 MB, and `cryptography` takes 12.

## Goals / Non-Goals

**Goals:**

- The code of the API does not know that Vercel exists, so that it can move to a Raspberry Pi.
- Everything that can be checked before publishing is checked in the repository.

**Non-Goals:**

- Working without a connection, or keeping several published versions at once.
- Measuring or optimizing the start time beyond checking that it is acceptable.

## Decisions

### 1. One project with two services

```text
 phone --> web (Next.js) --private binding--> api (FastAPI) --> Supabase
                                                            --> Anthropic
```

```json
{
  "regions": ["dub1"],
  "git": { "deploymentEnabled": { "**": false, "main": true } },
  "services": {
    "web": {
      "root": "web/",
      "framework": "nextjs",
      "bindings": [{ "type": "service", "service": "api", "format": "url", "env": "API_URL" }]
    },
    "api": { "root": "api/", "framework": "fastapi", "entrypoint": "main:app" }
  },
  "rewrites": [{ "source": "/(.*)", "destination": { "service": "web" } }]
}
```

A service without a rewrite has no public address. The only rewrite goes to `web`, so `/api/chat` is still the route of Next.js.

Alternative: two projects. Each would only have its own secrets and Services would not be needed, but the API would be on the internet, behind a bypass secret, and the two could be published in different versions. In exchange for the choice, the web server has in its environment the keys of the API. It does not read them, and none has the prefix `NEXT_PUBLIC_`.

`web/deployment.test.ts` reads `vercel.json` and fails if a rewrite points to another service, if the region changes or if another branch is published. In 1.8, the path of the cron will be an explicit exception in that test.

The tests and evals are left out of the package of the API with `excludeFiles`.

### 2. The address of the API is read when it is used

A binding only exists while a function runs: not in the build, nor in `proxy.ts`. The configuration is divided:

| Function | Variables | Who calls it |
| --- | --- | --- |
| `readSupabaseConfig` | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Build, `proxy.ts` and session |
| `readApiUrl` | `API_URL` | `callApi`, and the build when it is not in Vercel |

Vercel sets `VERCEL=1` in the build and at runtime. Without it nothing changes: the app does not start without `API_URL`, and the address must use HTTPS except in the local machine. With it, `http` is also accepted, because the address comes from the binding and that traffic does not leave the private network. A missing or wrong address in Vercel is logged by its name and answered with 503, like an API that does not respond.

### 3. The web server keeps the reply alive

When the browser disconnects, Next.js stops reading the reply, the request to the API ends, and Vercel can freeze that instance with the thread halfway. The documentation does not promise anything about threads in Python.

The route of the chat divides the stream in two with `tee()`: one copy goes to the browser, and the server reads the other one to its end inside `after()`, which keeps the function alive. The API sees a client that never leaves, so its code does not change. The cost is some kilobytes of memory in each reply.

It applies only to `POST /chat`. The limit is 300 seconds for both. If it is exceeded, the user sees an incomplete reply, as today.

Alternative: waiting in the API for the thread when the request is cancelled. It would depend on how each hosting treats a cancelled request.

### 4. Manifest and icons

- **Manifest:** a route `app/manifest.webmanifest/route.ts` and a `<link rel="manifest" crossOrigin="use-credentials">` written in the layout, because the name follows the cookie of the language. The convention `app/manifest.ts` is not used: Next.js only adds the credentials in the preview versions of Vercel (`next/dist/lib/metadata/metadata-elements.js`), so in production the name would always be the Spanish one.
- **Icons:** one drawing, `web/public/icons/icon.svg`, with the koi of `koi.tsx` on the green of the pond, and its PNG copies of 192, 512, 512 with margin for the circular cut, and 180 for the iPhone. They are files, not generated in each build, because they hardly change.
- **`proxy.ts`** leaves out these paths. Otherwise they would be redirected to the login when there is no session. They contain no data.
- **No service worker:** installing does not need it. It arrives with the notifications (1.9).

### 5. The whole screen

`viewport-fit=cover` gives the app the whole screen, and `env(safe-area-inset-*)` separates the bar, the tabs, the field and the settings panel from its edges. `theme-color` comes from the cookie of the theme, and `applyTheme` changes it at once.

### 6. Notice of a new version

The page is drawn with the identifier of its version (`VERCEL_DEPLOYMENT_ID`, or `local`). `GET /api/version` returns the current one, without a session, because it is not data of the user. When the app becomes visible, it asks for it:

| Answer | Notice |
| --- | --- |
| The same identifier | None |
| Another identifier | "There is a new version", with a button to update |
| Failure of the network, or anything else | None: the chat and the day already show their own errors |

The button reloads the page. The draft is already kept in `sessionStorage`. The decision is a function without React, and the notice does not cover the field to write.

The protection of Vercel against mixed versions is a paid feature. A page that is still open can therefore call newer routes, so a change of a route should accept the previous page when it is easy to do.

### 7. Publishing order

```text
branch --> pull request --> checks --> migration (user) --> merge --> Vercel
```

The checks are required in GitHub and not in Vercel, whose deployment checks only hold back custom domains, not the free `.vercel.app` address.

Publishing is always done from Git, never with `vercel deploy` from the computer, which could send local files.

### 8. Only the login of the app

Vercel Authentication in production would ask for a second login, would have to work inside the installed app, whose cookies are not those of Safari, and would need a bypass for the cron (1.8) and the watch (4). The user prefers to sign in once.

What protects the data is what already exists: sign-up is disabled, the API only accepts `USER_ID`, each route answers 401 without a session, and the API is not on the internet. The project keeps Standard Protection, the default one of Vercel, which closes the addresses of each version and does not affect the main one.

In exchange, anybody with the address sees the login screen and can try passwords, so the account needs a long password that is not used anywhere else. If this is not enough some day, a second factor of Supabase protects more than the login of Vercel, and also works in the installed app.

## Risks / Trade-offs

- **A bug in the login would leave the app open**, without another barrier behind → The rules of access have tests in the API and in the web app, and they are checked again on the published address, without a session.
- **Services is in beta** → The API and the web app do not depend on it: going back to two projects only changes `vercel.json`, the protection and `API_URL`.
- **`Origin` and `Host` differ behind a proxy**: with `vercel dev`, `Host` is an internal address and `comesFromTheApp` rejected every change → It compares `Origin` with `X-Forwarded-Host` when there is one, like the Server Actions of Next.js. A page of another site cannot add that header without a permission that the app never gives. Check it again with the first published message.
- **The first request after a while is slow**, because both functions have to start, and `callApi` waits 15 seconds → Measured on December 31, 2026 in the published app: about 4 seconds until the conversation is shown, after some 15 minutes without use. The limit stays as it is.
- **The log of Vercel has the paths**, with identifiers of tasks and dates, but not messages or titles. The free plan keeps it for one hour, and only the user can see it → Accepted.
- **Rolling back stops the automatic publishing** until a version is promoted by hand, and the free plan only returns to the previous one → Documented in `README.md`.
- **The free plan of Supabase pauses the database** after about a week without use → Daily use avoids it. It is restored from its dashboard.

## Migration Plan

1. Protect `main` in GitHub (user).
2. Merge the code of this phase. It adds no migration, but the user checks that the hosted database has the previous ones.
3. The user creates the Vercel project in this order, so that the first version already has what it needs: empty project, variables only for Production, and connecting GitHub at the end.
4. Tests in the desktop and on the phone. Each correction is another pull request.
5. A last pull request closes the phase, with the documents and the archived change.

To undo it: Instant Rollback for a version, or disconnecting the repository and pausing the project for everything. The local environment does not change.
