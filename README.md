# AstraArena

[![CI](https://github.com/dragon122177/game-telemetry-ml-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/dragon122177/game-telemetry-ml-platform/actions/workflows/ci.yml)
[![CodeQL](https://github.com/dragon122177/game-telemetry-ml-platform/actions/workflows/codeql.yml/badge.svg)](https://github.com/dragon122177/game-telemetry-ml-platform/actions/workflows/codeql.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-18A57A.svg)](LICENSE)

**A production-minded game telemetry and machine-learning operations platform.**

AstraArena receives gameplay events, maintains player features, trains versioned churn and anomaly models, raises operational alerts, and exposes the result through a real-time React console. It is a self-contained reference implementation built with synthetic data—no player records, company data, or proprietary code are included.

## Why this project exists

Live games generate a continuous stream of events, but raw events are not yet useful decisions. This project demonstrates the complete path from a validated, idempotent telemetry contract to operational ML predictions:

- reliable ingestion with duplicate protection and database constraints;
- background feature-refresh jobs with locking, bounded retries, and backoff;
- reproducible churn and behavioral-anomaly training;
- versioned, checksummed model artifacts and prediction explanations;
- role-based API access, audit-friendly state, health checks, and metrics;
- a responsive control plane for players, models, alerts, and pipeline health;
- a native C extension for fast streaming statistics, with a Python fallback.

## Architecture

```mermaid
flowchart TB
    G[Game services] -->|Telemetry batches| A[FastAPI control plane]
    A --> P[(PostgreSQL)]
    A --> R[(Redis event bus)]
    P --> W[Feature worker]
    W --> M[ML training and scoring]
    M --> P
    A --> O[Prometheus metrics]
    R --> S[WebSocket stream]
    P --> A
    A --> U[React operations console]
    S --> U
```

SQLite and a local in-process event bus are used by default for a zero-configuration developer experience. Docker Compose switches the same application to PostgreSQL and Redis.

## Main capabilities

| Area | Implementation |
| --- | --- |
| Telemetry | Batch validation, idempotency keys, event checksums, replay detection, unique sequence constraints |
| Data platform | Async SQLAlchemy, indexed operational tables, PostgreSQL row locking, deterministic synthetic seed |
| ML | Logistic regression for churn, Isolation Forest for anomalies, feature versioning, evaluation metrics |
| MLOps | Training runs, artifact registry, SHA-256 integrity checks, active-version lifecycle, explanations |
| Reliability | Durable job state, `SKIP LOCKED` claiming, retry backoff, liveness/readiness probes |
| Security | Scrypt password hashing, signed short-lived tokens, RBAC, strict input bounds, security headers |
| Observability | Prometheus counters/histograms, model-health summaries, alerts, structured health responses |
| Real time | Redis Pub/Sub in Docker, WebSockets at the edge, bounded local queues for development |
| Performance | CPython C extension implementing Welford statistics and FNV-1a feature hashing |
| Delivery | Locked dependencies, Docker images, backend/frontend tests, coverage gate, CodeQL, Dependabot |

## Technology

- **Backend:** Python 3.12, FastAPI, Pydantic, async SQLAlchemy
- **Data:** PostgreSQL 16, SQLite for local development, Redis 7
- **ML:** scikit-learn, NumPy, joblib
- **Native:** CPython C API
- **Frontend:** React 19, TypeScript, Vite, Recharts
- **Operations:** Docker Compose, Prometheus metrics, GitHub Actions, CodeQL

## Run the complete platform

Requirements: Docker Engine with Compose v2.

```bash
git clone https://github.com/dragon122177/game-telemetry-ml-platform.git
cd game-telemetry-ml-platform
docker compose up --build
```

Then open:

- Console: <http://localhost:3000>
- OpenAPI: <http://localhost:8000/docs>
- Readiness: <http://localhost:8000/health/ready>
- Prometheus metrics: <http://localhost:8000/metrics>

The first startup creates the schema, loads a deterministic 96-player synthetic dataset, builds features, and trains both models.

### Demo accounts

All three accounts use the password `AstraArena!2026`.

| Email | Role | Access |
| --- | --- | --- |
| `admin@astra-arena.local` | Admin | All operations |
| `ml@astra-arena.local` | ML engineer | Ingestion, training, alert operations |
| `analyst@astra-arena.local` | Analyst | Read-only dashboards |

These credentials are deliberately local and must never be reused in a deployed environment.

## Local development

Requirements: Python 3.12, a C compiler, [uv](https://docs.astral.sh/uv/), Node.js 22, and npm.

```bash
cp .env.example .env
make install
make check
```

Run the API and console in separate terminals:

```bash
make dev
make web
```

Useful commands:

```bash
make seed      # idempotently prepare the synthetic environment
make train     # rebuild features and train all model types
make test      # backend and frontend tests
make build     # Python package/native extension and production web bundle
```

## API flow

Authenticate first:

```bash
curl -s http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@astra-arena.local","password":"AstraArena!2026"}'
```

Use the returned bearer token to call the protected endpoints:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/overview` | Operational and model-health summary |
| `GET` | `/api/v1/players` | Searchable player risk view |
| `POST` | `/api/v1/telemetry/batches` | Idempotent telemetry ingestion |
| `GET` | `/api/v1/models` | Versioned model registry |
| `POST` | `/api/v1/models/train` | Feature rebuild and model training |
| `GET` | `/api/v1/alerts` | Current detection and retention alerts |
| `POST` | `/api/v1/alerts/{id}/acknowledge` | Alert state transition |
| `WS` | `/api/v1/live?token=...` | Live domain-event stream |

An executable ingestion body is available in [`samples/telemetry-batch.json`](samples/telemetry-batch.json). Change its idempotency key before sending it again to create a new batch; keeping the key intentionally returns the original result.

## Machine-learning design

The shared `gameplay-v1` feature schema contains nine behavior and experience signals: activity, session length, win rate, actions per minute, latency, purchases, inactivity, headshot ratio, and economy volatility.

- **Churn:** a standardized, class-balanced logistic regression. The registry stores ROC AUC, accuracy, precision, recall, and Brier score. Per-player explanations rank signed feature contributions.
- **Anomaly detection:** a standardized Isolation Forest with a deterministic seed. Its alert threshold is derived from the training-score distribution.

The included metrics validate the pipeline mechanics, not real-world model performance. Synthetic labels are intentionally transparent and should not be presented as production evidence. See [ML lifecycle](docs/ml-lifecycle.md) for the promotion and monitoring strategy.

## Native acceleration

`native/astra_native.c` implements streaming mean/variance with Welford's algorithm and deterministic FNV-1a hashing through the CPython API. A safe Python implementation is selected automatically when the extension is unavailable, so correctness does not depend on native compilation.

The readiness response reports whether native acceleration is active.

## Quality and security

`make check` is the same quality gate used by CI:

- Ruff formatting and linting;
- strict MyPy analysis;
- Pytest with branch coverage and an 80% minimum;
- TypeScript project checks;
- Vitest component tests;
- optimized Vite production build.

CodeQL separately analyzes Python, JavaScript/TypeScript, and the C extension. Security assumptions and production hardening work are documented in [`docs/security.md`](docs/security.md).

## Documentation

- [Architecture and data flow](docs/architecture.md)
- [ML lifecycle](docs/ml-lifecycle.md)
- [Operations runbook](docs/operations.md)
- [Security model](docs/security.md)
- [Interview study guide](docs/interview-guide.md)
- [Guía de estudio en español](docs/guia-de-estudio-es.md)
- [Contributing](CONTRIBUTING.md)

## Scope

This repository is intentionally substantial, but it is still a reference system. A production deployment would add managed secrets, database migrations, TLS termination, immutable artifact storage, an external identity provider, tracing, retention policies, load tests, and a reviewed model-promotion process.

## License

[MIT](LICENSE)
