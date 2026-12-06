---
sidebar_position: 5
title: TLS coverage
---

# TLS coverage (X-6e)

Checked on 2026-10-20 for [docs-and-plan#164](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/164). Updated on 2026-12-05, after the Go and Kotlin backends were replaced by backend-hub ([#257](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/257), [#267](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/267)): the Vercel and Render hosts below were checked again that day; the GitHub Pages row and the database notes are from 2026-10-20. Re-run it any time with:

```bash
python scripts/check-tls.py
python scripts/check-tls.py --postgres <host part of DATABASE_URL>
```

The script uses only the Python standard library and needs no credentials.

## Public endpoints

| Service | Host | TLS | Certificate | Plain HTTP | HSTS |
|---|---|---|---|---|---|
| web-app | `web-app-ivory-nine.vercel.app` | 1.3 | Google Trust Services, valid to 2027-01-29 | 308 → https | yes, 2 years, preload |
| backend-hub (the mobile app's default URL) | `backend-hub-two.vercel.app` | 1.3 | Google Trust Services, valid to 2027-01-29 | 308 → https | yes, 2 years, preload |
| chatbot, old standalone build (see [Open question](#open-question)) | `chatbot-alpha-beige-18.vercel.app` | 1.3 | Google Trust Services, valid to 2027-01-29 | 308 → https | yes, 2 years, preload |
| mobile-app web test build | `cocoa-cusar-dev.github.io/mobile-app/` | 1.3 | Let's Encrypt, valid to 2026-12-29 | 301 → https | no |

All certificates are issued and renewed automatically by the host (Vercel, GitHub Pages), so nothing here needs renewing by hand.

There is no HSTS header on GitHub Pages. That matters little here: it only serves the app's web test build, and the app and the other services call `https://` addresses directly, not a browser typing the address.

## Retired hosts

These were on the list until 2026-12-05. Both Go (mobile-backend) hosts now answer `503` with `x-render-routing: suspend-by-user`: the services are suspended on Render, not yet deleted ([#267](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/267), [#336](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/336)).

| Service | Host |
|---|---|
| mobile-backend (Go) | `mobile-backend-render.onrender.com` |
| mobile-backend (Go), the app's old default | `mobile-backend-2-t8h6.onrender.com` |

The Kotlin web-backend's Render address was never written down in a repo (it lives only in the Render dashboard), so its state could not be checked from outside ([#281](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/281)).

## Database

Neon offers TLS 1.3 with a certificate valid for its hostname, and **refuses any connection that skips TLS** ("connection is insecure (try using `sslmode=require`)"). So even a service whose connection string forgot `sslmode=require` could not fall back to plain text; it would fail to connect instead.

backend-hub also asks for TLS itself: its `.env.sample` shows `DATABASE_URL=postgresql+asyncpg://…?ssl=require`. The value actually deployed can only be read in Vercel (see below).

The retired services did the same, kept here for the record:

- **web-backend:** `SPRING_DATASOURCE_URL` had to end in `?sslmode=require` (documented in the repo since `c416ffa`).
- **mobile-backend:** `DB_SSLMODE` defaulted to `require` in `internal/database/postgres.go`, and `render.yaml` set it explicitly.
- **chatbot (old standalone build):** `DATABASE_URL` carried `?ssl=require`.

## Mobile app

- **APP-1 is fixed:** the base URL defaults to `https://backend-hub-two.vercel.app` (`lib/config/api_endpoints.dart`), not a LAN IP and no longer a Render address. The deployed web build was checked on 2026-12-05: its built `main.dart.js` contains the backend-hub address and no Render address.
- **Android release builds:** the main manifest allowed cleartext (`usesCleartextTraffic="true"`), so a release build would also have spoken plain HTTP to an `http://` URL. [mobile-app `fix/164-release-https-only`](https://github.com/Cocoa-CUSAR-dev/mobile-app/tree/fix/164-release-https-only) moves that flag to the debug manifest. Debug builds can still reach a local backend, and release builds use the Android default (off).

## Not verified from outside

These can only be read in the dashboards of the services involved. Each should be an `https://` URL:

| Setting | Where |
|---|---|
| `BACKEND_URL` (web-app → backend-hub) | Vercel → web-app → Environment Variables |
| The address each cron-job.org job calls (`/internal/cron/*`) | cron-job.org |

Read in the LINE Developers Console on 2026-12-05 (by the team): the Messaging API webhook is `https://backend-hub-two.vercel.app/line/webhook`, so LINE reaches backend-hub, not the old chatbot. The LIFF app called "Registration" points at `https://cacao-liff-demo.vercel.app`: one static page (a prototype of the daily-activity screen) that calls no backend and is in none of the repos. It serves TLS 1.3, certificate valid to 2027-01-29, HSTS on.

## Open question

The old standalone chatbot still answers at `chatbot-alpha-beige-18.vercel.app`. On 2026-12-05 its `/health` returned 200, and its `/openapi.json` listed the 15 routes of the old "Cocoa Chatbot Service" (`/line/webhook`, `/line/liff/tasks`, `/internal/cron/*`, `/service/*`), none of them under `/api/v1/`. That build called the Go and Kotlin backends over HTTP (`GO_BACKEND_URL`, `KOTLIN_BACKEND_URL`), and both are now off.

LINE no longer calls it (see the webhook above). What is left to check is cron-job.org: if a job still calls this host, that call fails. Once every job points at backend-hub, turn this deployment off in Vercel and drop it from the script's host list ([#336](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/336)).

A custom domain is out of scope here: it needs DNS ownership first (see #164).
