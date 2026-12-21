# PhishLens Capstone — Completion Runbook

Every command, in order, from where you are now to submission.
Repo: `~/Documents/devops/devops/PhishLens`. Deadline: 19 Dec, 23:59.

Work through the phases in order. Each ends with a **CHECK** — do not move on
until it passes. Phases 1–5 are the risky ones; do them first.

---

## Phase 0 — Land the December work (5 min)

```bash
cd ~/Documents/devops/devops/PhishLens
source .venv/bin/activate
git status                                  # must be clean
python -m pytest research/tests backend/tests -q   # baseline: 71 passed
git checkout main && git merge deploy-and-e8
git checkout -b feature/capstone
```

**CHECK:** `71 passed`, on branch `feature/capstone`.

---

## Phase 1 — Restructure (10 min)

```bash
git mv backend ml-service
git rm -f Dockerfile render.yaml 2>/dev/null || true

# unzip the capstone package over the repo root
cd ~ && unzip -o Downloads/phishlens-capstone.zip -d /tmp/cap
cp -r /tmp/cap/pl/. ~/Documents/devops/devops/PhishLens/
cd ~/Documents/devops/devops/PhishLens
git add -A && git status --short | head -30
```

Fix the test paths that moved:

```bash
grep -rn "backend\." ml-service/tests/*.py research/tests/*.py 2>/dev/null | head
# replace any `from backend.predict` / `backend.app` with `predict` / `app`
sed -i 's/from backend\.predict/from predict/g; s/from backend\.app/from app/g' \
  ml-service/tests/*.py 2>/dev/null || true
python -m pytest research/tests -q
```

**CHECK:** research tests still pass (56).

---

## Phase 2 — Wire the research service (15 min)

The model must live at `ml-service/models/url_only.joblib`:

```bash
ls ml-service/models/ || \
  python3 research/train_and_save.py data/PhiUSIIL_Phishing_URL_Dataset.csv --out ml-service/models
```

Confirm the service imports and boots standalone:

```bash
cd ml-service
PHISHLENS_MODEL_DIR=models python3 -c "import app; print('ok', app.app)"
PHISHLENS_MODEL_DIR=models python3 -m flask --app app run -p 5000 &
sleep 3
curl -s localhost:5000/health
curl -s localhost:5000/predict -H 'Content-Type: application/json' \
  -d '{"url":"https://www.paypal.com/signin"}' | python3 -m json.tool | head -8
kill %1; cd ..
```

**CHECK:** `/health` returns 200, and the deep link returns `"result": "warning"`.

> If the import fails with `No module named 'phishlens_audit'`, that is expected
> outside Docker. Run with `PYTHONPATH=../research python3 -c "import app"`.
> Inside the image the Dockerfile recreates the package path, so it resolves.

---

## Phase 3 — Dataset into the repo (10 min)

```bash
mkdir -p dataset
cp data/PhiUSIIL_Phishing_URL_Dataset.csv dataset/
python3 dataset/make_sample.py dataset/PhiUSIIL_Phishing_URL_Dataset.csv
sed -i 's|^data/\*\.csv$|data/*.csv\n!dataset/*.csv|' .gitignore
git add -f dataset/ && git status --short dataset/
du -h dataset/*.csv
```

**CHECK:** `dataset/` holds the full CSV (~54 MB), `phiusiil_sample_5k.csv`,
`data_dictionary.csv`, and all are staged. 54 MB is under GitHub's 100 MB
per-file limit, so this pushes fine.

---

## Phase 4 — Build the stack locally (1–2 h, expect problems here)

```bash
cp .env.example .env
docker compose build 2>&1 | tail -40
```

Build each tier separately if it fails, so you see which one:

```bash
docker compose build ml-service
docker compose build backend-php
docker compose build frontend
```

### Likely failures and fixes

| Symptom | Fix |
|---|---|
| frontend: `find: /tmp/dist: No such file` | Angular built nowhere; run `npm run build` locally and check the real output dir, then hardcode it in `frontend/Dockerfile` |
| frontend: `npm ci` fails on lockfile | `cd frontend && npm install && git add package-lock.json` |
| ml-service: `No module named phishlens_audit` | Confirm `research/phishlens_audit/urlfeatures.py` exists at build time; context is the repo root |
| ml-service: model not found | `ls ml-service/models/url_only.joblib` |
| backend-php: composer step fails | It is wrapped in `|| true` — the runtime needs no vendor. Safe to ignore |

Then bring it up:

```bash
docker compose up -d
docker compose ps
docker compose logs --tail=30 backend-php
```

**CHECK:** all three containers `Up`, `backend-php` and `ml-service` `healthy`.

---

## Phase 5 — Verify end to end (20 min)

```bash
bash tests/e2e/wait_for_stack.sh
bash tests/e2e/run_e2e.sh
```

