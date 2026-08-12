# Security policy

## Supported versions

Security fixes are applied to the current `main` branch. This reference project does not publish long-term-support releases.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting for this repository. Include the affected component, reproduction steps, impact, and any proposed mitigation. Please do not disclose the issue publicly until a fix is available.

## Demo environment warning

The repository contains documented demo credentials and synthetic data for local evaluation. They are not production secrets. Before deployment, replace the token secret and demo accounts, place secrets in a managed secret store, terminate TLS, restrict CORS, and connect an audited identity provider.

See [`docs/security.md`](docs/security.md) for the trust boundaries and hardening checklist.
