"""Build one F1 dataset CSV from the recording logs (analysis copy).

Reads every recording in the folder, in two kinds of file:
- serial_*.txt: Serial Bluetooth Terminal logs, one Serial line per row with the label key (0-3) at the end.
  Both firmware formats are accepted:
    old (5 Dec recordings): t_ms, distance, pitch, roll, ax, ay, az, gx, gy, gz, valid, key
    new (#18/#19 logging):  t_ms, distance, pitch, roll, ax, ay, az, gx, gy, gz, echo_ok, valid, key
- *.csv written by firmware/stage3_logging/tools/record.py (laptop labelling): the new Serial fields plus
  label (a class name or empty) and session_id. record.py has already blanked the label for 0.25 s after each
  change and on rows with an IMU fault, so that is not done again here.

Differences from bt_log_to_csv.py (William's converter, unchanged):
- keeps no-echo rows with their label; echo_ok = distance present and 0 < d <= 400 cm; imu_ok = all eight IMU
  values present (and, in the new format, the firmware's valid flag set, which now means "IMU healthy");
- applies label_corrections.csv (by file name and t_ms, for both kinds of file);
- writes all sessions into one file; session_id = log timestamp (Bluetooth logs) or the recorder's session_id.
Same as the converter: drops non-data lines, strips the app timestamp, blanks the label for 0.25 s after every
label change (Bluetooth logs), splits a session if the cane clock restarts.

The output columns are the same for every input, so f1_pipeline.py reads old and new recordings alike. On the
5 Dec logs the output is byte-identical to before this change (test_build_f1_dataset.py checks it).

The Bluetooth log format must be stated: an unlabelled new-format line (..., echo_ok, valid) has as many fields as
a labelled old-format line (..., valid, key), so guessing would turn the new valid flag into a label key. With
--bluetooth-format new, lines without a label key are skipped and counted, never labelled; their timestamps still
count for spotting a cane reboot, and the next labelled row settles for 0.25 s again. Keep old and new
Bluetooth logs in separate folders. record.py CSV files are recognised by their header in either mode.

Usage: python3 build_f1_dataset.py <log dir> <output.csv> --bluetooth-format old|new
"""
import argparse, csv, math, re, sys
from pathlib import Path

FIELDS = "t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,valid".split(",")
NEW_SERIAL = FIELDS[:-1] + ["echo_ok", "valid"]          # record.py's SERIAL_FIELDS
RECORDER = NEW_SERIAL + ["label", "session_id"]           # record.py's DATASET_FIELDS
OUT = FIELDS[:-1] + ["echo_ok", "imu_ok", "label", "session_id"]
LABELS = {"0": "", "1": "SAFE_FLOOR", "2": "EDGE", "3": "OBSTACLE"}
KEYS = {name: key for key, name in LABELS.items()}
SETTLE_MS = 250
APP_TS = re.compile(r"^\s*(\d{4}-\d{2}-\d{2}\s+)?\d{1,2}:\d{2}:\d{2}(\.\d+)?\s*")


def echo_ok_of(distance):
    return int(math.isfinite(distance) and 0 < distance <= 400)


def echo_consistent(flag, distance):
    """record.py's rule: echo_ok 1 needs 0 < d <= 400; echo_ok 0 needs d to be nan (not -1, not 450)."""
    return (flag == 1 and echo_ok_of(distance) == 1) or (flag == 0 and math.isnan(distance))


def parse(line, fmt="old"):
    """One Bluetooth log line -> (t, vals, imu_flag, key) or None (not a usable data line).
    fmt "old": t_ms .. gz_dps, valid, key. fmt "new": t_ms .. gz_dps, echo_ok, valid[, key].
    imu_flag is None for the old format. key is None for a well-formed new-format line with no label key:
    the caller still uses its timestamp to spot a reboot, but never labels it."""
    line = APP_TS.sub("", line.strip())
    if not line or line.startswith("#"):
        return None
    cols = line.split(",")
    if fmt == "new":
        if len(cols) == len(NEW_SERIAL):                 # a new-format line with no label key
            cols = cols + [None]
        elif len(cols) != len(NEW_SERIAL) + 1 or cols[-1] not in LABELS:
            return None
        try:
            t = int(cols[0]); vals = [float(v) for v in cols[1:-3]]
            echo_flag, valid = int(cols[-3]), int(cols[-2])
        except ValueError:
            return None
        if valid not in (0, 1) or not echo_consistent(echo_flag, vals[0]):
            return None                      # same consistency rule as record.py: a corrupted line
        return t, vals, valid, cols[-1]
    if len(cols) == len(FIELDS) + 1 and cols[-1] in LABELS:                  # old: ..., valid, key
        try:
            t = int(cols[0]); vals = [float(v) for v in cols[1:-2]]; valid = int(cols[-2])
        except ValueError:
            return None
        if valid not in (0, 1):
            return None
        return t, vals, None, cols[-1]
    return None


