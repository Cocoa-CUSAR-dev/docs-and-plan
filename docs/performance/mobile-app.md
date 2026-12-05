---
sidebar_position: 2
title: Mobile app (web build)
---

# Mobile app, web build: page speed (2026-12-05)

For [docs-and-plan#339](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/339), part of the performance work in [#322](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/322). This covers the Flutter **web build** only, the one on GitHub Pages. The native Android and iOS app on real phones is not measured here; it stays in [#330](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/330).

## Summary

- **On a laptop the app draws its first screen at 0.5 s and has drawn everything by about 2 s** (Speed Index 2.0–2.1 s).
- **On a phone over slow 4G the first screen takes about 8.4 s**, and the numbers barely move between runs (8.1–9.0 s, apart from one outlier run). Every page is the same app, so each one downloads the same **3.6 MB in 25 requests** (3.3 MB for the LIFF link page) before it can draw. On the phone profile the first paint and the finished drawing come together (FCP = Speed Index), so no text or image is painted before the app draws.
- **About three quarters of the download is two files**: `canvaskit.wasm` (1.5 MB, Flutter's drawing engine) and `main.dart.js` (1.26 MB compressed, about 4.4 MB unpacked).
- **Two smaller things are easy to trim**: `maplibre-gl.js` (207 KB, from unpkg) loads on every page although only the register forms (farm, plot, hub, processing station and the dynamic forms) show a map, and `bg.png` is 293 KB.
- **Lighthouse cannot score this app.** Flutter draws on a canvas, so the browser reports no Largest Contentful Paint (`NO_LCP`), and Lighthouse cannot compute LCP, TBT, TTI or the performance score. The tables below use FCP, Speed Index, CLS and download size instead.
- **Not measured yet**: the pages behind login (home, task form, the register forms with the map, the guided tour) and the native app.

## How it was measured

- **Tool**: Lighthouse 12.6.0 (the same as [#338](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/338)), performance category only, headless Chrome 158 on a Windows 11 computer. Laptop: `--preset=desktop`. Phone: Lighthouse's default mobile profile, which simulates slow 4G (150 ms round trip, 1.6 Mbps) and a 4× slower CPU.
- **5 runs per page and mode**, 30 runs in all, one after another with nothing else running, on 2026-12-05 between 16:38 and 16:49 UTC. The table shows the median.
- **The build**: the deployed one, `https://cocoa-cusar-dev.github.io/mobile-app/`, built from mobile-app `main` at `013b919` (deployed 2026-11-22). `dev` is four pull requests ahead of it ([#87](https://github.com/Cocoa-CUSAR-dev/mobile-app/pull/87) forgot password, [#88](https://github.com/Cocoa-CUSAR-dev/mobile-app/pull/88) address picker, [#89](https://github.com/Cocoa-CUSAR-dev/mobile-app/pull/89) design contrast, [#90](https://github.com/Cocoa-CUSAR-dev/mobile-app/pull/90) back after submit), so these numbers describe `main`, not `dev`.
- **Pages** (none needs a login): login `/`, sign-up `/#/userRegister`, and the LIFF link page `/liff-link`, which is where the LINE register link goes. The forgot-password page is not in the table: it exists only on `dev`, so the deployed build does not have it.
- **What the app calls while it loads**: the login and sign-up pages each send one `GET /api/v1/me` to backend-hub (no token, so it answers 401, after a CORS preflight). It took 287 ms (median, range 268–309 ms) from Bangkok with backend-hub warm. Nothing was written and no account was used. The LIFF link page calls LINE's API (`contextToken`) instead of backend-hub.
- **Computer speed**: Lighthouse's benchmark index was 2,140–4,180 over the runs (median 3,471; higher is faster), so a real low-end phone will differ.
- **To measure again**: the two scripts that made these tables are in [`scripts/performance/mobile-web`](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/tree/main/scripts/performance/mobile-web) (`run-lighthouse.sh` for the runs, `summarize.py` for the median table). The README there lists the options and what to check before running on the live site.

## Results

Median of 5 runs. JS and total are transfer sizes after compression.

| Page | Mode | FCP | Speed Index | CLS | JS (KB) | Total (KB) | Requests |
|---|---|---:|---:|---:|---:|---:|---:|
| Login (`/`) | laptop | 0.50 s | 2.03 s | 0 | 1,576 | 3,642 | 25 |
| Login (`/`) | phone | **8.45 s** | 8.45 s | 0 | 1,576 | 3,642 | 25 |
| Sign-up (`/#/userRegister`) | laptop | 0.48 s | 2.10 s | 0 | 1,576 | 3,642 | 25 |
| Sign-up (`/#/userRegister`) | phone | **8.44 s** | 8.45 s | 0 | 1,576 | 3,642 | 25 |
| LIFF link (`/liff-link`) | laptop | 0.52 s | 1.99 s | 0 | 1,585 | 3,303 | 25 |
| LIFF link (`/liff-link`) | phone | **8.08 s** | 8.32 s | 0 | 1,585 | 3,303 | 25 |

CLS is 0 everywhere, so layout shift needs no work.

Every run behind these medians, so you can judge the spread:

| Page | Mode | FCP, all runs | Speed Index, all runs |
|---|---|---|---|
| Login | laptop | 0.48, 0.49, 0.50, 0.52, 0.52 s | 2.00, 2.02, 2.03, 2.15, 2.15 s |
| Login | phone | 8.38, 8.41, 8.45, 8.95, 8.99 s | 8.38, 8.41, 8.45, **12.31, 13.70** s |
| Sign-up | laptop | 0.47, 0.48, 0.48, 0.50, 0.51 s | 2.04, 2.10, 2.10, 2.11, 2.12 s |
| Sign-up | phone | 8.36, 8.41, 8.44, 8.45, 8.58 s | 8.36, 8.44, 8.45, 8.46, 8.59 s |
| LIFF link | laptop | 0.49, 0.49, 0.52, 0.54, 0.92 s | 1.92, 1.98, 1.99, 2.07, 3.53 s |
| LIFF link | phone | **1.86**, 8.06, 8.08, 8.32, 8.52 s | 8.06, 8.08, 8.32, 9.30, 9.34 s |

Three runs stand out: two login phone runs have a Speed Index of 12.3 and 13.7 s, and one LIFF link phone run has an FCP of 1.86 s. The medians are not affected, but treat a single run with care. The cause of these three was not looked into.

## What is downloaded

The login page, one phone run, sizes after compression:

| File | Size | Note |
|---|---:|---|
| `canvaskit.wasm` (www.gstatic.com) | 1,532 KB | Flutter's drawing engine |
| `main.dart.js` | 1,262 KB | the app (about 4.4 MB unpacked) |
| `bg.png` | 293 KB | background image; not loaded by the LIFF link page |
| `maplibre-gl.js` (unpkg.com) | 207 KB | the map library, loaded on every page |
| Roboto font (fonts.gstatic.com) | 63 KB | |
| `logo.png` | 57 KB | |
| Sentry (browser.sentry-cdn.com) | 43 KB | error tracking |
| LINE LIFF SDK (static.line-scdn.net) | 35 KB | |

## What the numbers mean

- **A phone waits for the download.** `canvaskit.wasm` and `main.dart.js` are 2.8 MB of the 3.6 MB, and on the simulated slow 4G the app cannot draw until both have arrived and run. A laptop gets the same files in a fraction of a second.
- **Every page costs the same**, because it is one app: the first visit pays for the whole thing, whichever page it opens on. A repeat visit is not measured here (Lighthouse starts each run with an empty cache).
- **Two files serve only some screens**: the map library (the farm, plot, hub, processing station and dynamic register forms) and the background image (not the LIFF link page).

## Follow-ups to open if the team agrees

These are ideas from the numbers above; none has been tried, and only the first has an issue so far.

1. Load `maplibre-gl.js` only on the screens that show a map (207 KB less on every other page). Tracked in [#377](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/377).
2. Shrink `bg.png` (293 KB).
3. Look at what a farmer sees during the first 8 seconds on a slow phone (a loading screen or a blank page), and at the Flutter web build options for a smaller first download.
4. Measure the pages behind login, and the native app on real phones ([#330](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/330)).
5. Measure again once `dev` is released: the build measured here is `main` from 2026-11-22.
6. Find out whether the login page waits for `GET /api/v1/me` when backend-hub is cold. This run had it warm (the 20 s cold start of [#326](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/326) is fixed in `dev` but not released).

## Limits of this report

- **Simulated, not a real phone.** Lighthouse models slow 4G and a slower CPU on one computer. A low-end Android phone will differ, in either direction.
- **The web build is not the native app.** Farmers use the Android and iOS app; these numbers describe the version in a browser, which is also what the LINE link opens.
- **Flutter draws on a canvas**, so LCP, TBT and INP cannot be measured with Lighthouse here, and the numbers are not comparable with the Next.js pages in [the web app report](./web-app.md). Frame times and jank need Flutter DevTools on a device.
- **Only pages that need no login.** The home page, the task forms and the register forms with a map (farm, plot, hub, processing station) were not measured: that needs a real account on the live backend.
