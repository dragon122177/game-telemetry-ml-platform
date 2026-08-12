# Interview guide

Use this guide to explain the engineering decisions in your own words. Do not memorize numbers from a synthetic run as if they were production results.

## 30-second explanation

> AstraArena is a full-stack telemetry and ML operations platform for a live game. It accepts idempotent gameplay batches, stores durable jobs and versioned player features, trains churn and anomaly models, and exposes model health and alerts through a React console. PostgreSQL is the source of truth, Redis carries real-time notifications, and a small C extension accelerates streaming statistics while preserving a Python fallback.

## 90-second explanation

> I designed the project around a realistic operational question: how do raw gameplay events become decisions without sacrificing reliability or auditability? The FastAPI layer validates bounded event batches, checks the player-session relationship, and protects retries with both an idempotency key and canonical checksums. The transaction also enqueues durable feature work.
>
> A worker claims jobs using database row locks and bounded retry backoff. The shared feature contract feeds two scikit-learn pipelines: interpretable logistic regression for churn and Isolation Forest for unusual behavior. Each training run records metrics, feature order, artifact checksum, and an immutable version, and predictions point back to that version.
>
> The React console consumes REST state and Redis-backed WebSocket notifications. PostgreSQL remains authoritative, so missing a Pub/Sub event cannot corrupt the UI. I also included RBAC, Scrypt password hashing, Prometheus metrics, Docker Compose, strict typing, tests, CodeQL, and a CPython C extension with a safe fallback. The data is synthetic, and the documentation clearly separates what works here from what a production rollout would still require.

## Decisions you should understand

### Why two idempotency mechanisms?

The batch key protects a retried HTTP operation and returns its original result. The event checksum catches duplicate logical events that arrive through different batches. Database uniqueness is the final concurrency-safe defense.

### Why PostgreSQL jobs instead of a separate queue?

It keeps event insertion and work scheduling in one atomic transaction and makes job history inspectable. `FOR UPDATE SKIP LOCKED` supports multiple workers. At much higher throughput, a durable stream could be added while retaining the outbox pattern.

### Why Redis Pub/Sub if it can lose messages?

It carries UI notifications, not business truth. Clients reconnect and refresh REST state. If replay were required, Redis Streams or Kafka would be a more appropriate contract.

### Why logistic regression?

It is an interpretable, fast, defensible baseline. Standardization and class balancing are explicit, and signed contributions can be explained. A more complex model should win a measured comparison before adding operational cost.

### Why Isolation Forest?

It can surface unusual combinations without labeled abuse data. Its result is a review signal; it must never be described as proof or used for automatic punishment.

### Why write C inside a Python project?

The extension demonstrates a real performance boundary: Welford statistics process a window in one stable pass without materializing several NumPy operations. The wrapper keeps a tested Python fallback, so portability and correctness remain primary.

### How is model reproducibility handled?

Training seeds are fixed, the ordered feature schema and metrics are stored, artifact bytes are checksummed, and versions are immutable. Production would additionally record data-snapshot IDs, source revisions, environment images, and approved promotion decisions.

### What would you change for production?

Use OIDC, managed secrets, TLS, migrations, managed PostgreSQL/Redis, immutable object storage, durable audit logs, OpenTelemetry, rate limiting, load tests, artifact provenance, privacy controls, drift monitoring, and a human-approved champion/challenger release process.

## Questions to ask the interviewer

- What telemetry volume, latency target, and replay guarantee does the product require?
- Is the main ML risk model quality, feature freshness, inference latency, or operational trust?
- How are model promotion and rollback owned today?
- Which state must be strongly consistent, and where is eventual consistency acceptable?
- How does the team measure the business impact of retention or safety interventions?

## Honest scope statement

> This is a complete reference implementation over synthetic data. It demonstrates the architecture and engineering controls, but I would validate scale, privacy requirements, real labels, and promotion thresholds with the team before treating it as a production solution.
