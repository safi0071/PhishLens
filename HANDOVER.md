# PhishLens Capstone — Handover to Claude Code

**Read this file and `RUNBOOK.md` before doing anything. Do not re-litigate
decisions recorded here; they were verified against a running stack.**

As of 2026-12-19 00:55 PKT. Deadline: **19 Dec 23:59**. Branch: `feature/capstone`.

---

## 1. Verified working — do not break any of this

The full stack builds and runs. `bash tests/e2e/run_e2e.sh` reports
**20 passed, 0 failed** against live containers.

| Component | State |
|---|---|
| `backend-php/` | PHP 8.3 + Apache. Auth, sessions, scan catalogue, orchestration. 15 PHPUnit tests, PHPStan level 6, no runtime Composer packages |
| `ml-service/` | Flask + gunicorn, internal only (never published). Model loads, `/health` returns 200 |
| `frontend/` | Builds and serves, but still on the OLD contract — see §3 |
| `compose.yaml` | 3 services, `phishlens-net` bridge, semantic tags, healthchecks, volume |
| `.github/workflows/` | `backend-ci.yml`, `frontend-ci.yml` (path-filtered, isolated), `integration-e2e.yml` (compose up + 20 assertions + `deploy-gate` with `needs: e2e`) |
| `ansible/` | `inventory.ini` + idempotent `install_monitoring.yml`, written but NOT yet run |
| `research/` | E1–E8, 56 tests, audit package. Untouched by the restructure |
| `dataset/` | Full CSV + 5k stratified sample + data dictionary |

## 2. Four bugs fixed tonight — do not reintroduce

1. **`backend-php/Dockerfile`** needs `libsqlite3-dev` to compile `pdo_sqlite`,
   and apt lists must be cleaned *after* the extension build, not before.
   `pdo` itself is built into `php:8.3-apache`; only `pdo_sqlite` is added.
2. **`ml-service/requirements.txt`** needs `flask-cors` — `app.py` imports it.
3. **`ml-service/Dockerfile`** must use `useradd --create-home`. Gunicorn 27's
   control server writes under `$HOME` and fails with
   `Permission denied: /home/phishlens` without it.
4. **`scikit-learn` is pinned to `==1.7.0`**, the version that trained
   `url_only.joblib`. Under 1.10.0 the model fails to deserialise with
   `__cinit__() takes exactly 4 positional arguments (3 given)`. **Never relax
   this pin.** If you retrain, retrain under the pinned version.

Also: `ml-service` builds from the **repository root**, not `./ml-service`, so
the image copies the one canonical extractor from
`research/phishlens_audit/urlfeatures.py` into `/app/phishlens_audit/`.
There must never be a second copy of that file.

## 3. Priority 1 — Angular rewrite (the only large task left)

The frontend posts `{features}` to a Flask endpoint that no longer exists and
reads `res.prediction`. The contract is now:

```
POST /api/auth/register {email,password}  -> {user, token}
POST /api/auth/login    {email,password}  -> {user, token}
GET  /api/auth/me       Bearer            -> {user}
POST /api/auth/logout   Bearer            -> {ok}
POST /api/scan          Bearer {url}      -> {id, scan}
GET  /api/scans         Bearer            -> {total, limit, offset, items[]}
GET  /api/scans/{id}    Bearer            -> {scan}
GET  /api/stats         Bearer            -> {by_result, total}
```

Base URL from `src/environments/environment.ts` → `apiBaseUrl`.

Build:
1. `AuthService` holding the bearer token; an `HttpInterceptor` attaching
   `Authorization: Bearer <token>` to every `/api` call.
2. Login and register views; a route guard on scan and history.
3. Scan view posting `{url}` to `/api/scan`, rendering `response.scan`.
4. History view listing `GET /api/scans`.

### The three-path rendering rule — this is not cosmetic

`response.scan` carries `result`, `confidence`, `extraction_status`,
`model_used`, `explanation`.

| `result` | `confidence` | Render as |
|---|---|---|
| `legitimate` | `normal` | green verdict |
| `phishing` | `normal` | red verdict |
| `warning` | `none` | **neutral panel, no colour verdict**, explanation shown verbatim, wording "not classified" |

The research this project is built on shows that a verdict on a legitimate deep
link is unsupportable: PhiUSIIL contains **zero** legitimate URLs carrying a
path or query. If the UI renders `warning` as a red or green badge, the demo
contradicts the manuscript. This is a correctness requirement, not styling.

### Acceptance

```bash
cd frontend && npm ci
npm run lint
npx tsc --noEmit -p tsconfig.json
npm test -- --watch=false --browsers=ChromeHeadless
npm run build -- --configuration production
```

All must pass — `frontend-ci.yml` runs exactly these. Add unit tests for
`AuthService` and for the three-path rendering.

Then rebuild and re-verify the stack:

```bash
docker compose up -d --build frontend
bash tests/e2e/run_e2e.sh      # must still be 20/20
```

## 4. Priority 2 — smaller items

- **E7 adapter**: `research/experiments/e7_external.py` has never run against a
  real file. Build a 20-row synthetic CSV with varied column names
  (`url`/`URL`, `label`/`class`) and test the adapter against it. The external
  corpus request has gone unanswered, so E7 stays a stub in the paper — but the
  adapter should be proven.
- **Figure filter**: confirm `research/paper/make_figures.py` filters
  `e3_support.csv` to `nested == True`. The IP-literal row is not part of the
  restriction chain and must not appear as a sixth bar in Figure 1.
- **CI**: if `frontend-ci` is red after §3, fix it. If `backend-ci` or
  `integration-e2e` go red, that is a regression — fix immediately.

## 5. Hard rules

1. Never change an expected value in `research/tests/test_regression.py` to make
   a test pass. A failing test means a finding changed — record it as a
   deviation in `research/PREREGISTRATION.md`.
2. `tests/e2e/run_e2e.sh` must stay at 20/20 after every change.
3. Port 5000 is never published. `integration-e2e.yml` asserts it is not
   reachable from the host.
4. One extractor only: `research/phishlens_audit/urlfeatures.py`.
5. Run Python tests with `python -m pytest`, not bare `pytest`.
6. Report before committing anything that touches more than one module.

## 6. Not yours — Safi does these

- AWS EC2 provisioning, Security Group, live deploy (RUNBOOK Phase 8)
- Running the Ansible playbook on the instance (Phase 9)
- All screenshots and evidence capture
- The manuscript prose
- Filling the 23 `TODO` markers in `README.md`

## 7. Report format

When you finish a task, report: what changed, the test/E2E result, anything you
had to work around, and anything you believe is wrong with these instructions.
Pushing back has been correct three times on this project already.
