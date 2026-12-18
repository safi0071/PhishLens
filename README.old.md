# PhishLens — PhiUSIIL Phishing Detection Demo

Angular frontend + Flask inference API + GitHub Actions CI/CD.

## Important limitation
The API serves one model: a URL-only classifier over 19 features recomputed
from the raw URL string by `research/phishlens_audit/urlfeatures.py`. It does
not fetch or render the page, so it is not a live URL scanner. A URL with a
path or a query returns a warning rather than a verdict, because PhiUSIIL's
legitimate class consists entirely of bare `https://www.` homepages and the
model has never seen a legitimate deep link. Check the official dataset
documentation for label mapping.

The full-feature endpoint was removed on 2026-12-09: `URLSimilarityIndex`,
`TLDLegitimateProb` and `URLCharProb` need the authors' private whitelist and
training-set statistics, and the 26 content features need the page fetched.

## Local setup

1. Create and activate a virtual environment, then install `backend/requirements.txt`.
2. Start Flask from the project root with `python backend/app.py`. The model
   (`backend/models/url_only.joblib`) is committed, so no training step is
   needed. To retrain it, put the PhiUSIIL CSV in `data/` and run
   `python research/train_and_save.py`.
3. Create the Angular project in `frontend/` as described in `frontend/README.md`, then copy the supplied Angular source files into it.
4. In a second terminal: `cd frontend && npm install && npm start`.
5. Open the local URL printed by Angular.

Note: the Angular app has not been moved to this contract yet. It still posts a
feature vector and reads `res.prediction`, which the API no longer serves; see
`research/PROJECT_STATUS.md` section 6.

## Deployment
GitHub Pages hosts only the Angular static frontend. Deploy Flask separately as a web service (for example Render). Configure the Angular API URL to the deployed HTTPS Flask URL, then commit and push. In GitHub repository Settings → Pages, choose GitHub Actions as the source.

## Research caution
Random-split results can be optimistic. Audit duplicates, target leakage, and domain overlap; report a domain-disjoint or independent evaluation where possible. A high accuracy number is not evidence of real-world reliability by itself.
