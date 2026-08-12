# Security model

## Trust boundaries

```mermaid
flowchart TB
    X[Untrusted caller] -->|Validated HTTPS request| A[API boundary]
    A -->|Parameterized SQL| D[(Operational database)]
    A -->|Domain event| R[(Redis)]
    W[Trusted worker] --> D
    W --> F[Model artifact volume]
```

The API treats all request bodies, tokens, query parameters, and telemetry payloads as untrusted. The database, worker, Redis connection, and artifact store belong on private networks in production.

## Implemented controls

- Scrypt password derivation with a random salt and constant-time verification;
- signed HS256 tokens with issuer, audience, issued-at, and expiry claims;
- database lookup on every authenticated request to enforce account status;
- role checks for ingestion, training, and alert mutation;
- Pydantic size, pattern, range, and finiteness constraints;
- parameterized SQLAlchemy statements;
- idempotency keys, event checksums, and uniqueness constraints;
- non-root application containers;
- restrictive CORS configuration and basic browser security headers;
- liveness/readiness separation and dependency health checks;
- no committed secrets, databases, or model artifacts;
- CodeQL analysis for Python, JavaScript/TypeScript, and C/C++.

## Deliberate reference-environment choices

The local token implementation avoids an external identity dependency and makes the repository runnable offline. The documented demo accounts are public by design. Neither choice is suitable as-is for an internet-facing service.

## Production hardening checklist

- Replace local users with OIDC/OAuth 2.0 and short-lived access tokens.
- Store secrets in a managed secret manager and rotate them.
- Terminate TLS at an authenticated ingress and restrict internal service traffic.
- Restrict CORS to deployed origins; add rate limits and request-size limits at the edge.
- Encrypt databases, backups, Redis, and artifacts in transit and at rest.
- Use migrations and a least-privilege database role instead of runtime schema creation.
- Put immutable model artifacts in versioned object storage with signed provenance.
- Add security audit logs without storing bearer tokens or sensitive payloads.
- Define telemetry retention, deletion, consent, and data-minimization policies.
- Add dependency/image scanning, SBOM generation, and signed releases.
- Threat-model game-specific attacks such as forged clients, replay, poisoning, and evasion.

## ML-specific risks

- **Data poisoning:** only trusted producers should ingest training-relevant telemetry; validate volume and distributions.
- **Evasion:** anomaly scores must be one signal among several and should not expose enforcement thresholds to clients.
- **Bias:** evaluate error rates across lawful cohorts and provide a review/appeal process.
- **Artifact tampering:** verify checksum and provenance before loading a model.
- **Unsafe automation:** never treat an anomaly as conclusive evidence or automatically ban a player.

## Secrets

`.env` is ignored. `.env.example` contains names and non-sensitive placeholders only. If a real credential is accidentally committed, revoke it first, then remove it from history; deleting the visible file is not sufficient.
