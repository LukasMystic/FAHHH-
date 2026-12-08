"""F5 dataset EDA: counts per folder, image stats, near-duplicate clusters,
and 96x96 contact sheets (what the model actually sees: centre crop + resize).

Usage: python3 eda.py <path to Dataset>
Writes Dataset/f5_eda/{stats.csv, summary.txt, sheet_*.jpg}
"""
import csv, sys, os, collections
import numpy as np
import cv2

root = sys.argv[1]
src = os.path.join(root, "F5_sorted")
out = os.path.join(root, "f5_eda")
os.makedirs(out, exist_ok=True)

rows = list(csv.DictReader(open(os.path.join(src, "manifest.csv"))))

def to96(img):
    h, w = img.shape[:2]
    s = min(h, w)
    y0, x0 = (h - s) // 2, (w - s) // 2
    return cv2.resize(img[y0:y0 + s, x0:x0 + s], (96, 96), interpolation=cv2.INTER_AREA)

def dhash(gray):
    g = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    return (g[:, 1:] > g[:, :-1]).flatten()

stats = []
sizes = collections.Counter()
for r in rows:
    img = cv2.imread(os.path.join(src, r["file"]))
    if img is None:
        print("unreadable", r["file"]); continue
    sizes[img.shape[:2]] += 1
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    small = to96(img)
    sg = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    # yellow pixels (tactile blocks are yellow): hue 15-40 (OpenCV 0-180), sat>80, val>80
    yel = ((hsv[..., 0] >= 15) & (hsv[..., 0] <= 40) & (hsv[..., 1] > 80) & (hsv[..., 2] > 80)).mean()
    stats.append(dict(
        split=r["split"], cls=r["class"], folder=r["source"].split("/")[0], file=r["file"],
        bright=gray.mean(), contrast=gray.std(), sat=hsv[..., 1].mean(),
        yellow=yel,
        sharp_full=cv2.Laplacian(gray, cv2.CV_64F).var(),
        sharp_96=cv2.Laplacian(sg, cv2.CV_64F).var(),
        hash=dhash(gray),
    ))

with open(os.path.join(out, "stats.csv"), "w", newline="") as f:
    keys = ["split", "cls", "folder", "file", "bright", "contrast", "sat", "yellow", "sharp_full", "sharp_96"]
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for s in stats: w.writerow({k: (round(s[k], 4) if isinstance(s[k], float) else s[k]) for k in keys})

lines = []
P = lines.append
P(f"Images: {len(stats)}  sizes: {dict(sizes)}")

# 1. counts per folder x class
classes = ["line_block", "plain_floor", "warning_block", "train_crossing"]
P("\n== Photos per folder (split) ==")
P(f"{'folder':8}{'split':6}" + "".join(f"{c[:8]:>10}" for c in classes))
cnt = collections.Counter((s["folder"], s["split"], s["cls"]) for s in stats)
for fo in sorted({s["folder"] for s in stats}):
    sp = next(s["split"] for s in stats if s["folder"] == fo)
    P(f"{fo:8}{sp:6}" + "".join(f"{cnt[(fo, sp, c)]:>10}" for c in classes))

# 2. near-duplicate clusters (hamming <=5 to any earlier photo in same folder+class)
P("\n== Effective size after collapsing near-duplicates (dHash <=5 bits, same folder) ==")
P(f"{'split':6}{'class':16}{'photos':>8}{'unique':>8}{'ratio':>7}{'folders':>9}")
for sp in ["train", "test"]:
    for c in classes:
        grp = [s for s in stats if s["split"] == sp and s["cls"] == c]
        uniq = []
        for s in grp:
            if not any(u["folder"] == s["folder"] and np.count_nonzero(u["hash"] != s["hash"]) <= 5 for u in uniq):
                uniq.append(s)
        P(f"{sp:6}{c:16}{len(grp):>8}{len(uniq):>8}{len(uniq)/max(1,len(grp)):>7.2f}{len({s['folder'] for s in grp}):>9}")

# 3. image stats per split x class
P("\n== Mean image stats (split, class) ==")
P(f"{'split':6}{'class':16}{'bright':>8}{'contr':>8}{'sat':>7}{'yellow%':>9}{'sharpF':>8}{'sharp96':>9}")
for c in classes:
    for sp in ["train", "test"]:
        g = [s for s in stats if s["split"] == sp and s["cls"] == c]
        m = lambda k: np.median([s[k] for s in g])
        P(f"{sp:6}{c:16}{m('bright'):>8.1f}{m('contrast'):>8.1f}{m('sat'):>7.1f}{100*m('yellow'):>9.1f}{m('sharp_full'):>8.0f}{m('sharp_96'):>9.0f}")
P("(medians; sharp = Laplacian variance, full = 640px, 96 = model input)")

open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

# 4. contact sheets at model resolution (96px shown at 2x = 192px tiles)
def sheet(sel, name, cols=10, maxn=60, scale=2):
    sel = sel[:maxn]
    if not sel: return
    t = 96 * scale
    rws = (len(sel) + cols - 1) // cols
    canvas = np.full((rws * (t + 14), cols * t, 3), 255, np.uint8)
    for i, s in enumerate(sel):
        im = cv2.resize(to96(cv2.imread(os.path.join(src, s["file"]))), (t, t), interpolation=cv2.INTER_NEAREST)
        y, x = (i // cols) * (t + 14), (i % cols) * t
        canvas[y:y + t, x:x + t] = im
        cv2.putText(canvas, os.path.basename(s["file"])[:17], (x + 2, y + t + 11), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 0), 1)
    cv2.imwrite(os.path.join(out, f"sheet_{name}.jpg"), canvas, [cv2.IMWRITE_JPEG_QUALITY, 85])

rng = np.random.default_rng(0)
def pick(sp, c, n):
    g = [s for s in stats if s["split"] == sp and s["cls"] == c]
    idx = sorted(rng.choice(len(g), min(n, len(g)), replace=False))
    return [g[i] for i in idx]
sheet(pick("test", "warning_block", 60), "test_warning_96")
sheet(pick("train", "warning_block", 60), "train_warning_96")
sheet(pick("train", "line_block", 40), "train_line_96")
sheet(pick("test", "line_block", 40), "test_line_96")
print("sheets written to", out)
