"""Capture real Stage 3 telemetry to a new labeled CSV. No network required."""
import argparse
import csv
import math
import re
import threading
import time
from pathlib import Path

SERIAL_FIELDS = "t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid".split(",")
DATASET_FIELDS = SERIAL_FIELDS + ["label", "session_id"]
LABELS = {"0": "", "1": "SAFE_FLOOR", "2": "EDGE", "3": "OBSTACLE"}
TRANSITION_SECONDS = 0.25
REMINDER_ROWS = 40  # about 5 s at nominal 8 Hz

def parse_sample(line):
    """Ignore debug lines, headers, malformed rows; keep invalid rows for QA."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    cols = line.split(",")
    if len(cols) != len(SERIAL_FIELDS):
        return None
    try:
        timestamp = int(cols[0])
        distance = float(cols[1])
        imu_fields = cols[2:-2]
        imu_values = [float(v) for v in imu_fields]
        echo_ok, valid = map(int, cols[-2:])
    except ValueError:
        return None
    if not 0 <= timestamp <= 0xffffffff or echo_ok not in (0, 1) or valid not in (0, 1):
        return None
    # A contradictory distance and flag would turn corrupt data into a labeled row.
    if (echo_ok and not 0 < distance <= 400) or (not echo_ok and not math.isnan(distance)):
        return None
    valid = bool(valid) and all(math.isfinite(value) for value in imu_values)
    # Canonicalize invalid nonfinite values; retain available measurements.
    imu_fields = [field if math.isfinite(value) else "nan" for field, value in zip(imu_fields, imu_values)]
    fields = [str(timestamp), cols[1] if echo_ok else "nan", *imu_fields, str(echo_ok), str(int(valid))]
    return timestamp, fields, valid

def dataset_row(parsed, label, session, settled):
    _, cols, valid = parsed
    if label not in LABELS.values():
        raise ValueError("Unknown label")
    return cols + [label if valid and settled else "", session]

def progress_message(count, labeled, invalid, skipped, label):
    reminder = ("; press 0 + Enter before moving" if label
                else "; select a label only once settled")
    return ("rows=%d labeled=%d invalid=%d skipped=%d | active label=%s%s"
            % (count, labeled, invalid, skipped, label or "(unlabeled)", reminder))

class Clock:
    def __init__(self):
        self.last = None

    def accept(self, stamp):
        if self.last is not None and stamp <= self.last:
            raise ValueError("Device timestamp reset/repeated/wrapped. Start a new session.")
        self.last = stamp

def main():
    import serial
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("port")
    p.add_argument("session_id")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.session_id):
        p.error("session_id must be 1–64 ASCII letters, numbers, underscores or hyphens")
    if args.output.suffix.lower() != ".csv":
        p.error("output must end in .csv")
    if args.output.exists():
        p.error("output already exists; choose a new session/file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    state = {"label": "", "changed": time.monotonic()}
    lock = threading.Lock()

    def commands():
        while True:
            try:
                key = input("0 clear / 1 safe / 2 edge / 3 obstacle > ").strip()
            except EOFError:
                with lock:
                    state.update(label="", changed=time.monotonic())
                return
            if key in LABELS:
                with lock:
                    state.update(label=LABELS[key], changed=time.monotonic())
                print("Label:", LABELS[key] or "(unlabeled)",
                      "— press 0 + Enter before moving" if LABELS[key] else "— label only once settled")

    clock = Clock()
    count = labeled = invalid = skipped = 0
    try:
        with serial.Serial(args.port, 115200, timeout=1) as port, args.output.open("x", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(DATASET_FIELDS)
            port.reset_input_buffer()
            threading.Thread(target=commands, daemon=True).start()
            while True:
                raw = port.readline()
                if not raw:
                    continue
                if not raw.endswith(b"\n"):
                    skipped += 1
                    continue
                parsed = parse_sample(raw.decode("ascii", errors="replace"))
                if parsed is None:
                    skipped += 1
                    continue
                try:
                    clock.accept(parsed[0])
                except ValueError as exc:
                    raise SystemExit(str(exc)) from exc
                with lock:
                    label = state["label"]
                    settled = time.monotonic() - state["changed"] >= TRANSITION_SECONDS
                row = dataset_row(parsed, label, args.session_id, settled)
                writer.writerow(row)
                out.flush()
                count += 1
                labeled += bool(row[-2])
                invalid += not parsed[2]
                if count % REMINDER_ROWS == 0:
                    with lock:
                        active_label = state["label"]
                    print(progress_message(count, labeled, invalid, skipped, active_label), flush=True)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        print("rows=%d labeled=%d invalid=%d skipped=%d" % (count, labeled, invalid, skipped))

if __name__ == "__main__":
    main()
