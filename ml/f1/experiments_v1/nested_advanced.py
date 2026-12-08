"""F1: advanced models with NESTED leave-one-session-out, so picking the best model is itself tested.

Outer loop: hold out one session. Inner loop (5 group folds on the remaining sessions only): score every
configuration and pick the best by macro F1. Fit it on the remaining sessions; predict the held-out session.
The pooled outer predictions give an honest score for "try them all, keep the best".

Configurations (fixed before running): label clean-up (V1) always on;
features {1 s basic, 2 s + motion} x models {LogReg, RF, ExtraTrees, HistGradientBoosting, MLP}.
Usage: python3 nested_advanced.py f1_rows.csv
"""
import sys, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score, recall_score
from processing_experiments import clean_labels, windows

warnings.filterwarnings("ignore")
CLASSES = ["SAFE_FLOOR", "EDGE", "OBSTACLE"]
MODELS = {
    "LogReg": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")),
    "RF": lambda: RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced", random_state=0, n_jobs=-1),
    "ExtraTrees": lambda: ExtraTreesClassifier(300, min_samples_leaf=3, class_weight="balanced", random_state=0, n_jobs=-1),
    "HistGB": lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, class_weight="balanced", random_state=0),
    "MLP": lambda: make_pipeline(StandardScaler(), MLPClassifier((32,), alpha=1e-2, max_iter=2000, random_state=0)),
}


def xy(W):
    return W.drop(columns=["session_id", "label", "t"]), W.label, W.session_id


def mf1(y, p):
    return f1_score(y, p, labels=CLASSES, average="macro", zero_division=0)


if __name__ == "__main__":
    rows = clean_labels(pd.read_csv(sys.argv[1]))
    feats = {"1s basic": windows(rows, 8, 4, False), "2s motion": windows(rows, 16, 4, True)}
    configs = [(f, m) for f in feats for m in MODELS]
    sessions = sorted(feats["1s basic"].session_id.unique())

    # Plain LOSO per configuration (for transparency; NOT the honest estimate of picking the best)
    print("Plain leave-one-session-out per configuration:")
    for f, m in configs:
        X, y, g = xy(feats[f]); p = pd.Series(index=y.index, dtype=object)
        for s in sessions:
            te = g == s
            if te.sum() == 0: continue
            p[te] = MODELS[m]().fit(X[~te], y[~te]).predict(X[te])
        print(f"  {f:10} {m:11} macroF1={mf1(y, p):.2f} EDGE={recall_score(y, p, labels=['EDGE'], average='macro'):.2f}")

    # Nested
    ys, ps, picks = [], [], []
    for s in sessions:
        best, best_sc = None, -1
        for f, m in configs:
            X, y, g = xy(feats[f]); tr = g != s
            Xi, yi, gi = X[tr], y[tr], g[tr]
            pi = pd.Series(index=yi.index, dtype=object)
            for a, b in GroupKFold(5).split(Xi, yi, gi):
                pi.iloc[b] = MODELS[m]().fit(Xi.iloc[a], yi.iloc[a]).predict(Xi.iloc[b])
            sc = mf1(yi, pi)
            if sc > best_sc: best, best_sc = (f, m), sc
        f, m = best; X, y, g = xy(feats[f]); te = g == s
        if te.sum():
            ps += list(MODELS[m]().fit(X[~te], y[~te]).predict(X[te])); ys += list(y[te])
        picks.append(f"{f}/{m}")
    ys, ps = pd.Series(ys), pd.Series(ps)
    rec = recall_score(ys, ps, labels=CLASSES, average=None, zero_division=0)
    print(f"\nNESTED (honest) macroF1={mf1(ys, ps):.2f}  recall S/E/O {rec[0]:.2f}/{rec[1]:.2f}/{rec[2]:.2f}")
    print("Configurations picked across the outer folds:", pd.Series(picks).value_counts().to_dict())