**CHECK:** `passed: 20    failed: 0` and `E2E gate PASSED`.

Capture evidence now, while it is green:

```bash
docker compose ps > docs/evidence/compose_ps.txt      # mkdir -p docs/evidence first
bash tests/e2e/run_e2e.sh | tee docs/evidence/e2e_local.txt
curl -s localhost:8080/api/health | tee docs/evidence/php_health.json
```

---

## Phase 6 — Angular rewrite (3–4 h, the real work)

Paste into Claude Code:

```
Rewrite the Angular frontend onto the new PHP API contract.

The frontend currently posts {features} to a Flask endpoint and reads
res.prediction. That endpoint no longer exists. The new contract is:

  POST /api/auth/register {email,password}  -> {user, token}
  POST /api/auth/login    {email,password}  -> {user, token}
  GET  /api/auth/me       Bearer            -> {user}
  POST /api/scan          Bearer {url}      -> {id, scan}
  GET  /api/scans         Bearer            -> {total, items[]}
  GET  /api/scans/{id}    Bearer            -> {scan}
  GET  /api/stats         Bearer            -> {by_result, total}

Base URL comes from src/environments/environment.ts (apiBaseUrl).

Build:
1. An AuthService storing the bearer token and an HttpInterceptor attaching
   Authorization: Bearer <token> to every /api call.
2. Login and register views. Route guard on the scan and history views.
3. A scan view posting {url} to /api/scan and rendering response.scan.
4. A history view listing GET /api/scans with the verdict per row.

THREE-PATH RENDERING — this is the important part. response.scan carries
result, confidence, extraction_status, model_used and explanation:

  result "legitimate" / confidence "normal"  -> green verdict
  result "phishing"   / confidence "normal"  -> red verdict
  result "warning"    / confidence "none"    -> NEUTRAL panel, no colour
       verdict, explanation text shown verbatim, and the words
       "not classified" rather than a safe/unsafe judgement

The warning state must NOT render as a red or green badge. The research this
project is built on shows a verdict on a legitimate deep link is unsupportable;
if the UI shows one anyway the demo contradicts the paper.

Also add unit tests for AuthService and the three-path rendering, and make
`npm run lint` and `npm test -- --watch=false --browsers=ChromeHeadless` pass,
because frontend-ci.yml runs both.
```

Then:

```bash
cd frontend && npm ci && npm run lint && npm test -- --watch=false --browsers=ChromeHeadless
npm run build -- --configuration production && cd ..
docker compose up -d --build frontend
```

**CHECK:** open http://localhost:4200, register, scan `https://www.google.com`
(verdict) and `https://www.paypal.com/signin` (**neutral warning panel**).
Screenshot both — they are Module 3 evidence.

---

## Phase 7 — Push and prove CI isolation (30 min)

```bash
git add -A && git commit -m "Capstone: PHP tier, Compose stack, three pipelines, Ansible"
git checkout -b develop && git push -u origin develop
git checkout main && git merge develop && git push
```

Watch all three workflows go green in the Actions tab. Screenshot each.

**Prove failure isolation** — this is the clearest Module 1 evidence:

```bash
git checkout -b feature/prove-isolation
echo '<?php throw new Exception("deliberate CI failure");' >> backend-php/src/Http.php
git commit -am "temp: prove backend/frontend CI isolation" && git push -u origin feature/prove-isolation
```

Screenshot: `backend-ci` red, `frontend-ci` **not triggered at all**. Then:

```bash
git checkout main && git branch -D feature/prove-isolation
git push origin --delete feature/prove-isolation
```

---

## Phase 8 — AWS EC2 (2 h)

### Launch
AWS Console → EC2 → Launch instance.
Ubuntu 24.04 LTS · `t3.micro` · new key pair `phishlens-key.pem` · 20 GiB gp3.

### Security Group — least privilege

| Type | Port | Source |
|---|---|---|
| SSH | 22 | **your IP /32**, never `0.0.0.0/0` |
| HTTP | 80 | `0.0.0.0/0` |
| HTTPS | 443 | `0.0.0.0/0` |
| Custom TCP | 4200 | `0.0.0.0/0` |
| Custom TCP | 8080 | `0.0.0.0/0` |

Do **not** open 5000. Screenshot the rules.

### Deploy

```bash
chmod 400 ~/Downloads/phishlens-key.pem
ssh -i ~/Downloads/phishlens-key.pem ubuntu@<EC2_IP>

sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker ubuntu && exit
ssh -i ~/Downloads/phishlens-key.pem ubuntu@<EC2_IP>

git clone <YOUR_REPO_URL> phishlens && cd phishlens
cp .env.example .env
sed -i "s#API_BASE_URL=.*#API_BASE_URL=http://<EC2_IP>:8080#" .env
sed -i "s#ALLOWED_ORIGIN=.*#ALLOWED_ORIGIN=http://<EC2_IP>:4200#" .env
docker compose up -d --build
docker compose ps
```

