"""Generate docs/handover/erd.md from the live database catalog.

Reads only the catalog (tables, columns, keys), never row data, inside a
read-only transaction.

    pip install asyncpg
    DATABASE_URL=postgresql://... python scripts/erd/generate_erd.py
    python scripts/erd/generate_erd.py --from-json schema.json   # re-render a saved dump
    python scripts/erd/generate_erd.py --dump-json schema.json   # also save the dump

DATABASE_URL is read from the environment only. Never commit it.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import datetime as dt
import json
import os
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "docs" / "handover" / "erd.md"
SKIP = "('pg_catalog','information_schema','public','topology','tiger','tiger_data','neon')"

# (title, schemas drawn in full, extra tables drawn in full, intro)
AREAS = [
    ("Accounts and access", ["auth", "research"], [],
     "Every person has one `auth.user_account`. Roles and permissions decide what they may do; "
     "profile tables (farmer, researcher, processor, hub collector) hang off `user_id`."),
    ("Forms and tasks", ["form"], [],
     "A researcher creates a `task` with one or more `task_form` versions. Forms are made of "
     "sections and questions. Farmers answer in `response` (one row per submission); researcher "
     "edits are kept in `response_correction_log`. `task_recurrence` creates the next task cycle."),
    ("Chat and reminders", ["chat", "notify"], [],
     "The LINE chatbot keeps one `conversation` per user and task while it asks questions, and "
     "stores each answer before the final `form.response` is written. Reminders are scheduled per "
     "task and logged when sent."),
    ("Farmers, farms and plots", ["agriculture"], [],
     "A farmer can own several farms (`farmer_farm`), a farm has plots, and activities, costs and "
     "pest records are kept per farm or plot."),
    ("Harvest and processing", ["collection", "processing"], [],
     "Harvests are recorded per farm/plot and graded, then grouped into processing batches at a "
     "station (fermentation, drying, processing records)."),
    ("Reference data and storage", ["ref", "storage"], [],
     "Lookup lists (`*_constant`) used by the dropdowns, the Thai address hierarchy "
     "province → district → subdistrict, uploaded files and farm geometry."),
]

NOTES = {
    "agriculture.loadtest_answers": "Not created by any migration: left over from load testing. Safe to drop once confirmed.",
}


async def dump(url: str) -> dict:
    import asyncpg

    url = url.replace("postgresql+asyncpg://", "postgresql://")
    url = re.sub(r"[?&](sslmode|ssl|channel_binding)=[^&]*", "", url)
    ssl = None if re.search(r"@(localhost|127\.0\.0\.1)", url) else "require"
    conn = await asyncpg.connect(url, ssl=ssl)
    try:
        async with conn.transaction(readonly=True):
            cols = await conn.fetch(f"""
                select c.table_schema s, c.table_name t, c.column_name col, c.data_type dt, c.udt_name udt,
                       c.is_nullable nul, c.ordinal_position pos
                from information_schema.columns c
                join information_schema.tables tb on tb.table_schema=c.table_schema and tb.table_name=c.table_name
                where tb.table_type='BASE TABLE' and c.table_schema not in {SKIP}
                order by 1,2,pos""")
            pks = await conn.fetch(f"""
                select n.nspname s, cl.relname t, a.attname col
                from pg_constraint co join pg_class cl on cl.oid=co.conrelid
                join pg_namespace n on n.oid=cl.relnamespace
                join unnest(co.conkey) k(attnum) on true
                join pg_attribute a on a.attrelid=cl.oid and a.attnum=k.attnum
                where co.contype='p' and n.nspname not in {SKIP}
                order by 1,2,3""")
            fks = await conn.fetch(f"""
                select n.nspname s, cl.relname t, a.attname col, fn.nspname fs, fcl.relname ft, fa.attname fcol
                from pg_constraint co
                join pg_class cl on cl.oid=co.conrelid join pg_namespace n on n.oid=cl.relnamespace
                join pg_class fcl on fcl.oid=co.confrelid join pg_namespace fn on fn.oid=fcl.relnamespace
                join unnest(co.conkey, co.confkey) k(a1, a2) on true
                join pg_attribute a on a.attrelid=cl.oid and a.attnum=k.a1
                join pg_attribute fa on fa.attrelid=fcl.oid and fa.attnum=k.a2
                where co.contype='f' and n.nspname not in {SKIP}
                order by 1,2,3,4,5,6""")
            uq = await conn.fetch(f"""
                select n.nspname s, cl.relname t, array_agg(a.attname order by a.attname) cols
                from pg_constraint co join pg_class cl on cl.oid=co.conrelid
                join pg_namespace n on n.oid=cl.relnamespace
                join unnest(co.conkey) k(attnum) on true
                join pg_attribute a on a.attrelid=cl.oid and a.attnum=k.attnum
                where co.contype='u' and n.nspname not in {SKIP}
                group by co.oid, n.nspname, cl.relname
                order by 1,2,3""")
            ver = await conn.fetch("""select version, description from public.flyway_schema_history
                                      where success order by installed_rank desc limit 1""")
    finally:
        await conn.close()
    return {
        "columns": [dict(r) for r in cols],
        "pks": [dict(r) for r in pks],
        "fks": [dict(r) for r in fks],
        "uniques": [{"s": r["s"], "t": r["t"], "cols": list(r["cols"])} for r in uq],
        "flyway": [dict(r) for r in ver],
    }


def short_type(c: dict) -> str:
    t = c["udt"] if c["dt"] in ("USER-DEFINED", "ARRAY") else c["dt"]
    t = {
        "character varying": "varchar", "timestamp with time zone": "timestamptz",
        "timestamp without time zone": "timestamp", "double precision": "float8",
        "time without time zone": "time", "_int4": "int_array", "_text": "text_array",
    }.get(t, t)
    return re.sub(r"[^A-Za-z0-9_]", "_", t)


def render(d: dict) -> str:
    tables: dict[str, list[dict]] = collections.OrderedDict()
    for c in d["columns"]:
        tables.setdefault(f'{c["s"]}.{c["t"]}', []).append(c)
    pk = collections.defaultdict(set)
    for r in d["pks"]:
        pk[f'{r["s"]}.{r["t"]}'].add(r["col"])
    single_unique = collections.defaultdict(set)
    for r in d["uniques"]:
        if len(r["cols"]) == 1:
            single_unique[f'{r["s"]}.{r["t"]}'].add(r["cols"][0])
    fks, seen = [], set()
    for f in d["fks"]:
        k = (f'{f["s"]}.{f["t"]}', f["col"], f'{f["fs"]}.{f["ft"]}')
        if k not in seen:
            seen.add(k)
            fks.append(k)
    fk_cols = collections.defaultdict(set)
    for child, col, _ in fks:
        fk_cols[child].add(col)
    nullable = {(f'{c["s"]}.{c["t"]}', c["col"]): c["nul"] == "YES" for c in d["columns"]}

    def name(full: str) -> str:
        return full.split(".", 1)[1]

    def is_one_to_one(child: str, col: str) -> bool:
        return pk[child] == {col} or col in single_unique[child]

    def rel(child: str, col: str, parent: str) -> str:
        left = "|o" if nullable[(child, col)] else "||"
        right = "o|" if is_one_to_one(child, col) else "o{"
        return f'    {name(parent)} {left}--{right} {name(child)} : "{col}"'

    version = d["flyway"][0] if d["flyway"] else None
    out = [
        "---",
        "sidebar_position: 1",
        "title: Database ERD",
        "---",
        "",
        "# Database ERD",
        "",
        ":::info[Generated]",
        f"Generated from the live database catalog on {dt.date.today().isoformat()}"
        + (f', schema version **V{version["version"]}** (`V{version["version"]}__{version["description"].replace(" ", "_")}`)' if version else "")
        + f". {len(tables)} tables, {len(fks)} foreign keys. "
        "Regenerate with `scripts/erd/generate_erd.py` after a migration; do not edit by hand.",
        ":::",
        "",
        "How to read the diagrams:",
        "",
        "- Each box is a table. **PK** marks the primary key, **FK** a foreign key.",
        "- `||--o{` means one parent row has zero or more child rows; `||--o|` means zero or one.",
        "  A `|o` end means the foreign key may be empty.",
        "- Tables from another area are drawn as empty boxes so the links stay visible.",
        "- Links to lookup tables (`ref.*_constant`) and the address tables are left out of the area diagrams",
        "  to keep them readable; they are listed under each diagram and drawn in the last section.",
        "",
        "The schema itself is owned by the `database` repo (Flyway migrations `V1`…). "
        "Tables live in Postgres schemas (`auth`, `form`, `agriculture`, …); the diagrams show table names only, "
        "which are unique across schemas.",
        "",
    ]

    drawn_somewhere = set()
    for title, schemas, extra, intro in AREAS:
        members = [t for t in tables if t.split(".")[0] in schemas or t in extra]
        drawn_somewhere.update(members)
        is_ref_area = "ref" in schemas
        area_fks = []
        lookups = collections.defaultdict(set)
        for child, col, parent in fks:
            in_child, in_parent = child in members, parent in members
            if not is_ref_area and parent.startswith("ref."):
                if in_child:
                    lookups[child].add(f"`{col}` → `{parent}`")
                continue
            if not is_ref_area and child.startswith("ref."):
                continue
            # Draw a table's own outgoing links; incoming links from other areas
            # only when they are one-to-one profiles (e.g. farmer -> user_account).
            if in_child or (in_parent and is_one_to_one(child, col)):
                area_fks.append((child, col, parent))
        stubs = sorted({p for c, _, p in area_fks if p not in members} | {c for c, _, p in area_fks if c not in members})

        out += [f"## {title}", "", intro, "", "```mermaid", "erDiagram"]
        for child, col, parent in area_fks:
            out.append(rel(child, col, parent))
        for t in members:
            out.append(f"    {name(t)} {{")
            for c in tables[t]:
                keys = []
                if c["col"] in pk[t]:
                    keys.append("PK")
                if c["col"] in fk_cols[t]:
                    keys.append("FK")
                out.append(f'        {short_type(c)} {c["col"]}{" " + ",".join(keys) if keys else ""}')
            out.append("    }")
        for s in stubs:
            out.append(f"    {name(s)} {{")
            out.append("    }")
        out += ["```", ""]
        out.append("| Table | Note | Lookups |")
        out.append("|---|---|---|")
        for t in members:
            note = NOTES.get(t, "")
            out.append(f"| `{t}` | {note} | {', '.join(sorted(lookups[t]))} |")
        out.append("")

    missing = [t for t in tables if t not in drawn_somewhere]
    if missing:
        out += ["## Not grouped", "", ", ".join(f"`{t}`" for t in missing), ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-json")
    ap.add_argument("--dump-json")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.from_json:
        data = json.loads(Path(a.from_json).read_text(encoding="utf-8"))
    else:
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise SystemExit("Set DATABASE_URL (read from the environment only).")
        data = asyncio.run(dump(url))
        if a.dump_json:
            Path(a.dump_json).write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(render(data) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
