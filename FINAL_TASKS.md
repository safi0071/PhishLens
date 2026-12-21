# PhishLens — Final Tasks

**Deadline: 22 Dec 23:59.** Read `HANDOVER.md`, `RUNBOOK.md` and
`research/PROJECT_STATUS.md` first. Work the tasks in order — they are sorted by
marks-per-hour, not by interest.

Screenshots, the Codespaces port-visibility UI, and anything needing a browser
are **not yours** — Safi does those. Everything else below is.

---

## Hard rules

1. **Never change a number in the paper to match a CSV, or a CSV to match the
   paper.** If they disagree, STOP and report both values. Three times on this
   project a confident number turned out wrong, and each time it was caught by
   reading the actual file.
2. Never change an expected value in `research/tests/test_regression.py`.
3. `bash tests/e2e/run_e2e.sh` must stay at **20/20** after any change.
4. `scikit-learn` stays pinned at `==1.7.0`. Unpinned it resolves to 1.10.0 and
   the model fails to deserialise with
   `__cinit__() takes exactly 4 positional arguments (3 given)`.
5. One extractor only: `research/phishlens_audit/urlfeatures.py`.
6. Python tests run with `python -m pytest`.
7. Commit after each task. Report before anything touching more than one module.

---

## TASK 1 — Verify every number in the paper (30 min, do first)

The manuscript was written from terminal output, not from the results files.
Cross-check each value below against the CSV and **report any mismatch without
editing either side**.

| Claim in the paper | Source file | Expected |
|---|---|---|
| Dataset shape | dataset CSV | 235,795 rows; 134,850 legitimate; 100,945 phishing; 0 nulls |
| `URLSimilarityIndex == 100` | `e2b_rules.csv` | legit 134,850; phish 786; rule accuracy 99.67% |
| Template rule | `e2b_rules.csv` | rule accuracy 99.73% |
| Degenerate content signature | `e2d_degenerate.csv` | 23,085 phishing, 0 legitimate |
| IP-literal dimension | `e2b_rules.csv` / `e3_support.csv` | 608 phishing, 0 legitimate; precision 1.00; coverage 0.602% |
| Preprocessing asymmetry | `e8_preprocessing.csv` | `URLLength == len(URL)-1` for 100.00% legit, 51.81% phish |
| Support collapse | `e3_support.csv` | 100% → 40.13% (40,514) → 2.23% (2,252) → **0.62% (627)** → 0.38% (379) |
| Matched re-evaluation | `e4_matched.csv` (url_only, domain_disjoint, XGBoost) | full: acc .99759 bal .99707 roc .99855 pr .99878 · full-template: acc .99664 bal .65486 roc .76872 pr .36608 recall .30993 |
| Confusion matrix at matched support | `e4_matched.csv` | tn ≈ 39.2, fp ≈ 85.8 → "39 of 125 phishing URLs" |
| Correction audit | `e5_corrections.csv` (domain_disjoint) | drop_label_derived .999906/.994546 · drop_content_too .997595/.654865 · host_only .804390/.647646 · host_only_with_content .999890/1.0 · domain_grouped .999987/1.0 |
| Duplicates | audit output | 425 duplicate URLs, 808 duplicate feature rows, 0 label conflicts |

**Also fill the gap in Section 5**: the final restriction level
(`5_full_template_rendered`) row is marked `\todo`. Read it from
`e4_matched.csv` for the same feature set, split and model, and write it in.

---

## TASK 2 — Write the DevOps section the brief requires (1 h)

Module 5 explicitly marks a section titled **System Architecture, DevOps
Pipeline and Reproducibility**. Add it to the manuscript before Threats to
Validity. Every claim below is measured — do not invent figures, and do not
soften them into adjectives.

**2.1 Multi-technology architecture.** Angular → PHP 8.3 (authentication,
sessions, scan catalogue, request orchestration) → Python research
microservice. The research tier has no published port; all public traffic
enters through the PHP tier. Explain why that boundary is real rather than
nominal, and that the research image copies the single canonical feature
extractor from `research/phishlens_audit/urlfeatures.py` into its package path
rather than vendoring a second copy — a second copy drifting from the first is
exactly the train/serve skew this paper documents.

**2.2 Containerisation and orchestration.** Three images, semantic tags
(`v1.0.0` and `latest`), a custom bridge network, `.env`-driven configuration,
single-command bring-up. The research container's measured resident set is
**263 MiB** with one gunicorn worker, which is why it runs one worker and four
threads rather than two workers.

**2.3 Dependency pinning — use the real incident.** `scikit-learn` is pinned to
the version that produced the model. An unpinned `>=` constraint resolved to a
later minor release in which the model failed to deserialise
(`__cinit__() takes exactly 4 positional arguments (3 given)`), and the service
reported itself unhealthy rather than serving wrong predictions. State it as the
concrete case it is, in two sentences, not as a general exhortation to pin.

**2.4 Continuous integration.** Two path-filtered independent pipelines plus a
combined gate. The gate brings the entire stack up with one command, runs 20
end-to-end assertions across the user, catalogue and inference flows, and
asserts that the research service is **not** reachable from the host.
Deployment is blocked by `needs: e2e`.

