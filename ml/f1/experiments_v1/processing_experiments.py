"""F1 processing experiments on the existing logs (pre-declared variants, all reported).

V0  baseline: 1 s windows, raw features (as baseline_loso.py, relaxed window rule)
V1  + label clean-up to match the labelling rule "OBSTACLE = within 1 m":
      OBSTACLE rows count only with an echo <= 100 cm; other OBSTACLE rows become unlabelled
V2  + holding-style removal: pitch/roll minus a causal rolling median of the session's
      previous 10 s (works on the cane too: only past rows are used)
V3  + motion features over 2 s windows: range/min/max of pitch, roll, az; std of row-to-row change
V4  V1+V2+V3 + smoothing: majority of the last 3 window predictions (causal)

Evaluation: leave-one-session-out; macro F1 and EDGE recall; 95% range by bootstrapping sessions.
Usage: python3 processing_experiments.py f1_rows.csv
"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, recall_score, confusion_matrix

CLASSES = ["SAFE_FLOOR", "EDGE", "OBSTACLE"]
IMU = ["ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps"]


def clean_labels(d):
    d = d.copy()
    bad = (d.label == "OBSTACLE") & ~((d.echo_ok == 1) & (d.distance_cm <= 100))
    d.loc[bad, "label"] = np.nan
    return d


def remove_holding(d):
    d = d.copy()
    for c in ["pitch_deg", "roll_deg"]:
        base = d.groupby("session_id")[c].transform(lambda s: s.shift(1).rolling(80, min_periods=1).median())
        d[c] = (d[c] - base.fillna(d[c])).fillna(0)
    return d


def windows(d, win, step, motion):
    out = []
    for sid, g in d.groupby("session_id", sort=False):
        g = g.reset_index(drop=True)
        for s in range(0, len(g) - win + 1, step):
            w = g.iloc[s:s + win]
            labs = w.label.dropna()
            if labs.nunique() != 1 or len(labs) < 0.75 * win:
                continue
            e = w[w.echo_ok == 1].distance_cm
            f = {"session_id": sid, "label": labs.iloc[0], "t": w.t_ms.iloc[-1],
                 "echo_frac": w.echo_ok.mean(),
                 "dist_min": e.min() if len(e) else 400, "dist_med": e.median() if len(e) else 400}
            for c in ["pitch_deg", "roll_deg"] + IMU:
                f[c + "_mean"] = w[c].mean(); f[c + "_std"] = w[c].std()
            if motion:
                for c in ["pitch_deg", "roll_deg", "az_g"]:
                    f[c + "_rng"] = w[c].max() - w[c].min(); f[c + "_min"] = w[c].min(); f[c + "_max"] = w[c].max()
                    f[c + "_dstd"] = w[c].diff().std()
            out.append(f)
    return pd.DataFrame(out).fillna(0)


def loso(W, make, smooth):
    X = W.drop(columns=["session_id", "label", "t"]); y = W.label; g = W.session_id
    pred = pd.Series(index=y.index, dtype=object)
    for sid in g.unique():
        te = g == sid
        m = make().fit(X[~te], y[~te]); p = pd.Series(m.predict(X[te]), index=y[te].index)
        if smooth:
            p = pd.Series([pd.Series(p.iloc[max(0, i - 2):i + 1]).mode().iloc[-1] if i >= 0 else v
                           for i, v in enumerate(p)], index=p.index)
        pred[te] = p
    return pred


def score(y, p, g, rng=np.random.default_rng(0), B=500):
    mf1 = f1_score(y, p, labels=CLASSES, average="macro", zero_division=0)
    er = recall_score(y, p, labels=["EDGE"], average="macro", zero_division=0)
    sess = g.unique(); boots = []
    for _ in range(B):
        pick = rng.choice(sess, len(sess), replace=True)
        idx = np.concatenate([np.where(g.values == s)[0] for s in pick])
        boots.append(f1_score(y.values[idx], p.values[idx], labels=CLASSES, average="macro", zero_division=0))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    rec = recall_score(y, p, labels=CLASSES, average=None, zero_division=0)
    return mf1, lo, hi, er, rec


if __name__ == "__main__":
    raw = pd.read_csv(sys.argv[1])
    rf = lambda: RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced", random_state=0)
    lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced"))
    variants = {
        "V0 baseline":               dict(clean=False, hold=False, win=8,  motion=False, smooth=False),
        "V1 + label clean-up":       dict(clean=True,  hold=False, win=8,  motion=False, smooth=False),
        "V2 + holding-style removal": dict(clean=True, hold=True,  win=8,  motion=False, smooth=False),
        "V3 + 2 s motion features":  dict(clean=True,  hold=True,  win=16, motion=True,  smooth=False),
        "V4 + smoothing (3 windows)": dict(clean=True, hold=True,  win=16, motion=True,  smooth=True),
    }
    print(f"{'variant':28}{'model':8}{'windows S/E/O':>16}{'macroF1':>9}{'95% range':>13}{'EDGE rec':>9}  recall S/E/O")
    for name, v in variants.items():
        d = clean_labels(raw) if v["clean"] else raw
        d = remove_holding(d) if v["hold"] else d
        W = windows(d, v["win"], 4, v["motion"])
        n = W.label.value_counts()
        for mn, mk in [("RF", rf), ("LogReg", lr)]:
            p = loso(W, mk, v["smooth"])
            mf1, lo, hi, er, rec = score(W.label, p, W.session_id)
            print(f"{name:28}{mn:8}{n.get('SAFE_FLOOR',0):>6}/{n.get('EDGE',0)}/{n.get('OBSTACLE',0):<5}"
                  f"{mf1:>9.2f}{lo:>7.2f}-{hi:<5.2f}{er:>9.2f}  {rec[0]:.2f}/{rec[1]:.2f}/{rec[2]:.2f}")
