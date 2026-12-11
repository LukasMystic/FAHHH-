# SENTRA Stage 3 — Sensor acquisition and data logging
**William / Role 3 · Draft, 8 December 2026.**

This recording-only sketch captures HC-SR04 and MPU6050 data for F1 ground
classification using the proposed schema in
[PR #17](https://github.com/LukasMystic/FAHHH-/pull/17).
[PR #25](https://github.com/LukasMystic/FAHHH-/pull/25) tracks the separate
F5 ESP32-CAM model for guiding blocks. D3 approval and final C1 clearance
still apply before collecting F1 training data.

## 1. Firmware
Open `stage3_logging.ino` in Arduino IDE, choose the actual ESP32 board and compile.
Uses Arduino ESP32 core and built-in Wire only; no extra Arduino libraries are
required. Verify component specifications, voltage levels and wiring with Gebi
before connection/power. Do not connect 5 V ECHO directly to the ESP32; use hardware
owner-approved level shifting. Do not attach actuators for this recording-only phase.
This is an unvalidated student bench prototype: stationary, controlled testing only,
no hazardous drops, platforms or use as a mobility aid.

Nominal sample cadence is 125 ms (8 Hz); elapsed timestamps reflect actual timing,
not guaranteed 8 Hz. Echo and I2C have bounded timeouts, IMU initialization retries,
and invalid readings remain invalid rather than implying a safe class. Boot/reset
starts a new session. Pitch/roll are accelerometer-only estimates; mounting and
motion affect results. Raw slant distance is not measured vertical height.

Serial at 115200, one row per sample:
```text
t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid
```
Diagnostics begin with `#`. The two flags describe independent observations.

| Bench condition | `echo_ok` | `valid` | Recorder behavior |
| --- | --- | --- | --- |
| Echo within (0, 400] cm, healthy IMU | 1 | 1 | Keep distance and allow an active, settled label |
| Echo timeout or out of range, healthy IMU | 0 | 1 | Store `distance_cm=nan` and allow an active, settled label |
| Usable echo, IMU read or tilt failure | 1 | 0 | Keep distance for QA and leave label blank |
| No usable echo, IMU read or tilt failure | 0 | 0 | Keep row for QA and leave label blank |

The recorder skips rows whose distance contradicts `echo_ok`. If required IMU
values are nonfinite, it records `valid=0` and retains the row for QA. Keep
older single-flag captures as legacy inputs for the separate import procedure
in PR #17. Use a new CSV for sessions recorded with this sketch.

## 2. Record a session
From repository root:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r firmware/stage3_logging/tools/requirements.txt
python firmware/stage3_logging/tools/record.py /dev/cu.usbserial-XXX session01 /tmp/sentra-session01.csv
```

Close Serial Monitor before recording; replace the port with the confirmed device.
The recorder appends `label` and `session_id` to the Serial columns. Use
`1`, `2`, or `3` then Enter to label SAFE_FLOOR, EDGE, or OBSTACLE.
`0` then Enter clears the label. This laptop workflow is proposed for D3.
Use 0 before moving between controlled observations; label only once settled.
The terminal repeats the active label and a clear-before-moving reminder every
40 saved rows (about 5 s at nominal 8 Hz). Labels still remain active until
changed; this reminder is not hold-to-label and cannot prevent all operator
errors. Decide the final labeling method with the team at D3.
There is a brief unlabeled period after changes; operator labeling is still
approximate (USB/terminal buffering), so review transition neighborhoods and gaps
offline; do not treat adjacent rows as independent. Ctrl+C stops and preserves CSV.
Use a new unique session/file on any reset or timestamp wrap. Collect only after
mounting approval, with stationary mock setups and a sighted spotter; save real data
and session metadata in the agreed team location, not in this PR.

## 3. Validation
Run from repository root:
```bash
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/test_sensor_math.cpp -o /tmp/sentra_sensor_math && /tmp/sentra_sensor_math
python3 -m unittest discover -s firmware/stage3_logging/tests -v
```

Native checks cover sensor math, parsing, and labeling with artificial inputs.
For the ESP32 bench, compile and flash this revision, then exercise the four
conditions in the table above. With power off, change the IMU connection for
the disconnect case and restore it for a recovery check. Verify the exact CSV
header, cadence, timestamp gaps, and the new-session requirement on reset.
Record ESP32/physical results separately.

## 4. Handoff
After schema and hardware approval, William and Stanley confirm the recording
format and labeling workflow and inspect the real CSVs. PR #19 adds inference,
alert logic, and SOS after the reviewed model handoff and validation.