def load_corrections(path):
    out = {}
    if path.exists():
        with open(path, newline="") as fh:
            for r in csv.DictReader(fh):
                out.setdefault(r["file"], []).append(r)
    return out


def corrected_key(key, t, rules):
    for r in rules:
        lo = -1 if r["from_t_ms"] in ("all", "start") else int(r["from_t_ms"])
        hi = 1 << 40 if r["to_t_ms"] in ("all", "end") else int(r["to_t_ms"])
        if lo <= t <= hi:
            return {"SAFE_FLOOR": "1", "EDGE": "2", "OBSTACLE": "3", "NONE": "0"}[r["new_label"]]
    return key


def flags(vals, imu_flag):
    imu_ok = all(math.isfinite(v) for v in vals[1:])
    if imu_flag is not None:
        imu_ok = imu_ok and imu_flag == 1
    return echo_ok_of(vals[0]), int(imu_ok)


def bluetooth_rows(f, rules, fmt, skipped):
    sid = f.stem.replace("serial_", "")
    part, cur, last_t, last_key, changed = 1, sid, None, None, None
    with open(f, encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()
    for raw in lines:
        p = parse(raw, fmt)
        if p is None:
            continue
        t, vals, imu_flag, key = p
        if last_t is not None and t <= last_t:           # cane clock restarted: checked before skipping rows
            part += 1; cur = f"{sid}_p{part}"; last_key = changed = None   # with no key, so a reboot is never missed
        last_t = t
        if key is None:                                  # no label key: skipped and counted, never labelled;
            skipped[f.name] = skipped.get(f.name, 0) + 1
            last_key = changed = None                    # the next labelled row settles for 0.25 s again
            continue
        echo_ok, imu_ok = flags(vals, imu_flag)
        key = corrected_key(key, t, rules)
        if key != last_key:
            last_key, changed = key, t
        label = LABELS[key] if t - changed >= SETTLE_MS else ""
        yield [t] + vals + [echo_ok, imu_ok, label, cur]


def recorder_rows(f, rules):
    """record.py CSV. Returns None (and writes nothing) if the file isn't one."""
    with open(f, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != RECORDER:
            return None
        records = list(reader)
    rows = []
    part, last_t, base = 1, None, None
    for r in records:
        try:
            t = int(r["t_ms"]); vals = [float(r[k]) for k in NEW_SERIAL[1:-2]]
            echo_flag, valid = int(r["echo_ok"]), int(r["valid"])
        except (TypeError, ValueError):
            continue
        if valid not in (0, 1) or not echo_consistent(echo_flag, vals[0]) or r["label"] not in KEYS:
            continue
        echo_ok, imu_ok = flags(vals, valid)
        if base is None:
            base = r["session_id"] or f.stem
        if last_t is not None and t <= last_t:
            part += 1
        last_t = t
        key = corrected_key(KEYS[r["label"]], t, rules)
        rows.append([t] + vals + [echo_ok, imu_ok, LABELS[key], base if part == 1 else f"{base}_p{part}"])
    return rows


def main(logdir, out, bluetooth_format):
    if bluetooth_format not in ("old", "new"):
        raise ValueError("bluetooth_format must be 'old' or 'new'")
    logdir, out = Path(logdir), Path(out)
    skipped = {}
    corr = load_corrections(logdir / "label_corrections.csv")
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(OUT)
        for f in sorted(logdir.glob("serial_*.txt")):
            for row in bluetooth_rows(f, corr.get(f.name, []), bluetooth_format, skipped):
                w.writerow(row)
        for f in sorted(logdir.glob("*.csv")):
            if f.name == "label_corrections.csv" or f.resolve() == out.resolve():
                continue
            rows = recorder_rows(f, corr.get(f.name, []))
            if rows is None:
                print(f"skipped {f.name}: not a record.py file (header differs)", file=sys.stderr)
                continue
            w.writerows(rows)
    for name, n in skipped.items():
        print(f"{name}: skipped {n} rows with no label key (never labelled)", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("logdir")
    ap.add_argument("output")
    ap.add_argument("--bluetooth-format", required=True, choices=["old", "new"],
                    help="old: 5 Dec firmware (..., valid, key); new: #18/#19 firmware (..., echo_ok, valid, key)")
    a = ap.parse_args()
    main(a.logdir, a.output, a.bluetooth_format)
