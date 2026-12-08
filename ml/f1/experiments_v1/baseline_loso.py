"""F1 baseline: window features + leave-one-session-out evaluation.

Every session is held out once; the model never sees any row of the session it is tested on.
Reports macro F1 and EDGE recall (William's proposed bar: macro F1 >= 0.85, EDGE recall >= 0.90).

Usage: python3 baseline_loso.py f1_rows.csv
"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, recall_score, confusion_matrix

WIN = 8      # rows (~1 s at 8 Hz)
STEP = 4     # 50% overlap
CLASSES = ["SAFE_FLOOR", "EDGE", "OBSTACLE"]


def windows(d):
    rows = []
    for sid, g in d.groupby("session_id"):
        g = g.reset_index(drop=True)
        for s in range(0, len(g) - WIN + 1, STEP):
            w = g.iloc[s:s + WIN]
            labs = w.label.dropna().unique()
            if w.label.isna().any() or len(labs) != 1:
                continue                       # only windows with one settled label
            e = w[w.echo_ok == 1].distance_cm
            f = {"session_id": sid, "label": labs[0],
                 "echo_frac": w.echo_ok.mean(),
                 "dist_min": e.min() if len(e) else 400, "dist_med": e.median() if len(e) else 400}
            for c in ["pitch_deg", "roll_deg"]:
                f[c + "_mean"] = w[c].mean(); f[c + "_std"] = w[c].std()
            for c in ["ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps"]:
                f[c + "_std"] = w[c].std(); f[c + "_mean"] = w[c].mean()
            rows.append(f)
    return pd.DataFrame(rows).fillna(0)


def loso(X, y, groups, make):
    pred = pd.Series(index=y.index, dtype=object)
    for sid in groups.unique():
        te = groups == sid; tr = ~te
        if y[tr].nunique() < 2:
            continue
        m = make().fit(X[tr], y[tr]); pred[te] = m.predict(X[te])
    return pred


def report(name, y, p):
    ok = p.notna(); y, p = y[ok], p[ok]
    mf1 = f1_score(y, p, labels=CLASSES, average="macro", zero_division=0)
    rec = recall_score(y, p, labels=CLASSES, average=None, zero_division=0)
    print(f"{name:42} macroF1={mf1:.2f}  recall SAFE={rec[0]:.2f} EDGE={rec[1]:.2f} OBST={rec[2]:.2f}")
    return confusion_matrix(y, p, labels=CLASSES)


if __name__ == "__main__":
    d = pd.read_csv(sys.argv[1])
    W = windows(d)
    print("windows per class:", W.label.value_counts().to_dict(),
          "| sessions per class:", W.groupby("label").session_id.nunique().to_dict())
    y, g = W.label, W.session_id
    feats_all = [c for c in W.columns if c not in ("session_id", "label")]
    feats_dist = ["echo_frac", "dist_min", "dist_med"]
    feats_no_orient = [c for c in feats_all if not c.startswith(("pitch", "roll")) and not c.endswith("_mean")]
    rf = lambda: RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced", random_state=0)
    lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    print("\nmajority class:", end=" ")
    report("", y, pd.Series("SAFE_FLOOR", index=y.index))
    cm = None
    for nm, fs in [("all features", feats_all), ("distance only", feats_dist),
                   ("no orientation / no means (motion+dist)", feats_no_orient)]:
        for mn, mk in [("RF", rf), ("LogReg", lr)]:
            c = report(f"{mn} | {nm}", y, loso(W[fs], y, g, mk))
            if mn == "RF" and nm == "all features":
                cm = c
    print("\nConfusion (RF, all features; rows = true, cols = predicted):", CLASSES)
    print(cm)
    # in-session random split, to show how much leakage would inflate the score
    from sklearn.model_selection import cross_val_predict, StratifiedKFold
    p = pd.Series(cross_val_predict(rf(), W[feats_all], y, cv=StratifiedKFold(5, shuffle=True, random_state=0)), index=y.index)
    report("RF | all | RANDOM split (leaky, for contrast)", y, p)
    W.to_csv("f1_windows.csv", index=False)
