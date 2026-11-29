---
sidebar_position: 1
---

# Architecture Overview

## Components

```mermaid
flowchart TB
    subgraph clients [Field & Research Clients]
        MOBILE[Flutter Mobile App<br/>offline-first, BLoC]
        WEB[Next.js Researcher Web App<br/>MUI, MapLibre, Chart.js]
        LINE[LINE OA + LIFF<br/>farmers' chat]
    end

    HUB[backend-hub<br/>FastAPI, SQLAlchemy, on Vercel]

    MOBILE -->|REST /api/v1, JWT| HUB
    WEB -->|Next.js server proxies all calls| HUB
    LINE -->|webhook + LIFF| HUB

    HUB --> DB[(PostgreSQL + PostGIS on NeonDB<br/>8 schemas)]
```

Key structural facts:

- **One backend, one database.** backend-hub serves the mobile app, the researcher web app and the LINE chatbot. It replaced the Go server (mobile) and the Kotlin server (web) the project was handed over with ([#257](https://github.com/Cocoa-CUSAR-dev/docs-and-plan/issues/257)); their pages under Components are kept for reference. Schema changes are Flyway migrations in the `database` repo.
- **The web app never calls the backend from the browser.** All requests go through the Next.js server, which holds the credentials. This was a deliberate decision to keep environment variables out of the client build and make Docker images environment-agnostic.
- **The mobile app is offline-first.** Form submissions queue locally (`pending`) and sync in the background; conflicts resolve by timestamp + UUID.
- **Dynamic forms are the core mechanism.** Researchers define tasks/forms (`form` schema: task → task_form → section → question); backend-hub serves the schema to mobile and LINE, then dissects submitted payloads into domain tables rather than storing blobs.

## Data model — traceability chain

The database's backbone is the FK-enforced chain from farm to processed batch:

```mermaid
flowchart LR
    FARM[farm] --> PLOT[plot] --> HV[harvest] --> HC[harvest_collection] --> BATCH[batch]
    BATCH --> FERM[fermentation_batch]
    BATCH --> DRY[drying_batch]
    BATCH --> PR[processing_record]
```

The 8 database schemas map one-to-one to business domains:

| Schema | Domain |
|---|---|
| `auth` | Users, roles, permissions (RBAC) |
| `ref` | Lookup data (provinces, breeds, grades, …) — *also contains trigger-maintained mirror tables, see [D5b](/docs/database/fix-decisions#d5b)* |
| `agriculture` | Farmers, farms, plots, activities |
| `collection` | Harvests and collection into batches |
| `processing` | Hubs, stations, batches, fermentation, drying |
| `storage` | Geometry (PostGIS) and generic file store |
| `form` | Dynamic form engine (tasks, questions, responses) |
| `research` | Research tasks and assignments |

Full ER diagrams and findings: [Database Review](/docs/database/db-review).

## Reference diagrams

Handed-over SVGs, viewable on the [Diagrams page](/docs/architecture/diagrams):

- **System architecture** (v1 and v2)
- **Entity hierarchy**
- **Data submission sequence**
- **DB fix roadmap**

## Tech stack summary

| Layer | Tech | Notes |
|---|---|---|
| Database | PostgreSQL (NeonDB) + PostGIS + pgcrypto | UUID PKs everywhere; migrations are Flyway, in the `database` repo |
| Backend (backend-hub) | Python 3.12, FastAPI, SQLAlchemy (asyncpg), LiteLLM, on Vercel | Replaced the Kotlin web backend and the Go mobile backend; rules in its `CONVENTIONS.md` |
| Web frontend | Next.js 16, React 19, MUI 7, MapLibre, Chart.js | pnpm, Playwright tests |
| Mobile | Flutter 3.9+, BLoC, MapLibre GL | Offline-first, Material 3, Thai font |
