# Restructuring your existing repo — do this first

Your repo is currently `PhishLens/` with `backend/`, `frontend/`, `research/`.
The brief requires a specific layout. This moves you there without losing
history or breaking the research package.

## 1. Branch and restructure

```bash
cd ~/Documents/devops/devops/PhishLens
git checkout main && git merge deploy-and-e8      # land the December work first
git checkout -b feature/capstone-restructure

# Flask backend becomes the research microservice
git mv backend ml-service

# Drop the artifacts the new layout replaces
git rm -f Dockerfile render.yaml 2>/dev/null || true
```

Then unzip this package over the repo root. It adds `backend-php/`,
`ansible/`, `dataset/`, `tests/e2e/`, `.github/workflows/`, `compose.yaml`,
`.env.example`, `.dockerignore`, `README.md`, and Dockerfiles for
`ml-service/` and `frontend/`.

## 2. Point the research service at the right module

`ml-service/app.py` must expose `app` and register the predict blueprint. Its
Dockerfile copies `research/phishlens_audit/urlfeatures.py` to `/app/urlfeatures.py`,
so the import inside `predict.py` resolves without a second copy of the
extractor. Confirm:

```bash
cd ml-service && python3 -c "import app; print('app ok', app.app)"
```

The model file must be at `ml-service/models/url_only.joblib`:

```bash
mkdir -p ml-service/models
git mv backend/models/* ml-service/models/ 2>/dev/null || \
  python3 research/train_and_save.py data/PhiUSIIL_Phishing_URL_Dataset.csv --out ml-service/models
```

## 3. Angular now talks to PHP, not Flask

This is the one piece of real application work left. The contract changed:

| Old | New |
|---|---|
| `POST /predict {url}` direct to Flask | `POST /api/scan {url}` to PHP, with `Authorization: Bearer` |
| no auth | register/login first, store the token |
| no history | `GET /api/scans` catalogue view |

`frontend/src/environments/environment.ts` → `apiBaseUrl: 'http://localhost:8080'`.

The response shape is unchanged inside `scan`, so your three-path rendering
logic applies as-is: `result` is `legitimate`, `phishing`, or `warning`;
`confidence` is `normal`, `reduced`, or `none`.

**The `warning` state must not render as a red or green badge.** Your paper's
central claim is that a verdict on a legitimate deep link is unsupportable —
if the UI shows one anyway, the demo contradicts the manuscript.

## 4. Dataset

```bash
mkdir -p dataset
cp data/PhiUSIIL_Phishing_URL_Dataset.csv dataset/       # 54 MB, under the 100 MB limit
python3 dataset/make_sample.py dataset/PhiUSIIL_Phishing_URL_Dataset.csv
git add -f dataset/
```

Remove `data/*.csv` from `.gitignore` for the `dataset/` path, or the grader
sees an empty folder.

## 5. Paper

```bash
mkdir -p paper
cp -r research/paper/* paper/ 2>/dev/null || true
# compile in Overleaf, then:
cp ~/Downloads/main.pdf paper/Journal_Manuscript.pdf
```

Add the required **System Architecture, DevOps Pipeline & Reproducibility**
section — Module 5 marks it explicitly.

## 6. Verify locally before pushing

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
bash tests/e2e/wait_for_stack.sh
bash tests/e2e/run_e2e.sh
```

All 20 assertions must pass. Then:

```bash
cd ansible && ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml        # capture PLAY RECAP
ansible-playbook install_monitoring.yml        # must show changed=0
```

## 7. Branch structure the brief asks for

```bash
git add -A && git commit -m "Capstone: PHP tier, Compose stack, three pipelines, Ansible"
git checkout -b develop && git push -u origin develop
git checkout main && git merge develop && git push
```

## What is already done and needs no work

The research half is complete: experiments E1–E8, the audit package, 71 passing
tests, the canonical extractor, the trained model and model card, and the
manuscript draft. None of it moves except `backend/` → `ml-service/`.
