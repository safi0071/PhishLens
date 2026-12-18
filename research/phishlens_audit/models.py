"""The four model factories."""
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier


def decision_tree(seed):
    return DecisionTreeClassifier(random_state=seed)


def random_forest(seed):
    return RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=seed)


def xgboost(seed):
    return XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                         n_jobs=-1, random_state=seed, eval_metric="logloss")


def logreg(seed):
    return make_pipeline(StandardScaler(),
                         LogisticRegression(max_iter=2000, random_state=seed))


MODELS = {
    "DecisionTree": decision_tree,
    "RandomForest": random_forest,
    "XGBoost": xgboost,
    "LogReg": logreg,
}


def build(name, seed):
    if name not in MODELS:
        raise KeyError("unknown model %r (have %s)" % (name, sorted(MODELS)))
    return MODELS[name](seed)
