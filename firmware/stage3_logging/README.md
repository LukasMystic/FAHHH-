# SENTRA Stage 3 — Sensor logging and F1 bench inference
**William / Role 3 · Draft, 8 December 2026.**

Recording is the default mode. It uses the proposed Serial and CSV schema in
[PR #17](https://github.com/LukasMystic/FAHHH-/pull/17) and its implementation in
[PR #18](https://github.com/LukasMystic/FAHHH-/pull/18). Section 5 describes the optional
F1 path for supervised stationary bench tests. D3 approval and final C1 clearance
still apply before collecting training data.

[PR #25](https://github.com/LukasMystic/FAHHH-/pull/25) tracks the separate
F5 ESP32-CAM model for guiding blocks. See §6 for the optional F5 receiver.

## 1. Firmware
Open `stage3_logging.ino` in Arduino IDE, choose the actual ESP32 board and compile.
Recording mode uses the Arduino ESP32 core and built-in Wire. Bench mode also
uses the OLED libraries in `bench_libraries.txt`. Verify component specifications, voltage levels and wiring with Gebi
before connection/power. Do not connect 5 V ECHO directly to the ESP32; use hardware
owner-approved level shifting. Do not attach actuators for the default recording-only phase.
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

William and Stanley confirm the recording workflow and validate the export against
the proposed D3 contract. Review the C1 wiring and C2/D4 behavior before interpreting
any physical test. SOS remains local. Final SOS clear and acknowledgement behavior
are pending. The draft latch clears on reboot.

## 5. Optional F1 bench inference

- `ENABLE_BENCH_INFERENCE=0` in `config.h` selects recording. Set it to `1`
  only for a supervised stationary bench test using the verified MPU6050 orientation,
  HC-SR04 mounting, and wiring from the hardware review. Install the OLED libraries
  listed in `bench_libraries.txt` for this mode.
- `f1_model.h` is the V2 logistic-regression export from Stanley's
  [PR #24](https://github.com/LukasMystic/FAHHH-/pull/24), commit
  `89724576359d99113ca601f106b35d74d47d000b` at `ml/f1/f1_model.h`.
  The C interface uses 19 features from the latest 8 rows and maps the model indices
  in this order: `EDGE`, `OBSTACLE`, `SAFE_FLOOR`. The adapter passes sample time
  into `t_ms` and maps the Serial IMU health flag `valid` to the model's `imu_ok`.
- The runtime evaluates each usable row after warm-up, nominally every 125 ms.
  Stanley's leave-one-session-out evaluation at this stride reports macro F1
  **0.68** and EDGE recall **0.69**. The proposed thresholds are 0.85 and 0.90,
  respectively. Board measurements for the V2 candidate are pending.
- Preprocessing matches the recorded precision: four decimals for distance, pitch,
  roll and gyro, five for acceleration. The model keeps no-echo rows with a healthy
  IMU and uses 400 cm for distance minimum and median if the whole window has no echo.
  An IMU fault, timestamp repeat/reset/wrap, or gap above 250 ms resets the window.
  Prediction is `UNKNOWN` until eight usable rows are available. A previously stable
  hazard can continue as a cue for up to 375 ms while prediction is unavailable.
- Three matching predictions stabilize the class. The passive buzzer uses the 3.5 kHz
  starting tone discussed in [PR #23](https://github.com/LukasMystic/FAHHH-/pull/23),
  with distinct hazard pulses. Hazard cues take priority over queued SOS confirmation.
  Conduct tests away from platform edges and hazardous drops.

### Parity and timing

Generate fixtures from the pinned PR #24 commit using Python with NumPy, pandas and
scikit-learn. The native checker runs the same adapter used by the firmware. The
fixtures include training-session inputs and dedicated window boundary cases.

```bash
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/test_inference_core.cpp -o /tmp/sentra_inference && /tmp/sentra_inference
sentra_fixture_dir=$(mktemp -d)
git archive 89724576359d99113ca601f106b35d74d47d000b ml/f1 | tar -x -C "$sentra_fixture_dir"
python3 "$sentra_fixture_dir/ml/f1/f1_pipeline.py" export \
  "$sentra_fixture_dir/ml/f1/data/f1_rows.csv" \
  "$sentra_fixture_dir/f1_model.h" "$sentra_fixture_dir/f1_parity.csv"
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/model_parity.cpp -o "$sentra_fixture_dir/model_parity"
"$sentra_fixture_dir/model_parity" "$sentra_fixture_dir/f1_parity.csv"
```

The native adapter matched Python's gate decision on all **2,408 windows** and
the class on all **2,386 usable windows**. The largest absolute difference across
all three class probabilities was **8.48 × 10⁻⁷**. Coverage includes the 250/251 ms
gap boundary, repeated and backwards timestamps, uint32 wrap, and IMU faults.

For the physical ESP32 run, record the Serial log with both recording and bench
builds and collect these measurements separately.

| Measurement | Evidence |
| --- | --- |
| Cadence and per-loop cost | `# TIMING` reports sample rate, max sample gap, sensor read, inference, OLED and loop durations |
| Cold start or recovery | First usable sample to `# INFERENCE_READY`. Eight nominal samples span 875 ms from first to last |
| Ground change to actual cue | Time a controlled ground change and the physical motor or buzzer response on the same video or instrument clock. `# CLASS_CHANGED` gives firmware timing context |
| Fault and SOS behavior | Verify no-echo with healthy IMU stays in the window, IMU disconnection resets it, and SOS confirmation plays after a hazard cue ends |

At 8 Hz, three matching predictions can take 250–375 ms depending on phase, once
new inputs are capable of yielding the new prediction. Window history, I/O and
actuation can add delay. The 300 ms target requires a physical measurement on
this revision. The pre-existing ESP32 timing run on `4cf2c52` used the
placeholder and cannot validate this F1 build.

## 6. Combined F1 and F5 bench mode

1. Copy the current `firmware/stage3_espnow_bench/libraries/SentraF5Bench` folder
   to the Arduino sketchbook's `libraries` directory. Install the OLED libraries
   from `bench_libraries.txt`.
2. Set `ENABLE_BENCH_INFERENCE` and `ENABLE_F5_BENCH_RECEIVER` to `1` in
   `config.h`. Upload `stage3_logging.ino` to the cane ESP32. Keep the tested
   E2b sender on the ESP32-CAM and use the same cane STA MAC and channel 6.
3. Run the stationary bench check with both boards powered and the hotspot off.
   At 115200 baud the cane should show `# F5 LINK=LIVE` and `# RX` lines while
   OLED shows the F1 state and the current F5 class. Disconnect and restart the
   camera with the cane running. About 2 s after the last accepted frame, F5
   becomes `UNKNOWN` and returns to a class when valid packets resume. The OLED
   picks up that state on its next refresh.
4. Compare the existing F1 bench cues and `# TIMING` output with the camera
   running and with it off. The receiver supplies F5 diagnostics and the OLED
   label. Motor and buzzer cues come from the existing F1 and SOS logic.
