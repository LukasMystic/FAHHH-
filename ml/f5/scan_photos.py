"""Scan ESP32-CAM photo folders: sharpness, near-duplicates, broken files.
Writes Dataset/f5_scan.json for the review page. Read-only on the photos."""
import json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(sys.argv[1])            # Dataset/Photos_from_ESP32CAM
OUT = Path(sys.argv[2])             # Dataset/f5_scan.json
DUP_BITS = 5                        # dHash distance <= this vs previous kept frame = near-duplicate

def sharpness(gray):
    a = np.asarray(gray, dtype=np.float32)
    lap = a[1:-1, 1:-1] * -4 + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())

def dhash(gray):
    a = np.asarray(gray.resize((9, 8)), dtype=np.int16)
    return (a[:, 1:] > a[:, :-1]).flatten()

photos = []
for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    prev = None
    for f in sorted(folder.glob('*.jpg')):
        rec = {"folder": folder.name, "file": f.name, "broken": False, "sharp": None, "dup": False}
        try:
            if f.stat().st_size == 0:
                raise ValueError("empty")
            im = Image.open(f); im.load()
            g = im.convert('L').resize((160, 120))
            rec["sharp"] = round(sharpness(g), 1)
            h = dhash(g)
            if prev is not None and int((h != prev).sum()) <= DUP_BITS:
                rec["dup"] = True
            else:
                prev = h
        except Exception:
            rec["broken"] = True
        photos.append(rec)

vals = sorted(p["sharp"] for p in photos if p["sharp"] is not None)
cut = vals[int(len(vals) * 0.10)]   # bottom 10% sharpness = flagged blurry
for p in photos:
    p["blurry"] = p["sharp"] is not None and p["sharp"] < cut
OUT.write_text(json.dumps({"blur_cut": cut, "photos": photos}))
n = len(photos)
print(f"photos={n} broken={sum(p['broken'] for p in photos)} blurry={sum(p['blurry'] for p in photos)} "
      f"dup={sum(p['dup'] for p in photos)} blur_cut={cut:.1f}")
