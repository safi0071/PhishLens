# External corpus for E7

Drop **one** CSV in this directory. It is gitignored; nothing here is committed
except this README.

The file needs a URL column (`url` / `URL` / `link`) and a binary label column
(`label` / `Label` / `class` / `result`). Label values may be words
(`phishing` / `legitimate`, `benign` / `malicious`) or 0/1 — a bare 0/1 column
is read as `1 = phishing` and flipped to this study's convention
(`1 = legitimate`, `0 = phishing`); the assumption is recorded in
`research/results/e7_external.csv`.

Preferred corpora:

1. **PILU-90K** — Sanchez-Paniagua et al., *Phishing URL Detection: A Real-Case
   Scenario Through Login URLs*, IEEE Access 10 (2022) 42949-42960. Preferred,
   because it contains legitimate login and deep-link URLs, which is exactly
   the region PhiUSIIL omits.
2. Any public multi-class URL corpus containing legitimate deep links, as a
   robustness check.

Where the corpus distinguishes legitimate homepages from legitimate
login/deep-link pages, E7 reports FPR separately for each. That split is the
most useful number in the study for the PhishLens deployment.
