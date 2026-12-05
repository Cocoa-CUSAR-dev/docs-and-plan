#!/usr/bin/env bash
# Page-speed runs for the mobile app's web build (docs-and-plan#339).
#
# Runs Lighthouse (performance category only) on each page, laptop and phone,
# RUNS times each, one after another. Raw JSON goes to OUT_DIR as
# <page>-<mode>-<run>.json; summarize.py turns those into the report tables.
#
# Usage:   bash run-lighthouse.sh [OUT_DIR]          (default OUT_DIR: lh-out)
# Needs:   Node.js (for npx) and Chrome or Chromium installed.
# Options (environment variables):
#   BASE_URL    site to test      (default: https://cocoa-cusar-dev.github.io/mobile-app)
#   RUNS        runs per page and mode (default: 5, the median of 5 is what the reports use)
#   PAGES       space-separated name=path pairs. Names must not contain "-".
#               default: "login=/ signup=/#/userRegister liff=/liff-link"
#   LIGHTHOUSE  command to start Lighthouse (default: npx --yes lighthouse@12.6.0,
#               the version the web app report #338 used)
#
# Example, 1 run of the login page against a local build:
#   BASE_URL=http://localhost:8080 RUNS=1 PAGES="login=/" bash run-lighthouse.sh /tmp/lh-test
#
# Before you run it against production: the login and sign-up pages send one
# GET /api/v1/me to backend-hub on every load, so a run is real traffic. Keep
# away from the load-test windows (#331, #334), and do not run it in a loop.

set -u

BASE_URL="${BASE_URL:-https://cocoa-cusar-dev.github.io/mobile-app}"
BASE_URL="${BASE_URL%/}"
RUNS="${RUNS:-5}"
PAGES="${PAGES:-login=/ signup=/#/userRegister liff=/liff-link}"
LIGHTHOUSE="${LIGHTHOUSE:-npx --yes lighthouse@12.6.0}"
OUT="${1:-lh-out}"

mkdir -p "$OUT" || exit 1
if compgen -G "$OUT/*.json" >/dev/null; then
  echo "$OUT already holds .json files. Pick an empty folder so old runs do not mix in." >&2
  exit 1
fi
rm -f "$OUT/failures.txt"

echo "Testing $BASE_URL, $RUNS run(s) per page and mode, results in $OUT"
for entry in $PAGES; do
  name="${entry%%=*}"
  path="${entry#*=}"
  for i in $(seq 1 "$RUNS"); do
    for mode in mobile desktop; do
      extra=""
      [ "$mode" = desktop ] && extra="--preset=desktop"
      # $LIGHTHOUSE and $extra are left unquoted on purpose: they hold several words.
      if $LIGHTHOUSE "$BASE_URL$path" --only-categories=performance $extra \
           --output=json --output-path="$OUT/$name-$mode-$i.json" \
           --chrome-flags="--headless=new" --quiet >/dev/null 2>"$OUT/$name-$mode-$i.err"; then
        rm -f "$OUT/$name-$mode-$i.err"
      else
        echo "FAILED $name $mode $i (see $OUT/$name-$mode-$i.err)" | tee -a "$OUT/failures.txt" >&2
      fi
    done
  done
  echo "finished $name at $(date +%H:%M:%S)"
done

if [ -f "$OUT/failures.txt" ]; then
  echo "Some runs failed, see $OUT/failures.txt" >&2
  exit 1
fi
echo "Done. Next: python summarize.py $OUT"