> The dataset is 54 MB — the clone will take a minute on a t3.micro.
> If the frontend build runs out of memory, add swap:
> `sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`

**CHECK:** from your laptop:

```bash
curl -s http://<EC2_IP>:8080/api/health
PHP_URL=http://<EC2_IP>:8080 FRONTEND_URL=http://<EC2_IP>:4200 bash tests/e2e/run_e2e.sh
```

Screenshot the browser at `http://<EC2_IP>:4200` doing a live scan.

---

## Phase 9 — Ansible (45 min)

On the EC2 instance (the control node sits beside the containers):

```bash
sudo apt install -y ansible
cd ~/phishlens/ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml | tee ~/ansible_run1.txt
ansible-playbook install_monitoring.yml | tee ~/ansible_run2.txt
tail -6 ~/ansible_run1.txt ~/ansible_run2.txt
```

**CHECK:** run 1 shows `changed=N`, run 2 shows `changed=0`. Both PLAY RECAPs
go in the README — that pair is the idempotency proof Module 5 asks for.

```bash
docker exec phishlens-php htop --version
docker exec phishlens-frontend htop --version
```

---

## Phase 10 — Paper (2 h)

Add the section Module 5 requires. In Overleaf, before Threats to Validity:

```latex
\section{System Architecture, DevOps Pipeline and Reproducibility}

\subsection{Multi-Technology Architecture}
% Angular -> PHP 8.3 (auth, sessions, catalogue, orchestration) -> Python
% research microservice. The research tier is unpublished; all public traffic
% enters through PHP. Say why: one extractor, one import path, no train/serve skew.

\subsection{Containerisation and Orchestration}
% Three images, semantic tags, custom bridge network, .env configuration,
% single-command bring-up. Measured resident set of the research tier: 263 MiB
% with one gunicorn worker, which is why the instance runs one and not two.

\subsection{Continuous Integration}
% Two path-filtered independent pipelines plus a combined gate. The gate brings
% the whole stack up and runs 21 assertions; deploy is blocked by needs: e2e.
% It also asserts the research service is NOT reachable from the host.

\subsection{Cloud Deployment}
% EC2 instance type, region, Security Group least-privilege rules, public URL.

\subsection{Configuration Management}
% Ansible over Docker's exec API rather than SSH, so no image runs sshd.
% Branches on base image (Alpine vs Debian). Idempotent: changed=0 on re-run.

\subsection{Reproducibility}
% Pre-registration before experiments; every deviation logged. Row-index
% manifests released per subset. All figures generated from committed results
% with no manually entered values. Features recomputed by one extractor shared
% between experiments and the deployed service.
```

Then:

```bash
# compile in Overleaf, download the PDF
mkdir -p paper && cp ~/Downloads/main.pdf paper/Journal_Manuscript.pdf
cp ~/Downloads/main.tex ~/Downloads/refs.bib paper/
git add paper/ && git commit -m "Add compiled manuscript"
```

---

## Phase 11 — Fill the README and submit (1 h)

```bash
grep -n TODO README.md          # 23 markers
```

Replace every one: repo URL, EC2 IP, instance specs, both PLAY RECAPs, target
journal. Add screenshots under `docs/evidence/` and link them.

### Final checklist

```bash
grep -c TODO README.md                      # must be 0
docker compose ps                           # all Up on EC2
curl -s http://<EC2_IP>:8080/api/health      # status ok
git log --oneline -5
git branch -a                                # main, develop, feature/* present
```

- [ ] Three workflows green, screenshotted
- [ ] Isolation proof screenshotted (backend red, frontend not triggered)
- [ ] `dataset/` committed with sample + data dictionary
- [ ] `docker compose ps` output in README
- [ ] Live EC2 URL working, screenshotted
- [ ] Security Group rules screenshotted, SSH restricted to your IP
- [ ] Both Ansible PLAY RECAPs pasted, second shows `changed=0`
- [ ] `paper/Journal_Manuscript.pdf` + `.tex` + `.bib` committed
- [ ] Reproducibility section in the manuscript
- [ ] README has zero TODO markers

```bash
git add -A && git commit -m "Capstone submission: evidence and documentation"
git push origin main
```

Submit the repo URL and the project PDF.

---

## If you run short of time

Marks are 20 per module and they are independent. In priority order:

1. **Phase 5 passing locally** — carries Modules 2 and 3 even without EC2
2. **Phase 7 CI green** — Module 1
3. **Phase 8 EC2 live** — Module 4, all or nothing
4. **Phase 9 Ansible** — half of Module 5, 45 minutes, best marks-per-hour
5. **Phase 6 Angular polish** — a plain working UI still scores; spend time here last

Phase 9 is the cheapest 10 marks on the list. Do not leave it until you are out
of time.