**2.5 Configuration management.** Ansible reaches the containers through
Docker's exec API rather than SSH, so no image runs an SSH daemon. Every task
uses the `raw` module because these images have no usable Python interpreter —
`php:8.3-apache` has none, `python:3.12-slim` keeps it outside `/usr/bin`, and
the Alpine frontend has none. Installing Python into a production image so a
configuration tool could reach it would have been the wrong trade. The playbook
probes before installing, so a second run reports `changed=0`.

**2.6 Reproducibility.** Hypotheses pre-registered before any experiment ran;
every deviation logged with its date and reason, including one expected finding
that the measurements falsified and which is revised in the text. Row-index
manifests released for every subset. All figures generated directly from the
committed results files with no manually entered values. All features recomputed
by one extractor shared between the experiments and the deployed service.

---

## TASK 3 — Clear the manuscript's `\todo` markers (45 min)

```bash
grep -n "todo{" paper/main.tex | wc -l
```

Fill everything that can be filled from the repository or from bibliographic
records: author details, department, repository URL, dataset figures, the
Section 5 row from Task 1.

**Leave these alone and report them** — they need reading Safi must do:
- Section 2 specifics (Sánchez-Paniagua's reported false-positive figures; what
  each prior repository found; where Arp et al. place this pitfall)
- The three `TODO` repository entries in `refs.bib`
- The early phishing-features citation for `having_IP_Address`

**Section 7 (External Validation) stays a stub.** The PILU-60K request was never
answered. Rewrite it as a design that was specified but not executed, and keep
the one fact that holds regardless: PhiUSIIL's held-out partition contains
**zero** legitimate deep links, so the deployment false-positive rate is not
merely unmeasured but unmeasurable within the dataset.

---

## TASK 4 — Compile and commit the manuscript (30 min)

```bash
mkdir -p paper
# ensure main.tex, refs.bib, figures/ and tables/ are in paper/
cd paper && python3 ../research/paper/make_figures.py 2>/dev/null || true
pdflatex -interaction=nonstopmode main.tex && bibtex main \
  && pdflatex -interaction=nonstopmode main.tex \
  && pdflatex -interaction=nonstopmode main.tex
cp main.pdf Journal_Manuscript.pdf
```

If `pdflatex` is not installed locally, report that — Safi compiles in Overleaf
and drops the PDF in. Either way `paper/` must end up containing `main.tex`,
`refs.bib`, and `Journal_Manuscript.pdf`.

Before the final compile, set `\draftmodefalse` so guide notes and TODO markers
are hidden. Report the page count.

**Check before compiling**: confirm `research/paper/make_figures.py` filters
`e3_support.csv` to `nested == True`. The IP-literal row is not part of the
restriction chain and must not appear as a sixth bar in Figure 1 under a caption
claiming the legitimate class is retained in full.

---

## TASK 5 — Clear the README TODO markers (45 min)

```bash
grep -n TODO README.md
```

Fill from repository state: repository URL, module evidence, the branching
model, both Ansible `PLAY RECAP` blocks from `docs/evidence/`, image tags,
`docker compose ps` output, dataset figures, the citation block.

**Rewrite the cloud section honestly.** AWS and Azure both require payment-card
verification, which was unavailable. If a Codespaces deployment exists, describe
it plainly as a cloud VM deployment with the public URL, and state that the
artefacts are unchanged — same `compose.yaml`, same three images, same `.env`
configuration, same Ansible playbook, verified by the same 20-assertion suite
against the public endpoint, with port 5000 unforwarded. Keep the EC2 Security
Group table as the intended design and label it as such. Do not imply an EC2
deployment happened.

Leave screenshot placeholders as `TODO` — Safi fills those.

---

## TASK 6 — Codespaces deployment, terminal parts only (30 min)

Run **inside the Codespace**, not locally. Safi handles port visibility in the
PORTS tab, which is UI.

```bash
cp .env.example .env
docker compose up -d --build        # ~10 min
docker compose ps
```

Once Safi gives you the two public URLs:

```bash
sed -i "s#API_BASE_URL=.*#API_BASE_URL=<PUBLIC_8080_URL>#" .env
sed -i "s#ALLOWED_ORIGIN=.*#ALLOWED_ORIGIN=<PUBLIC_4200_URL>#" .env
docker compose up -d --build frontend
PHP_URL=<PUBLIC_8080_URL> FRONTEND_URL=<PUBLIC_4200_URL> bash tests/e2e/run_e2e.sh
```

`API_BASE_URL` is baked into the Angular bundle at build time, so the frontend
must be rebuilt after the URL is known. Then run the Ansible playbook twice in
the Codespace and save both outputs to `docs/evidence/cloud_ansible_run{1,2}.txt`.

---

## TASK 7 — Loose ends (30 min, only if the above is done)

- `research/experiments/e7_external.py` has never run against a real file. Build
  a 20-row synthetic CSV with varied column names (`url`/`URL`,
  `label`/`class`) and prove the adapter handles it. The corpus never arrived,
  so this demonstrates the adapter, not a result.
- Confirm `python -m pytest research/tests backend/tests -q` still passes.
- Confirm `cd backend-php && composer ci` passes.
- Final push on `develop`, merged to `main`.

---

## Report format

Per task: what changed, test/E2E result, anything you worked around, and
anything you believe is wrong with these instructions. Pushing back has been
correct several times on this project — do it again if something here is wrong.

**Above all: report number mismatches, never resolve them.**
