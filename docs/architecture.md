# Architecture

## System boundaries

AstraArena separates durable state, asynchronous work, real-time notification, and presentation. PostgreSQL is authoritative. Redis carries transient domain events; losing a Pub/Sub message never changes stored business state. The web console recovers by reading the REST API again.

```mermaid
flowchart LR
    C[Game client or service] -->|HTTPS JSON| API[FastAPI]
    API -->|Transaction| DB[(PostgreSQL)]
    DB -->|Claim job| WK[Worker]
    WK -->|Features and predictions| DB
    API -->|Publish after operation| RD[(Redis)]
    RD -->|WebSocket event| UI[React console]
    UI -->|Refresh state| API
```

For local development, SQLite replaces PostgreSQL and an in-process bounded queue replaces Redis. The application service interfaces stay the same.

## Components

### API control plane

The FastAPI process owns HTTP validation, authentication, authorization, transactional services, health checks, metrics, and WebSocket delivery. Route handlers are intentionally thin; ingestion, queries, feature generation, training, and job transitions live in service modules.

### Operational database

The schema groups four concerns:

| Concern | Tables |
| --- | --- |
| Identity and source state | `users`, `players`, `game_sessions`, `telemetry_events` |
| Ingestion | `ingestion_batches` |
| Async execution | `pipeline_jobs` |
| ML operations | `player_features`, `training_runs`, `model_versions`, `predictions`, `alerts` |

Database constraints defend invariants even if callers retry or race:

- one ingestion result per idempotency key;
- one event per session/sequence and one row per canonical event checksum;
- one feature row per player;
- one model type/version pair;
- indexed claim order for queued jobs and indexed time-series access paths.

### Feature worker

Ingestion enqueues a durable `REFRESH_FEATURES` job in the same transaction as its batch record. Workers claim eligible jobs with row locking and `SKIP LOCKED`, update attempt state, and either complete the job or schedule bounded exponential backoff. Multiple PostgreSQL workers can therefore cooperate without claiming the same row.

### ML subsystem

Feature computation produces a stable, named vector. Training creates a run record, evaluates the selected algorithm, serializes its artifact, calculates a checksum, and activates a registry version. Predictions reference the exact version that produced them.

### Event delivery

The API publishes compact domain events such as `telemetry.batch.completed` and `models.training.completed`. Redis Pub/Sub distributes events between API instances. WebSocket consumers receive notifications and then refresh authoritative REST state. Local mode uses bounded queues and drops the oldest notification under pressure rather than growing memory without limit.

### Native extension

The `astra_native` CPython module provides single-pass statistics and feature hashing. `astra_arena.native` hides implementation selection, validates inputs, and supplies a behaviorally equivalent Python fallback.

## Telemetry transaction

```mermaid
sequenceDiagram
    participant G as Game service
    participant A as API
    participant P as PostgreSQL
    participant R as Redis
    G->>A: POST batch + idempotency key
    A->>P: Find prior batch
    alt prior batch exists
        P-->>A: Stored result
        A-->>G: replayed = true
    else new batch
        A->>P: Validate player/session and checksums
        A->>P: Insert events, batch, refresh job
        P-->>A: Commit
        A->>R: batch completed event
        A-->>G: accepted and duplicate counts
    end
```

## Consistency model

- A request is atomic at the database-session boundary.
- Duplicate request retries return the original batch result.
- Event notifications are at-most-once hints; clients re-read state.
- Background work is at-least-once, so handlers must remain idempotent.
- Model artifacts are immutable by version and verified by SHA-256 metadata.

## Scaling path

The reference deployment runs one API and one worker. Horizontal production scaling would add an external identity provider, schema migrations, a managed database and Redis service, immutable object storage for artifacts, OpenTelemetry traces, rate limiting, and a durable stream when replayable event delivery is required.
