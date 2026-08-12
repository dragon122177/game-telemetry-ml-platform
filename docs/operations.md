# Operations runbook

## Service map

| Service | Port | Readiness | Durable state |
| --- | ---: | --- | --- |
| Web console | 3000 | Nginx serves the built bundle | None |
| API | 8000 | `GET /health/ready` | PostgreSQL and model metadata |
| Worker | None | Job-state observation | PostgreSQL jobs/features |
| PostgreSQL | 5432 internal | `pg_isready` | Primary operational state |
| Redis | 6379 internal | `redis-cli ping` | No authoritative state |

## Start and inspect

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f api worker web
curl -fsS http://localhost:8000/health/ready
```

A healthy response reports `status: ready`, database connectivity, event-bus mode/readiness, environment, and native-acceleration status.

## Common operations

### Rebuild features and train models

```bash
docker compose exec api python -m astra_arena.commands.train
```

Training writes a new immutable artifact version and refreshes prediction state. Inspect `/api/v1/models` before and after the operation.

### Verify idempotent ingestion

1. Authenticate and copy the returned token.
2. Post `samples/telemetry-batch.json` with that bearer token.
3. Repeat the same request. The second response should set `replayed` to `true` and return the original batch ID.
4. Change the idempotency key to exercise a new batch.

### Stop without deleting data

```bash
docker compose down
```

Do not add `--volumes` unless removal of local PostgreSQL and model data is intentional.

## Failure handling

### API is not ready

- Inspect `docker compose logs api postgres redis`.
- Confirm PostgreSQL and Redis health.
- Check `DATABASE_URL`, `REDIS_URL`, and token-secret length.
- Verify the model-data volume is writable by the non-root `astra` user.

### Jobs remain queued

- Confirm the worker is running and uses the same database URL as the API.
- Inspect `pipeline_jobs.status`, `attempts`, `available_at`, and `error`.
- A transient failure moves a job to `RETRY_WAIT`; a terminal failure moves it to `FAILED`.
- Correct the underlying condition before manually re-queuing failed work.

### Redis is unavailable

REST requests and stored state remain authoritative, but readiness fails and live notifications stop. Restore Redis, then reconnect clients; they should refresh REST state rather than expect missed Pub/Sub messages to replay.

### Model training fails

- Inspect the `training_runs.error` field and API logs.
- Validate feature count, finiteness, class presence, and model-volume permissions.
- Do not delete the last active artifact during recovery.

## Backup and recovery

Production recovery must treat database and artifact versions as one logical unit. Back up PostgreSQL and immutable artifact storage with documented retention, encryption, restore tests, and recovery-point/recovery-time targets. Redis does not require recovery because it holds notifications only.

## Observability

Scrape `/metrics` for request counts and latency. Alert on readiness failure, elevated 5xx rates, job age, terminal job failures, model-training failures, artifact checksum errors, and sudden changes in prediction/alert distributions.

## Release procedure

1. Require green CI and CodeQL.
2. Review dependency and schema changes.
3. Build immutable images and record their digests.
4. Back up data and apply reviewed migrations.
5. Deploy API and workers, then the console.
6. Validate health, authentication, read paths, ingestion, and one reversible training operation.
7. Roll back the image and active model version if service-level thresholds regress.
