# PhishLens — Multi-Technology DevOps & Reproducible Research Platform

Angular → PHP 8.3 API → Python research microservice, orchestrated with Docker
Compose, gated by three independent GitHub Actions pipelines, deployed to AWS
EC2, and configured with Ansible.

> **TODO before submission:** every `TODO` marker in this file needs your real
> URL, IP, or screenshot. Search for `TODO` and fill them in.

| | |
|---|---|
| **Live application** | TODO `http://<EC2_PUBLIC_IP>:4200` |
| **PHP API** | TODO `http://<EC2_PUBLIC_IP>:8080` |
| **Manuscript** | [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf) |
| **Author** | Muhammad Safi Ur Rehman (231987), BSSE VII, Air University Islamabad |

---

## 1. Research Contribution & Dataset

### Title
*Class-Conditional Covariate Overlap in Phishing URL Benchmarks: Why
Feature-Level Corrections Cannot Repair PhiUSIIL*

### Problem statement
PhiUSIIL has become a widely used benchmark for phishing URL detection, with
published accuracies between 99% and 100%. Its legitimate and phishing classes
were sampled from sources that differ systematically in URL surface form, so a
classifier can reach those scores without learning any property of phishing.

### Baseline paper
Prasad, A. & Chandra, S., *PhiUSIIL: A diverse security profile empowered
phishing URL detection framework based on similarity index and incremental
learning*, Computers & Security **136**:103545, 2024.
DOI [10.1016/j.cose.2023.103545](https://doi.org/10.1016/j.cose.2023.103545)

### Novel contribution
A measurement and meta-evaluation study:

1. **Class-conditional overlap, quantified.** All 134,850 legitimate URLs are
   bare `https://www.` homepages; 627 of 100,945 phishing URLs (**0.62%**) share
   that form. Matching on three trivial surface properties removes 99.38% of the
   phishing class.
2. **Audit of published corrections.** Dropping label-derived features (99.99%),
   dropping webpage features (99.76%) and domain-grouped splitting (99.99%) all
   leave the inflation intact. Only surface-parity normalisation reduces it, to
   **80.44%**, and that still sits near chance under matched support.
3. **A class-dependent preprocessing asymmetry.** `URLLength` equals the stored
   URL length minus one for 100.00% of legitimate rows and 51.81% of phishing
   rows, so the released feature columns cannot be reproduced from the released
   URLs without knowing the label — and a model fitted on them cannot be served.
4. **Non-repairability.** With 627 matched phishing rows there is nothing to
   trim to, so no reweighting, feature removal or regrouping recovers a valid
   estimate.

### Empirical evaluation

| Metric (URL-only, domain-disjoint, 5 seeds) | Full dataset | Matched support |
|---|---|---|
| Accuracy | 99.76% | **99.66%** |
| Balanced accuracy | 99.74% | **65.49% ± 2.52** |
| ROC-AUC | 99.86% | **76.87%** |
| PR-AUC | 99.88% | **36.61%** |
| Phishing recall | 99.51% | **30.99%** |

Under matched support the model identifies **39 of 125** phishing URLs while
accuracy moves 0.12 percentage points — the reporting-practice finding of the
paper.

### Dataset
235,795 rows, 54 features, 134,850 legitimate / 100,945 phishing, no missing
values. See [`dataset/README.md`](dataset/README.md) for the data dictionary,
feature groups, and the preprocessing rationale. **`label` 1 = legitimate,
0 = phishing.**

---

## 2. Multi-Technology Architecture

```
                 ┌──────────────────────────────────────────────────┐
  Browser  ───▶  │  frontend        Angular + nginx        :4200    │
                 │                  (published)                      │
                 └───────────────────────┬──────────────────────────┘
                                         │ REST + CORS + Bearer token
                 ┌───────────────────────▼──────────────────────────┐
                 │  backend-php     PHP 8.3 + Apache       :8080    │
                 │                  (published)                      │
                 │  auth · sessions · scan catalogue · orchestration │
                 └───────────────────────┬──────────────────────────┘
                                         │ internal HTTP, bridge network
                 ┌───────────────────────▼──────────────────────────┐
                 │  ml-service      Flask + gunicorn       :5000    │
                 │                  (NOT published)                  │
                 │  research model · URL feature extraction          │
                 └──────────────────────────────────────────────────┘
                        docker network: phishlens-net (bridge)
```

**Communication.** Angular calls the PHP API with a bearer token. PHP
authenticates, forwards the URL to `http://ml-service:5000/predict` over the
Compose bridge network, persists the verdict as a catalogue record, and returns
the combined response. The research service has no published port — all public
traffic enters through the PHP tier, which is what makes the orchestration
boundary real rather than nominal.

**Division of responsibility.** The research engine answers exactly one
question: given a URL, what does the model say? Everything around it — who is
asking, what they asked before, what was stored — is application concern and
lives in PHP.

| Tier | Technology | Published | Responsibility |
|---|---|---|---|
| `frontend/` | Angular, nginx | :4200 | UI, three-path verdict rendering |
| `backend-php/` | PHP 8.3, Apache, SQLite | :8080 | Auth, sessions, catalogue, orchestration |
| `ml-service/` | Python 3.12, Flask, scikit-learn | internal | Inference, feature extraction |

---

## 3. Local & Docker Compose Guide

### Prerequisites
Docker Engine 24+, Docker Compose v2, Git.

### Run the whole platform with one command

```bash
git clone TODO_REPO_URL && cd semester-research-devops
cp .env.example .env            # adjust ALLOWED_ORIGIN / API_BASE_URL if needed
docker compose up -d --build
docker compose ps
```

| Service | URL |
|---|---|
| Angular UI | http://localhost:4200 |
| PHP API | http://localhost:8080 |
| API health (includes research-service reachability) | http://localhost:8080/api/health |
| Research service | internal only — not reachable from the host, by design |

### Verify end to end

```bash
bash tests/e2e/wait_for_stack.sh
bash tests/e2e/run_e2e.sh        # 20 assertions
```

### Environment variables

All runtime configuration is passed via `.env`; nothing is hardcoded. See
[`.env.example`](.env.example) for the documented template.

| Variable | Default | Purpose |
|---|---|---|
| `APP_VERSION` | `v1.0.0` | Semantic tag applied to every built image |
| `PHP_PORT` / `FRONTEND_PORT` | `8080` / `4200` | Published ports |
| `ALLOWED_ORIGIN` | `http://localhost:4200` | Exact CORS origin, never `*` |
| `API_BASE_URL` | `http://localhost:8080` | Baked into the Angular bundle at build |
| `ML_SERVICE_URL` | `http://ml-service:5000` | Internal service address |
| `ML_TIMEOUT` | `10` | Seconds before the PHP tier gives up |

### Running tiers individually

```bash
# PHP
cd backend-php && composer install && php -S 127.0.0.1:8080 -t public

# Research service
cd ml-service && pip install -r requirements.txt && python app.py

# Angular
cd frontend && npm ci && npm start
```

---

## 4. Decoupled & Combined CI/CD Evidence

Three workflows, two independent and one combined.

| Workflow | Trigger | Does |
|---|---|---|
| [`backend-ci.yml`](.github/workflows/backend-ci.yml) | `backend-php/**` only | Composer install, `php -l`, PHPStan level 6, PHPUnit, boot smoke test, artifact upload. Matrix: PHP 8.2 and 8.3 |
| [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | `frontend/**` only | `npm ci`, `tsc --noEmit`, lint, headless unit tests, production build, bundle upload |
| [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | push/PR to `main`, `develop` | `docker compose up -d --build`, waits for health, runs 20 E2E assertions, asserts the research service is **not** host-reachable, tears down |

### Strict failure isolation
`backend-ci.yml` and `frontend-ci.yml` are path-filtered to disjoint
directories. A PHP test failure reports against `backend-ci` alone and cannot
mark `frontend-ci` passed or failed, and vice versa.

### Deployment gating
`integration-e2e.yml` declares a `deploy-gate` job with `needs: e2e`. A single
failed assertion means the gate job never starts, so deployment is blocked.

### Evidence
- TODO screenshot: `backend-ci` green ✅
- TODO screenshot: `frontend-ci` green ✅
- TODO screenshot: `integration-e2e` green ✅, with the E2E summary line visible
- TODO screenshot: a deliberately failed backend run showing `frontend-ci`
  unaffected (this is the clearest proof of isolation)

### Branching
`main` (protected, deployable) ← `develop` (integration) ← `feature/*`.

---

## 5. AWS EC2 & Ansible Proof-of-Work

### EC2 instance

| | |
|---|---|
| AMI | TODO Ubuntu 24.04 LTS |
| Instance type | TODO `t3.micro` |
| Region | TODO |
| Public IPv4 | TODO |
| Storage | TODO 20 GiB gp3 |

### Provisioning

```bash
ssh -i phishlens-key.pem ubuntu@<EC2_PUBLIC_IP>
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker ubuntu && newgrp docker
git clone TODO_REPO_URL && cd semester-research-devops
cp .env.example .env
# point the frontend bundle and CORS at the public address
sed -i "s#API_BASE_URL=.*#API_BASE_URL=http://<EC2_PUBLIC_IP>:8080#" .env
sed -i "s#ALLOWED_ORIGIN=.*#ALLOWED_ORIGIN=http://<EC2_PUBLIC_IP>:4200#" .env
docker compose up -d --build
```

### Security Group — least privilege

| Type | Protocol | Port | Source | Why |
|---|---|---|---|---|
| SSH | TCP | 22 | TODO `<your-ip>/32` | Admin access. **Not** `0.0.0.0/0` |
| HTTP | TCP | 80 | `0.0.0.0/0` | Public web |
| HTTPS | TCP | 443 | `0.0.0.0/0` | Public web (TLS) |
| Custom TCP | TCP | 4200 | `0.0.0.0/0` | Angular UI |
| Custom TCP | TCP | 8080 | `0.0.0.0/0` | PHP API |

Port 5000 is deliberately **absent**: the research service is internal-only and
must not be reachable from the internet. `integration-e2e.yml` asserts this.

- TODO screenshot: Security Group inbound rules
- TODO screenshot: browser at `http://<EC2_PUBLIC_IP>:4200` showing a live scan
- TODO screenshot: `docker compose ps` on the instance

### Ansible

```bash
cd ansible
ansible-galaxy collection install -r requirements.yml
ansible-playbook install_monitoring.yml
```

Installs and verifies `htop`, `curl` and `net-tools` across all three running
containers in one execution, reaching them through Docker's exec API rather
than SSH. The playbook branches on base image, since `frontend` is Alpine and
the other two are Debian.

**Idempotency proof** — run twice, second run reports `changed=0`:

```
TODO paste PLAY RECAP from run 1   (ok=N changed=N failed=0)
TODO paste PLAY RECAP from run 2   (ok=N changed=0 failed=0)
```

---

## 6. Research Manuscript & Citation

- **Compiled PDF:** [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf)
- **LaTeX source:** [`paper/main.tex`](paper/main.tex), [`paper/refs.bib`](paper/refs.bib)
- **Target venue:** TODO (IEEE conference template, `IEEEtran`)

The manuscript includes a dedicated **System Architecture, DevOps Pipeline &
Reproducibility** section covering the PHP/Angular architecture, the Compose
setup, the three GitHub Actions pipelines, EC2 deployment, and the Ansible
automation.

### Citation

```bibtex
@misc{rehman2026phishlens,
  author = {Muhammad Safi Ur Rehman},
  title  = {Class-Conditional Covariate Overlap in Phishing URL Benchmarks},
  year   = {2026},
  note   = {BSSE VII Capstone, Air University Islamabad},
  howpublished = {\url{TODO_REPO_URL}}
}
```

---

## Repository layout

```
semester-research-devops/
├── backend-php/          PHP API — Composer, PHPUnit, PHPStan, Dockerfile
├── ml-service/           Python research microservice — Flask, Dockerfile
├── frontend/             Angular UI — Dockerfile, nginx config
├── dataset/              Dataset, sample, data dictionary, preprocessing
├── research/             Experiments E1–E8, audit package, 71 tests
├── ansible/              inventory.ini + install_monitoring.yml
├── tests/e2e/            Stack wait + 20 E2E assertions
├── .github/workflows/    backend-ci · frontend-ci · integration-e2e
├── paper/                LaTeX source + compiled manuscript
├── compose.yaml          Three services, bridge network, semantic tags
├── .env.example          Documented configuration template
└── README.md
```

## Licence

Code MIT. Dataset CC BY 4.0, © Prasad & Chandra (2024).
