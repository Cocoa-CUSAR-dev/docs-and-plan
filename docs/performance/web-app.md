---
sidebar_position: 1
title: Researcher web app
---

# Researcher web app: page speed (2026-11-30)

For [docs-and-plan#338](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/338), part of the performance work in [#322](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/322).

## Summary

- **On a laptop, every page is fast**: performance score 93–99, LCP 1.0–1.7 s, no layout shift.
- **On a phone over slow 4G, every page is slow**: LCP 4.8–7.4 s (simulated), up to 8.1 s with real throttling. The content arrives early, but it can't be drawn until about 300–700 KB of JavaScript has downloaded and run. "Render delay" is ~5 s of every mobile LCP.
- **Three things stand out**, and each has a follow-up issue (#356, #357, #358):
  1. **The login page sends an empty page.** `/auth` bails out to client-side rendering, so nothing shows until all the JavaScript has run. LCP is **8.1 s** on a throttled phone.
  2. **Dashboard → map is the heaviest page**: 696 KB of JavaScript plus a **472 KB `provinces.geojson`**, 1.7 MB in all.
  3. **Form Create renders on the client only**, like login (it reads `?duplicateFrom=` the same way). *Corrected 2026-11-30:* this first run also showed a 1.1 s Total Blocking Time; re-measured as the median of 5 runs it is ~0.1 s. See "How reliable these numbers are".
- Layout shift (CLS) is ~0 everywhere. Nothing to do there.

## How it was measured

- **Tool**: Lighthouse 12.6.0, performance category only. Laptop: `--preset=desktop`. Phone: Lighthouse's default mobile profile (slow 4G, 4× slower CPU, simulated). Two pages were re-run with real throttling (`--throttling-method=devtools`) to check the simulation.
- **Pages behind login**: a **local production build** (`next build` + `next start`) of web-app `dev` at `50add5c`, against a local backend-hub with test data, logged in as a local test researcher (and a test admin for the admin page). That's the same code that deploys, but without Vercel's CDN, so these numbers are a little pessimistic for loading and exact for JavaScript size and CPU.
- **Public pages**: the deployed app (`web-app-ivory-nine.vercel.app`), no login.
- **How reliable these numbers are**: the table below is **one run per page and mode**. Run again, TBT on this laptop varies a lot (one page gave 544–1,454 ms over 5 runs), LCP much less (±0.3 s). Treat a single TBT as a hint; follow-up measurements use the median of 5 runs.
- **INP** (how fast a page responds to input) needs a real user to interact, so Lighthouse can't measure it in a lab run. **TBT** (Total Blocking Time) stands in for it: the longer the main thread is blocked, the slower taps and typing feel.

## Results

### Local production build

| Page | Laptop score | Laptop LCP | Phone score | Phone LCP | Phone TBT | CLS | JS (KB) | Total (KB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Login (`/auth?page=login`) | 98 | 1.09 s | 77 | 5.36 s | 214 ms | 0 | 309 | 583 |
| Dashboard | 97 | 1.25 s | 76 | 5.75 s | 192 ms | 0.008 | 418 | 708 |
| Dashboard → map | 95 | 1.28 s | **63** | 5.95 s | **547 ms** | 0 | **696** | **1,699** |
| Form Create | 98 | 1.18 s | 55 ² | 5.90 s | 1,090 ms ² | 0 | 362 | 670 |
| Form Viewer (responses) | 97 | 1.25 s | 68 | 5.95 s | 406 ms | 0.003 | 354 | 639 |
| Review & correct | 94 | 1.40 s | 77 | 5.83 s | 138 ms | 0.001 | 350 | 637 |
| History → dashboard ¹ | 93 | 1.71 s | 65 | **7.44 s** | 366 ms | 0.002 | 429 | 728 |
| Admin: add researcher | 99 | 1.03 s | 82 | 4.85 s | 99 ms | 0 | 284 | 568 |

¹ `/history` redirects a researcher to `/dashboard`, so this row is the redirect plus the dashboard.
² An outlier: the median of 5 runs is score 78, TBT 96 ms, LCP 5.74 s.

Real (devtools) throttling on a phone, for comparison with the simulated numbers above:

| Page | FCP | LCP | TBT |
|---|---:|---:|---:|
| Dashboard | 3.27 s | 4.21 s | **3.09 s** |
| Login | 7.27 s | **8.15 s** | 652 ms |

### Deployed app (public pages)

| Page | Laptop score | Laptop LCP | Phone score | Phone LCP | Phone TBT | JS (KB) |
|---|---:|---:|---:|---:|---:|---:|
| Landing (`/`) | 89 | 1.50 s | 82 | 4.77 s | 58 ms | 388 |
| Login | 100 | 0.81 s | 87 | 3.93 s | 92 ms | 313 |

## What makes the phone numbers slow

- **The LCP element is text** on every page (a heading or a paragraph), and it is in the HTML on every page except login. LCP still waits ~5 s because the page can't be drawn until the JavaScript bundle has been downloaded and run (Lighthouse's "render delay" phase).
- **One shared chunk is 122 KB** and costs ~0.5–1.7 s of CPU on every page. Lighthouse reports ~70 KB of unused JavaScript per page (~280 KB on the map page).
- **Login (`/auth`)**: `AuthModule` calls `useSearchParams()` and the page wraps it all in `<Suspense>` with no fallback. Next.js then renders the whole page on the client only: the server HTML has no login form (`BAILOUT_TO_CLIENT_SIDE_RENDERING`), so the phone shows a blank page until all of it has run.
- **Dashboard → map**: the map library (267 KB chunk) and `provinces.geojson` (472 KB) load with the page.
- **Form Create**: renders on the client only for the same reason as login (`useSearchParams()` inside `<Suspense>`).

## Follow-up issues and what the fixes measured

Each fix is on its own web-app branch, measured on the same local production build.

| Issue | Fix | Before → after (mobile) |
|---|---|---|
| [#356](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/356) login | The page reads `?page=` and passes it down; the server HTML holds the form | **LCP 8.15 s → 2.69 s, FCP 7.27 s → 2.69 s** (real throttling). Simulated LCP barely moves (5.36 → 5.21 s): Lighthouse's simulation counts the JavaScript run before drawing, even when the text is already in the HTML. |
| [#357](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/357) map | GeoJSON rounded to 4 decimals (~11 m) and lightly simplified; the map loads with `next/dynamic` | **GeoJSON 472 → 139 KB, page 1.70 → 1.31 MB.** TBT unchanged (median 580 ms): the rest is maplibre and the shared chunks. |
| [#358](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/358) Form Create | The page reads `?duplicateFrom=` and passes it down; the server HTML holds the form | LCP 5.74 → 5.42 s, TBT 96 → 79 ms (median of 5; within noise). |

What's left for phones is the JavaScript every page loads (one shared chunk costs ~1.3 s of CPU on a throttled phone, and ~70 KB per page is unused).
