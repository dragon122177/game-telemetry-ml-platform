# Contributing

Thanks for improving AstraArena. Keep changes focused, tested, and easy to review.

## Development workflow

1. Create a short-lived branch from `main`.
2. Install locked dependencies with `make install`.
3. Add tests for changed behavior.
4. Run `make check` before opening a pull request.
5. Describe behavior, risk, and verification in the pull request.

## Engineering expectations

- Treat database state as the source of truth; real-time events are notifications.
- Keep ingestion idempotent and transactions atomic.
- Do not weaken schema bounds, authorization, or integrity checks without a documented reason.
- Keep model training reproducible by fixing seeds and recording feature schemas and metrics.
- Do not commit credentials, generated model artifacts, local databases, or private data.
- Prefer small migrations and backward-compatible API changes.

## Commit style

Use an imperative subject with a useful scope, for example:

```text
feat(telemetry): reject unknown player-session pairs
test(models): cover artifact checksum validation
docs(operations): add rollback procedure
```

## Reporting security issues

Do not open a public issue for a suspected vulnerability. Follow [`SECURITY.md`](SECURITY.md).
