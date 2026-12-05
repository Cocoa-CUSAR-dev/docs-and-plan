"""Median of the Lighthouse runs per page and mode, as markdown rows.

Reads the <page>-<mode>-<run>.json files that run-lighthouse.sh wrote and prints:
  1. the results table (median of the runs, ready to paste into the report),
  2. every run behind each median, so the spread can be judged,
  3. the computer speed (Lighthouse benchmark index) and when the runs happened.

Usage:  python summarize.py OUT_DIR
Needs:  Python 3.8 or newer, standard library only.

Flutter draws on a canvas, so Lighthouse reports NO_LCP for this app. Then it
gives no LCP, TBT, TTI or performance score, and those columns are left out.
If a run does have an LCP or TBT, the columns appear on their own.
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

LABEL = {
    "login": "Login (`/`)",
    "signup": "Sign-up (`/#/userRegister`)",
    "liff": "LIFF link (`/liff-link`)",
}
MODE_LABEL = {"desktop": "laptop", "mobile": "phone"}


def audit_value(data, audit):
    return data["audits"].get(audit, {}).get("numericValue")


def load_runs(out_dir):
    runs = defaultdict(list)
    problems = []
    env = {"index": [], "time": [], "version": set()}
    for path in sorted(out_dir.glob("*.json")):
        try:
            name, mode, _ = path.stem.rsplit("-", 2)
        except ValueError:
            problems.append(f"{path.name}: file name is not <page>-<mode>-<run>.json")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("runtimeError"):
            problems.append(f"{path.stem}: {data['runtimeError'].get('code')}")
            continue
        sizes = {i["resourceType"]: i for i in data["audits"]["resource-summary"]["details"]["items"]}
        runs[(name, mode)].append(
            {
                "fcp": audit_value(data, "first-contentful-paint"),
                "lcp": audit_value(data, "largest-contentful-paint"),
                "tbt": audit_value(data, "total-blocking-time"),
                "si": audit_value(data, "speed-index"),
                "cls": audit_value(data, "cumulative-layout-shift"),
                "js_kb": sizes.get("script", {}).get("transferSize", 0) / 1024,
                "total_kb": sizes.get("total", {}).get("transferSize", 0) / 1024,
                "reqs": sizes.get("total", {}).get("requestCount"),
            }
        )
        environment = data.get("environment", {})
        if environment.get("benchmarkIndex") is not None:
            env["index"].append(environment["benchmarkIndex"])
        if data.get("fetchTime"):
            env["time"].append(data["fetchTime"])
        if data.get("lighthouseVersion"):
            env["version"].add(data["lighthouseVersion"])
    return runs, problems, env


def values(runs, key):
    return [r[key] for r in runs if r[key] is not None]


def median(runs, key):
    vals = values(runs, key)
    return statistics.median(vals) if vals else None


def seconds(v):
    return "n/a" if v is None else f"{v / 1000:.2f} s"


def millis(v):
    return "n/a" if v is None else f"{round(v):,} ms"


def ordered_pages(runs):
    names = {name for name, _ in runs}
    known = [n for n in LABEL if n in names]
    return known + sorted(names - set(known))


def main(out_dir):
    runs, problems, env = load_runs(out_dir)
    if not runs:
        print(f"No usable runs in {out_dir}", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 1

    pages = ordered_pages(runs)
    has_lcp = any(values(r, "lcp") for r in runs.values())
    has_tbt = any(values(r, "tbt") for r in runs.values())

    header = ["Page", "Mode", "Runs", "FCP"]
    if has_lcp:
        header.append("LCP")
    if has_tbt:
        header.append("TBT")
    header += ["Speed Index", "CLS", "JS (KB)", "Total (KB)", "Requests"]
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * 3 + "---:|" * (len(header) - 3))
    for name in pages:
        for mode in ("desktop", "mobile"):
            r = runs.get((name, mode), [])
            if not r:
                continue
            row = [LABEL.get(name, name), MODE_LABEL[mode], str(len(r)), seconds(median(r, "fcp"))]
            if has_lcp:
                row.append(seconds(median(r, "lcp")))
            if has_tbt:
                row.append(millis(median(r, "tbt")))
            cls = median(r, "cls")
            row += [
                seconds(median(r, "si")),
                "n/a" if cls is None else f"{cls:.3f}",
                f"{median(r, 'js_kb'):,.0f}",
                f"{median(r, 'total_kb'):,.0f}",
                str(median(r, "reqs")),
            ]
            print("| " + " | ".join(row) + " |")

    print("\nEvery run behind the medians (sorted, in seconds):")
    for name in pages:
        for mode in ("desktop", "mobile"):
            r = runs.get((name, mode), [])
            if not r:
                continue
            fcp = sorted(round(v / 1000, 2) for v in values(r, "fcp"))
            si = sorted(round(v / 1000, 2) for v in values(r, "si"))
            with_lcp = len(values(r, "lcp"))
            print(f"- {name}/{MODE_LABEL[mode]}: FCP {fcp} | Speed Index {si} | runs with an LCP: {with_lcp}/{len(r)}")

    print("\nEnvironment:")
    if env["version"]:
        print(f"- Lighthouse {', '.join(sorted(env['version']))}")
    if env["time"]:
        print(f"- Runs from {min(env['time'])} to {max(env['time'])}")
    if env["index"]:
        print(
            f"- Benchmark index {min(env['index']):,.0f} to {max(env['index']):,.0f} "
            f"(median {statistics.median(env['index']):,.0f}; higher is a faster computer)"
        )

    if problems:
        print("\nRuns left out:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1])))
