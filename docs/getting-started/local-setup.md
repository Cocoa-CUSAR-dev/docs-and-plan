---
sidebar_position: 1
---

# Local Setup

Bring the system up in this order — everything depends on the database.

```mermaid
flowchart LR
    A[1. Database<br/>NeonDB + schema] --> B[2. backend-hub<br/>FastAPI :8000]
    B --> D[3. Researcher web app<br/>Next.js]
    B --> E[3. Flutter mobile app]
```

## 1. Database (PostgreSQL on NeonDB)

Full details: [Database component page](/docs/components/database).

1. Create a project + database at [neon.tech](https://neon.tech).
2. Enable extensions:

   ```sql
   CREATE EXTENSION IF NOT EXISTS pgcrypto;
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```

3. Apply the schema:

   ```bash
   psql "postgresql://<user>:<password>@<host>/<dbname>?sslmode=require" -f schema.sql
   ```

4. Load seed data (optional): `psql "postgresql://..." -f seed.sql`

:::note[Who owns the schema now]
The files above are the June handover. Since the migration, the [`database`](https://github.com/Cocoa-CUSAR-dev/database) repo owns the schema as numbered Flyway migrations, and backend-hub never changes it itself.
:::

:::danger[Do NOT run other.sql as-is]

`other.sql` (the `ref.*_constant` sync triggers) is **truncated and not valid SQL** — the full trigger functions only exist in `backup.sql`, which sits at the CAPSTONE root **next to** (not inside) the transfer folder. Restore them from there first. See [Critical Issue C1](/docs/critical-issues#c1).

Extra trap: `backup.sql` is saved as **UTF-16** — convert before use or `psql`/grep will choke on it:

```bash
iconv -f UTF-16LE -t UTF-8 backup.sql > backup_utf8.sql
```

:::

## 2. backend-hub ([`backend-hub`](https://github.com/Cocoa-CUSAR-dev/backend-hub) repo)

One backend serves the web app, the mobile app and the LINE chatbot. It replaces the Kotlin web backend (`:3001`) and the Go mobile backend (Docker) that earlier versions of this page described; both are retired.

Prerequisites: **Python 3.12+** and the database from step 1.

```bash
cp .env.sample .env   # fill in real values
python -m venv .venv && source .venv/bin/activate   # on Windows: source .venv/Scripts/activate
pip install -e ".[dev]"
uvicorn src.main:app --reload
```

- Server: `http://localhost:8000`.
- `DATABASE_URL` must start with `postgresql+asyncpg://` (not the plain `postgresql://` the old Go and Kotlin services used).
- Every setting is in `src/config.py` and listed in `.env.sample`. Tests (`pytest`) need no real `.env`.
- Windows with Smart App Control, tests and checks: see the repo's README.

## 3a. Researcher web app (`researcher-web-app-transfer-2026-05-16/`)

Next.js 16 + React 19, uses `pnpm`. The client never calls the backend directly — all requests proxy through the Next.js server (see [Researcher Web App](/docs/components/researcher-web) for why).

```bash
pnpm install
pnpm dev
```

Set `BACKEND_URL` to your backend-hub, for example `http://localhost:8000`.

Quality check before committing: `pnpm qc` (ESLint + TypeScript), tests with Playwright.

## 3b. Flutter mobile app (`cocoa-app-poc-0.2/`)

Prerequisites: Flutter 3.9+, Dart SDK ^3.9.2.

```bash
flutter pub get
flutter run
```

The app talks to the deployed backend-hub by default. To use your own, build with `--dart-define=API_BASE_URL=http://localhost:8000` (on an Android emulator the computer is `10.0.2.2`, so use `http://10.0.2.2:8000`).

The app is **offline-first**: submissions queue locally with `pending` status and sync when connectivity returns — keep that in mind when testing against a local backend.

## Test accounts

Seed data creates users for every role, **all sharing one bcrypt hash** (dev only — never reuse seed near production). Role names in the live DB are lowercase: `admin`, `researcher`, `farmer`, `hub_collector`, `processor`.

:::warning
Old component READMEs claim roles are `ADMIN`, `RESEARCHER`, `COLLECTOR` — that is **wrong** (uppercase, and the set differs). Trust the database, not the old READMEs. See [Critical Issues](/docs/critical-issues#r2).
:::
