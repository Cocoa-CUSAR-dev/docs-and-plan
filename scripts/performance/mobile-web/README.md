# Mobile app (web build): page-speed scripts

The two scripts behind [`docs/performance/mobile-app.md`](../../../docs/performance/mobile-app.md) ([#339](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/339)). Use them to measure again after a release and fill the same tables.

| File | What it does |
|---|---|
| `run-lighthouse.sh` | Runs Lighthouse 12.6.0 on each page, laptop and phone, 5 times each, and saves the raw JSON |
| `summarize.py` | Reads that JSON and prints the median table, every run behind each median, and the computer speed |

## Run it

You need Node.js (for `npx`), Chrome or Chromium, and Python 3.8 or newer. Nothing is installed in the repo.

```bash
# 1. measure (about 5 minutes for the default 30 runs)
bash scripts/performance/mobile-web/run-lighthouse.sh lh-out

# 2. summarise
python scripts/performance/mobile-web/summarize.py lh-out
```

Use an empty folder for each measurement; the script stops if the folder already has `.json` files, so old runs do not mix in. Do not commit the raw JSON.

Options, as environment variables in front of the command:

| Variable | Default | Meaning |
|---|---|---|
| `BASE_URL` | `https://cocoa-cusar-dev.github.io/mobile-app` | Site to test. Use `http://localhost:<port>` for a local build |
| `RUNS` | `5` | Runs per page and mode. The reports use the median of 5 |
| `PAGES` | `login=/ signup=/#/userRegister liff=/liff-link` | `name=path` pairs, separated by spaces. A name must not contain `-` |
| `LIGHTHOUSE` | `npx --yes lighthouse@12.6.0` | Command that starts Lighthouse. Keep 12.6.0 so numbers stay comparable with [#338](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/338) |

Example, one quick run of the login page only:

```bash
RUNS=1 PAGES="login=/" bash scripts/performance/mobile-web/run-lighthouse.sh lh-quick
python scripts/performance/mobile-web/summarize.py lh-quick
```

## Before you run it on the live site

- The login and sign-up pages send one `GET /api/v1/me` to backend-hub on every load, so each run is real (small) traffic. Keep away from the load-test windows ([#331](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/331), [#334](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/334)).
- Nothing here logs in or creates an account. The pages behind login are not covered by these scripts.
- Run on a quiet computer with nothing else open, and write down the benchmark index that `summarize.py` prints: a slower computer gives slower numbers.

## Reading the output

Flutter draws on a canvas, so Lighthouse reports no Largest Contentful Paint (`NO_LCP`) and gives no LCP, TBT, TTI or performance score. `summarize.py` therefore prints FCP, Speed Index, CLS and download size. If a future build does produce an LCP or TBT, the table gets those columns on its own.

A single run can mislead (see [#358](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/358)): look at the "every run" lines before you trust a median.
