"""Copy labelled photos into Dataset/F5_sorted/{train,test}/<class>/ (originals untouched).
Split by folder: TEST_FOLDERS go to test, everything else to train. Writes F5_sorted/manifest.csv."""
import csv, shutil, sys
from pathlib import Path
SRC = Path(sys.argv[1]); LABELS = Path(sys.argv[2]); OUT = Path(sys.argv[3])
TEST_FOLDERS = {"s007", "s010", "s017", "s022", "s027"}
if OUT.exists():
    sys.exit(f"{OUT} already exists; remove it first so nothing is mixed with an older run")
rows = list(csv.DictReader(open(LABELS)))
man = []
for r in rows:
    if r["class"] in ("discard", "unlabelled"):
        continue
    split = "test" if r["folder"] in TEST_FOLDERS else "train"
    dest = OUT / split / r["class"] / f'{r["folder"]}_{r["file"]}'
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / r["folder"] / r["file"], dest)
    man.append({"split": split, "class": r["class"], "file": str(dest.relative_to(OUT)),
                "source": f'{r["folder"]}/{r["file"]}', "flags": r["flags"]})
with open(OUT / "manifest.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["split", "class", "file", "source", "flags"]); w.writeheader(); w.writerows(man)
from collections import Counter
c = Counter((m["split"], m["class"]) for m in man)
for k in sorted(c): print(*k, c[k])
print("total", len(man))
