---
sidebar_position: 2
title: Operations Runbook
---

# Operations Runbook

:::caution[First draft, Phase I]
This is the Phase I handover draft ([#389](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/389)). It covers deploys, configuration and the common incidents. The full version (incidents found in UAT, rollback drills, secret rotation) comes in Phase II.
:::

Each section is a checklist: read it top to bottom and stop at the first step that finds the problem. Commands are run from the repo named in the section. **Never paste secret values into issues, chat or this site** (the repo is public). Look them up in the host's dashboard instead.

## 1. What runs where

```mermaid
flowchart LR
  farmer([Farmer]) -->|LINE chat| line[LINE Platform]
  farmer -->|web app| mobile[mobile-app<br/>Flutter web on GitHub Pages]
  researcher([Researcher / admin]) --> web[web-app<br/>Next.js on Vercel]
  line -->|webhook| hub[backend-hub<br/>FastAPI on Vercel]
  mobile --> hub
  web -->|server-side, BACKEND_URL| hub
  cron[cron-job.org] -->|/internal/cron/*| hub
  hub --> db[(Neon Postgres<br/>schema owned by database repo)]
  hub --> r2[(Cloudflare R2<br/>farm photos)]
  hub --> llm[LLM via LiteLLM]
  hub --> sentry[Sentry]
```

| Part | Repo | Runs on | How it gets deployed |
|---|---|---|---|
| API for web, mobile and LINE | `backend-hub` | Vercel | Vercel builds every push; `main` is production, other branches are previews |
| Researcher web app | `web-app` | Vercel | Vercel builds every push. The `cd.yml` workflow also pushes a Docker image to GHCR (not used by Vercel) |
| App for farmers, processors and hub collectors | `mobile-app` | Flutter web build on GitHub Pages (users open it in the phone browser and through LIFF) | `deploy-web-test.yml` publishes it on every push to `main`. `cd.yml` also builds an Android APK |
| Database schema | `database` | Neon | Flyway, run by hand (section 4) |
| Docs (this site) | `docs-and-plan` | Not hosted yet | Read it on GitHub, or `npm ci && npm start` in the repo |

The old Go `mobile-backend`, Kotlin `web-backend` and Python `chatbot` services are retired and should not receive traffic. Their shutdown is tracked in [#336](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/336).

### Who holds what

Fill this in at the handover meeting; access must move to the maintaining team before the project team leaves.

| Account | Holder (Phase I) | Handed to |
|---|---|---|
| Vercel team (backend-hub, web-app) | _TODO_ | |
| Neon project | _TODO_ | |
| LINE Developers (Messaging API + LIFF channels) | _TODO_ | |
| Cloudflare R2 | _TODO_ | |
| cron-job.org | _TODO_ | |
| Sentry | _TODO_ | |
| GitHub org `Cocoa-CUSAR-dev` | _TODO_ | |
| LLM provider API key | _TODO_ | |

## 2. Configuration

### backend-hub

Set in **Vercel → backend-hub → Settings → Environment Variables**. The full list with comments is `backend-hub/.env.sample`; every setting is read in `src/config.py`.

| Variable | Required | What it does |
|---|---|---|
| `ENVIRONMENT` | yes | Must be `production` on the production deploy. In any other mode the test-only routes (`/conversation/test/*`) answer without login. |
| `DATABASE_URL` | yes | Neon connection string, `postgresql+asyncpg://…` scheme |
| `JWT_KEY` | yes | Signs every access token (32+ random bytes). Changing it logs everyone out. |
| `CRON_SECRET` | yes | Bearer token cron-job.org must send to `/internal/cron/*` |
| `LINE_CHANNEL_SECRET`, `LINE_CHANNEL_ACCESS_TOKEN` | yes | The Messaging API channel |
| `LIFF_ID`, `LINE_LOGIN_CHANNEL_IDS` | for LIFF | Empty `LIFF_ID` = LIFF pages refuse every token |
| `CORS_ORIGINS` | yes | JSON list of browser origins allowed to call the API |
| `WEB_APP_URL` | yes | Where the LINE diary card's "view full history" button goes |
| `PLOT_SCOPE_MODE` | yes | `farmer` in production (only the farmer's own farms) |
| `LLM_MODEL`, `LLM_API_KEY` | for free text | Without them only the button flow works |
| `INTENT_ROUTING_ENABLED` | no | Kill switch: `false` turns off free-text intent routing without a code change |
| `R2_*` | for photos | Any blank = farm photo upload answers 503, nothing else breaks |
| `SMTP_*`, `MAIL_FROM` | for e-mail | Blank = forgot-password codes go through LINE only |
| `RESEARCHER_SIGNUP_CODE` | no | Empty = researchers cannot sign themselves up |
| `SENTRY_DSN` | no | Blank = no error tracking |

After changing a variable, **redeploy** (Vercel → Deployments → latest → Redeploy). Vercel does not apply new values to a running deployment.

### web-app

Set in **Vercel → web-app → Settings → Environment Variables**:

| Variable | What it does |
|---|---|
| `BACKEND_URL` | backend-hub's URL. The browser never calls the backend directly; the Next.js server relays requests. |
| `TOKEN_NAME`, `REFRESH_TOKEN_NAME` | Cookie names for the session |
| `NEXT_PUBLIC_SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_ENVIRONMENT` | Error tracking |

### mobile-app

There are no runtime settings: the API address is compiled in.

```bash
flutter build apk --release --dart-define=API_BASE_URL=<backend-hub URL>
```

`lib/config/api_endpoints.dart` also accepts per-group overrides (`API_BASE_URL_AUTH`, `API_BASE_URL_TASKS`, …), normally unused. The GitHub Pages web build reads the repo secret `API_BASE_URL`.

## 3. Deploying

### backend-hub and web-app

1. Open a PR into `dev`. CI must pass (lint, type-check, tests, build).
2. A reviewer merges. Release to production by merging `dev` into `main`.
3. Vercel deploys `main` automatically. Check the deployment turns **Ready** in the Vercel dashboard.
4. Smoke test (section 6).

**Roll back:** Vercel → Deployments → pick the last good production deployment → **Instant Rollback**. This does not touch the database: if the bad release came with a migration, see section 4.

### mobile-app

1. Open a PR into `dev`; CI must pass. Release by merging `dev` into `main`.
2. `deploy-web-test.yml` builds the web app and publishes it to GitHub Pages. Check the Actions run is green, then open the site and reload it.
3. Users who keep the page open still run the old build until they reload, so keep the API compatible: never remove or rename an endpoint in the same release as the app change that stops calling it.
4. `cd.yml` also builds an Android APK (download it from the run's artifacts). Anyone who installed an APK keeps the old version until they install a new one.

## 4. Database migrations

The `database` repo is the **only** place the schema changes (Flyway). backend-hub never migrates.

1. Add `migrations/V<next>__<what>.sql`. Never edit a migration that has run anywhere; write a new one.
2. Open a PR. `migrate-check.yml` runs the whole chain on a fresh PostGIS database.
3. Before running it on Neon: create a **Neon branch** (Neon console → Branches → Create) as a restore point, and tell the team.
4. Run it:
   ```bash
   cp .env.sample .env   # FLYWAY_URL / FLYWAY_USER / FLYWAY_PASSWORD, JDBC format
   flyway -configFiles=flyway.conf info      # check what is pending
   flyway -configFiles=flyway.conf migrate
   ```
5. If backend-hub's tests use the schema, update `backend-hub/tests/resources/schema.sql` in the same change.
6. Regenerate the [ERD](./erd) (`scripts/erd/generate_erd.py` in docs-and-plan).

**If a migration breaks production:** write a new migration that undoes it (Flyway Community has no `undo`), or, for data loss, restore from the Neon branch made in step 3 (Neon console → Restore).

## 5. Scheduled jobs

backend-hub runs on Vercel, so its in-process scheduler is off. **cron-job.org** calls these routes with `Authorization: Bearer <CRON_SECRET>`:

| Route | Method | When | What it does |
|---|---|---|---|
| `/internal/cron/reminders` | GET | Every few minutes (at least as often as the reminder times need) | Sends due LINE reminders. Each reminder goes out at most once a day, so calling more often is harmless |
| `/internal/cron/pause-idle-conversations` | GET | Daily at 22:00 Asia/Bangkok (15:00 UTC) | Pauses chats nobody answered. The route does not check the time itself |
| `/internal/cron/recurrence` | POST or GET | Daily at 00:05 Asia/Bangkok (17:05 UTC) | Opens the next round of recurring tasks. Answers 500 when a round failed, so the job's alert fires |

The `cron-*.yml` GitHub Actions workflows in backend-hub call the same routes and can be run by hand (Actions → workflow → **Run workflow**) as a backup. They use the repo secrets `CRON_SECRET` and `CHATBOT_URL`.

## 6. Smoke test after a deploy

- [ ] `GET <backend-hub>/health` answers 200 and shows the expected `APP_VERSION`
- [ ] `GET <backend-hub>/openapi.json` answers 404 in production (API docs are off there unless `API_DOCS_ENABLED` forces them on)
- [ ] Web app: log in as a researcher, open the dashboard and one task's responses
- [ ] LINE: send a message to the OA from a test account and get a reply
- [ ] Mobile app: log in as a test farmer and open today's tasks
- [ ] Sentry: no new error spike in the 15 minutes after the deploy

## 7. Common incidents

### The LINE bot does not answer

1. `GET <backend-hub>/health`. Not 200 → backend-hub is down: check Vercel → backend-hub → Deployments (failed build?) and Logs.
2. LINE Developers console → Messaging API → **Webhook URL** must be `<backend-hub>/line/webhook`, "Use webhook" on. Press **Verify**.
3. Vercel logs for `/line/webhook`: a 400 "Invalid LINE webhook signature" means `LINE_CHANNEL_SECRET` does not match the channel; a 5xx shows the Python error (also in Sentry).
4. Replies stop but webhooks arrive → `LINE_CHANNEL_ACCESS_TOKEN` expired or was reissued: issue a new long-lived token, update the variable, redeploy.
5. Free-text replies only fail (buttons work) → the LLM provider is failing. Check `LLM_API_KEY` and the provider's status page; set `INTENT_ROUTING_ENABLED=false` to fall back to buttons while it is down.

### Reminders were not sent

1. cron-job.org → the reminders job → history: did it run, and what status came back?
   - **401** → `CRON_SECRET` differs between cron-job.org and Vercel.
   - **404 / 5xx** → wrong URL (it must point at backend-hub, not a retired service) or a backend error (Vercel logs).
2. If the job ran but nobody got a message, check the reminder itself. A reminder goes out once a day at its `time_of_day` (Asia/Bangkok), while the task is open, to a user who:
   - is one of the reminder's recipients and one of the task's recipients;
   - has a linked LINE account (`auth.line_identity`);
   - has not submitted the task yet.

   The schedule must be active, and a user already reminded today is not reminded again.
3. Times are **Asia/Bangkok** wall-clock for task open/close; `sent_at` and other event times are stored in UTC. A reminder "7 hours late" is a time-zone mix-up, not a cron problem.
4. Send the missed run by hand: Actions → `cron-reminders.yml` → Run workflow.

### Recurring tasks did not appear

Same as reminders, for the `/internal/cron/recurrence` job. The run is safe to repeat: it does not create duplicate cycles.

### A user cannot log in

1. Wrong password → the user can use **Forgot password** (code by e-mail if `SMTP_*` is set, otherwise through LINE).
2. Locked out or no e-mail/LINE → an admin resets it at **web-app → `/admin/reset-password`**. The user must pick a new password at the next login.
3. Everyone is logged out at once → `JWT_KEY` changed. Expected after a rotation; otherwise find out who changed it.
4. LINE → web link says the token is invalid → SSO links are single-use and short-lived (`SSO_TOKEN_TTL_SECONDS`); open a fresh link from LINE.

### Farm photo upload fails

A 503 from the upload route means an `R2_*` variable is blank. Anything else: check the R2 bucket exists and the access key is still valid (Cloudflare dashboard).

### The web app shows errors but backend-hub is healthy

The web app's `BACKEND_URL` points somewhere else (for example a preview or a retired service). Fix it in Vercel → web-app → Environment Variables and redeploy.

## 8. Before you change anything risky

- Database: make a Neon branch first (section 4).
- Secrets: rotate one at a time, update every place that uses it (Vercel, GitHub repo secrets, cron-job.org), redeploy, then run the smoke test.
- Retiring an endpoint: check the mobile app no longer calls it (`lib/config/api_endpoints.dart`), since old APKs stay installed.
