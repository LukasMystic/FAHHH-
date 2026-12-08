"""Check f5_smoothing.h against Python: compiles a tiny C program and replays the E2b test probabilities.
Usage: python3 test_f5_smoothing.py results/e2b_int8_test_probs.txt   (needs gcc)"""
import subprocess, sys, tempfile, os
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__))
rows = [x.split(',') for x in open(sys.argv[1]).read().split()]
d = pd.DataFrame(rows, columns=["f", "y", "L", "P", "T", "W"]); d["folder"] = d.f.str[:4]; d["idx"] = d.f.str[-4:].astype(int)
d = d.sort_values(["folder", "idx"])
tmp = tempfile.mkdtemp(); seq = os.path.join(tmp, "seq.txt")
with open(seq, "w") as o:
    for k, (_, g) in enumerate(d.groupby("folder")):
        for _, r in g.iterrows():
            o.write(f"{k*100000 + r.idx*1000} {'LPTW'.index(r.y)} {int(r.L)/1000} {int(r.P)/1000} {int(r['T'])/1000} {int(r.W)/1000}\n")
src = os.path.join(tmp, "t.c")
open(src, "w").write('#include <stdio.h>\n#include "f5_smoothing.h"\nint main(int c,char**v){FILE*f=fopen(v[1],"r");unsigned t;int y,n=0,ok=0,cw=0,nw=0;float p[4];'
  'while(fscanf(f,"%u %d %f %f %f %f",&t,&y,&p[0],&p[1],&p[2],&p[3])==6){int k=f5_smooth_push(p,t);n++;ok+=k==y;if(y==3){nw++;cw+=k==3;}}'
  'printf("C: accuracy=%.3f warning recall=%.2f n=%d (Python: 0.735, 0.87, 249)\\n",(double)ok/n,(double)cw/nw,n);return 0;}\n')
subprocess.check_call(["gcc", "-O2", "-I", here, "-o", os.path.join(tmp, "t"), src])
subprocess.check_call([os.path.join(tmp, "t"), seq])
