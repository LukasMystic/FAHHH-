"""Build one F1 dataset CSV from the Serial Bluetooth Terminal logs (analysis copy).

Differences from bt_log_to_csv.py (William's converter, unchanged):
- keeps no-echo rows with their label; splits the firmware's single `valid` flag into
  echo_ok (distance present and 0 < d <= 400 cm) and imu_ok (all eight IMU values present);
- applies Dataset/SerielMonitor_Log/label_corrections.csv;
- writes all sessions into one file with session_id = log timestamp.
Same as the converter: drops non-data lines, strips the app timestamp, blanks the label for
0.25 s after every label change, splits a session if the cane clock restarts.

Usage: python3 build_f1_dataset.py <SerielMonitor_Log dir> <output.csv>
"""
import csv, math, re, sys
from pathlib import Path

FIELDS = "t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,valid".split(",")
LABELS = {"0": "", "1": "SAFE_FLOOR", "2": "EDGE", "3": "OBSTACLE"}
SETTLE_MS = 250
APP_TS = re.compile(r"^\s*(\d{4}-\d{2}-\d{2}\s+)?\d{1,2}:\d{2}:\d{2}(\.\d+)?\s*")


def parse(line):
    line = APP_TS.sub("", line.strip())
    if not line or line.startswith("#"):
        return None
    cols = line.split(",")
    if len(cols) != len(FIELDS) + 1 or cols[-1] not in LABELS:
        return None
    try:
        t = int(cols[0]); vals = [float(v) for v in cols[1:-2]]; valid = int(cols[-2])
    except ValueError:
        return None
    if valid not in (0, 1):
        return None
    if valid and (not all(math.isfinite(v) for v in vals) or not 0 < vals[0] <= 400):
        valid = 0
    return t, vals, valid, cols[-1]


def load_corrections(path):
    out = {}
    for r in csv.DictReader(open(path)):
        out.setdefault(r["file"], []).append(r)
    return out


def corrected_key(key, t, rules):
    for r in rules:
        lo = -1 if r["from_t_ms"] in ("all", "start") else int(r["from_t_ms"])
        hi = 1 << 40 if r["to_t_ms"] in ("all", "end") else int(r["to_t_ms"])
        if lo <= t <= hi:
            return {"SAFE_FLOOR": "1", "EDGE": "2", "OBSTACLE": "3", "NONE": "0"}[r["new_label"]]
    return key


def main(logdir, out):
    logdir = Path(logdir)
    corr = load_corrections(logdir / "label_corrections.csv")
    w = csv.writer(open(out, "w", newline=""))
    w.writerow(FIELDS[:-1] + ["echo_ok", "imu_ok", "label", "session_id"])
    for f in sorted(logdir.glob("serial_*.txt")):
        sid = f.stem.replace("serial_", "")
        part, cur, last_t, last_key, changed = 1, sid, None, None, None
        for raw in open(f, encoding="utf-8", errors="replace"):
            p = parse(raw)
            if p is None:
                continue
            t, vals, valid, key = p
            echo_ok = int(math.isfinite(vals[0]) and 0 < vals[0] <= 400)
            imu_ok = int(all(math.isfinite(v) for v in vals[1:]))
            if last_t is not None and t <= last_t:
                part += 1; cur = f"{sid}_p{part}"; last_key = changed = None
            last_t = t
            key = corrected_key(key, t, corr.get(f.name, []))
            if key != last_key:
                last_key, changed = key, t
            label = LABELS[key] if t - changed >= SETTLE_MS else ""
            w.writerow([t] + vals + [echo_ok, imu_ok, label, cur])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
