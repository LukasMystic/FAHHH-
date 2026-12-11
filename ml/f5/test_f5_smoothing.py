"""Parity check for f5_smoothing.h: replays the E2b int8 test probabilities through the C code and through a Python
reference of the same rule, photo by photo. Exits non-zero if any photo differs, if the fixture is empty, or if the
scores differ from the documented 73.5% accuracy / 87% warning recall.
Usage: python3 test_f5_smoothing.py results/e2b_int8_test_probs.txt   (needs gcc)"""
import os, subprocess, sys, tempfile
import numpy as np
import pandas as pd

K, RESET_MS = 3, 3500                      # must match f5_smoothing.h
here = os.path.dirname(os.path.abspath(__file__))
rows = [x.split(",") for x in open(sys.argv[1]).read().split()]
if not rows:
    sys.exit("FAIL: empty fixture")
d = pd.DataFrame(rows, columns=["f", "y", "L", "P", "T", "W"])
d["folder"] = d.f.str[:4]; d["idx"] = d.f.str[-4:].astype(int)
d = d.sort_values(["folder", "idx"]).reset_index(drop=True)
for c in "LPTW":
    d[c] = d[c].astype(int) / 1000
# one photo per second; folders far apart in time
d["t"] = [k * 100000 + i * 1000 for k, i in zip(d.folder.astype("category").cat.codes, d.idx)]

# Python reference (float32 sums, like the C code)
ref, buf, last = [], [], None
for _, r in d.iterrows():
    if buf and r.t - last > RESET_MS:
        buf = []
    last = r.t
    buf.append(np.array([r["L"], r["P"], r["T"], r["W"]], dtype=np.float32)); buf = buf[-K:]
    s = np.zeros(4, dtype=np.float32)
    for b in buf:
        s += b
    ref.append(int(np.argmax(s)))

tmp = tempfile.mkdtemp(); seq = os.path.join(tmp, "seq.txt")
with open(seq, "w") as o:
    for _, r in d.iterrows():
        o.write(f"{r.t} {r['L']:.3f} {r['P']:.3f} {r['T']:.3f} {r['W']:.3f}\n")
src = os.path.join(tmp, "t.c")
open(src, "w").write('#include <stdio.h>\n#include "f5_smoothing.h"\nint main(int c,char**v){FILE*f=fopen(v[1],"r");'
                     'unsigned t;float p[4];while(fscanf(f,"%u %f %f %f %f",&t,&p[0],&p[1],&p[2],&p[3])==5)'
                     'printf("%d\\n",f5_smooth_push(p,t));return 0;}\n')
exe = os.path.join(tmp, "t")
subprocess.check_call(["gcc", "-O2", "-I", here, "-o", exe, src])
c_out = [int(x) for x in subprocess.check_output([exe, seq]).split()]

y = d.y.map("LPTW".index).tolist()
n = len(y); same = sum(a == b for a, b in zip(c_out, ref))
acc = sum(a == b for a, b in zip(c_out, y)) / n
wr = sum(a == 3 for a, b in zip(c_out, y) if b == 3) / max(1, y.count(3))
print(f"photos={n} C==Python on {same}/{n}; accuracy={acc:.3f} warning recall={wr:.2f}")
ok = n > 0 and len(c_out) == n and same == n and abs(acc - 0.735) < 0.001 and abs(wr - 0.87) < 0.005
sys.exit(0 if ok else "FAIL")
