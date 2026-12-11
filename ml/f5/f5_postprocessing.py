"""F5 post-processing on E2b int8 test predictions (no retraining).
Input: e2b_int8_test_probs.txt (filename,true,P(line),P(plain),P(crossing),P(warning) x1000, from Edge Impulse Model testing).
Compares: per photo with Edge Impulse's 0.6 threshold; per photo without threshold; causal average of the last k photos
(same folder, reset if more than 3 photos missing); warning-priority rule (warning if P(W) >= t).
Caveat: every test folder holds one class, so smoothing is never penalised for the delay at a class change here.
"""
import sys, numpy as np, pandas as pd
rows = [x.split(',') for x in open(sys.argv[1]).read().split()]
d = pd.DataFrame(rows, columns=["f", "y", "L", "P", "T", "W"])
for c in "LPTW": d[c] = d[c].astype(int) / 1000
d["folder"] = d.f.str[:4]; d["idx"] = d.f.str[-4:].astype(int); d = d.sort_values(["folder", "idx"]).reset_index(drop=True)
C = list("LPTW")
def run(k, thr, gap=3):
    out = []
    for _, g in d.groupby("folder"):
        buf, last = [], None
        for _, r in g.iterrows():
            if last is not None and r.idx - last > gap: buf = []
            buf.append(r[C].values.astype(float)); buf = buf[-k:]; last = r.idx
            pr = np.mean(buf, axis=0); out.append(C[int(np.argmax(pr))] if pr.max() >= thr else "U")
    return pd.Series(out, index=d.index)
for name, k, thr in [("per photo, 0.6 threshold (Edge Impulse)", 1, 0.6), ("per photo, no threshold", 1, 0),
                     ("average last 3 photos, 0.6 threshold", 3, 0.6), ("average last 3 photos, no threshold", 3, 0)]:
    p = run(k, thr); rec = {c: (p[d.y == c] == c).mean() for c in C}
    print(f"{name:42} acc={(p == d.y).mean():.3f}  L={rec['L']:.2f} P={rec['P']:.2f} T={rec['T']:.2f} W={rec['W']:.2f}  no-answer={(p == 'U').mean():.0%}")
