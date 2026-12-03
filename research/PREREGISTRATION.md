# Pre-registration — PhiUSIIL overlap audit
Date: 2026-12-04
Author: Muhammad Safi Ur Rehman (231987)

## Claim under test
PhiUSIIL's classes do not share common support in URL surface form, therefore
no feature-level or split-level correction can recover a valid estimate of
phishing detection performance from this dataset.

## Research questions
RQ1 Which independently sufficient artifacts separate the classes, and how much
    does each account for alone?
RQ2 How much common support do the classes share in URL surface form and page
    availability, and how does retained sample size shrink as matching tightens?
RQ3 Do the corrections proposed in the literature recover a valid estimate when
    measured against a matched-support baseline?
RQ4 Does accuracy stay stable while discriminative power collapses, and does a
    PhiUSIIL-trained model retain skill on an independent corpus?

## Expected findings, committed in advance
E1 reproduces ~100% accuracy, consistent with published work.
E2 finds at least three independently sufficient artifacts.
E3 finds retained phishing fraction below 1% at full template match.
E4 finds balanced accuracy near chance for URL-only models under matched support.
E5 finds every published correction still above 99% accuracy.
E6 finds accuracy varying under one point while ROC-AUC falls over 20 points.
E7 finds a materially elevated false-positive rate on legitimate deep links.

## Protocol fixed in advance
Splits: registrable-domain-disjoint, 80/20, five seeds [0,1,2,3,4].
Models: DecisionTree, RandomForest, XGBoost, LogisticRegression.
Metrics: accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, PR-AUC,
         phishing precision, phishing recall, confusion matrix.
Underpowered threshold: fewer than 200 phishing rows in a subset.

## Deviations
Any deviation from the above is recorded here with its date and reason.
