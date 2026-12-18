# backend-php — PhishLens application tier

PHP 8.3 REST API handling authentication, session management, the scan
catalogue, and orchestration of the Python research microservice.

## Why this tier exists

The research engine answers one question: given a URL, what does the model say?
Everything around that question — who is asking, what they asked before, what
was stored — is application concern, and lives here. The research service is
not published to the host; all public traffic enters through this tier.

## Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/` | – | Service metadata and endpoint index |
| GET | `/api/health` | – | Liveness, including research-service reachability |
| POST | `/api/auth/register` | – | Create account, return bearer token |
| POST | `/api/auth/login` | – | Authenticate, return bearer token |
| GET | `/api/auth/me` | Bearer | Current user |
| POST | `/api/auth/logout` | Bearer | Revoke token |
| POST | `/api/scan` | Bearer | Orchestrate: predict, persist, return |
| GET | `/api/scans` | Bearer | Catalogue listing, paginated |
| GET | `/api/scans/{id}` | Bearer | Catalogue detail |
| GET | `/api/stats` | Bearer | Aggregate counts by verdict |

## Local development

```bash
composer install
ML_SERVICE_URL=http://127.0.0.1:5000 php -S 127.0.0.1:8080 -t public
```

## Quality gates

```bash
composer lint   # php -l across src, public, tests
composer stan   # PHPStan level 6
composer test   # PHPUnit
composer ci     # all three, in order
```

## Design notes

- **No runtime Composer packages.** The service depends only on PHP extensions
  (`pdo_sqlite`, `json`, `curl`), so the runtime image is small and
  `composer install --no-dev` is near-instant. Composer manages the dev
  toolchain that CI requires.
- **SQLite, not a database container.** The catalogue is small and a file-backed
  store keeps the Compose stack to three services with one fewer thing to fail.
  `Database::connection()` is the only place the DSN appears; swapping to MySQL
  touches no caller.
- **CORS is configured, never `*`.** The API issues bearer tokens, so the
  allowed origin is read from `ALLOWED_ORIGIN` and matched exactly.
