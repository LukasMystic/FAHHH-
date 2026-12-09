# Stage 3 models

- **F1 ground classifier (this folder: `f1/`)**: model handoff for the firmware (#19).
- **F5 guiding-block camera**: separate PR (`ml/f5/`).

## F1 ground classifier (ESP32, HC-SR04 + MPU6050), v2 (8 Dec 2026)

**Prototype for a controlled demo.** Below the proposed bar (macro F1 ≥ 0.85, EDGE recall ≥ 0.90; the Stage 3
guideline itself sets no minimum). **On-device check pending** `[TBD]`.

| | |
|---|---|
| Model | Logistic regression (scikit-learn, balanced classes), exported to plain C: `f1_model.h` (~400 bytes of weights) |
| Window | Last 8 rows (~1 s at 8 Hz) |
| Cadence | **Predict on every new row (stride 1, ~125 ms)** once 8 rows are buffered |
| Window gate | A window is used only if all 8 rows have `imu_ok = 1` and timestamps strictly increase in steps of at most 250 ms (duplicates, backwards steps and a `millis()` wrap are rejected). Otherwise the prediction is **UNKNOWN** and the window warms up again; the last class is never shown as a current prediction (hazard-cue hold is handled separately in #19). Same rule in training, `f1_model.h` and #19 |
| Features (19) | echo fraction; min and median distance of echo rows (400 if none); mean and sample std of pitch, roll, ax, ay, az, gx, gy, gz |
| Output order | `EDGE`, `OBSTACLE`, `SAFE_FLOOR` |
| Data | 23 Bluetooth sessions, 5 Dec 2026, 2,559 rows (`data/raw/` → `data/f1_rows.csv`). `echo_ok` = distance present and 0–400 cm; `imu_ok` = all eight IMU values present (10 rows fail); OBSTACLE rows count only with an echo ≤ 100 cm |

**Held-out results** (leave-one-session-out, every session tested by a model that never saw it; `results/f1_v2_eval_result.txt`):

| Evaluation | Macro F1 (95% range over sessions) | Recall safe / edge / obstacle | Precision safe / edge / obstacle |
|---|---|---|---|
| **Stride 1 (as the firmware runs)** | **0.68 (0.45–0.85)** | 0.74 / **0.69** / 0.97 | 0.85 / 0.65 / 0.42 |
| Stride 4 (for comparison) | 0.75 (0.48–0.87) | 0.80 / 0.70 / 0.94 | 0.87 / 0.65 / 0.62 |

- Obstacle rests on 2 sessions (70 windows at stride 1); at stride 1, 6% of safe-floor windows are called obstacle.
- Nested test of 10 model/feature options on the v1 data: 0.64, no model reliably better (`experiments_v1/`).

**Latency and the 300 ms target:** a prediction every ~125 ms, but a change fills the 8-row window only after up to
~1 s, so the time from a hazard to the physical cue must be measured on the device (warm-up measured separately).

**Parity check (C vs the training feature path):**
```
python3 f1_pipeline.py export data/f1_rows.csv f1_model.h data/f1_parity.csv
gcc -O2 test_f1_model.c -lm -o test_f1 && ./test_f1 data/f1_parity.csv
```
8 Dec result: 2,408 windows (2,398 from the data plus 10 gate boundary cases: step of exactly 250 ms, 251 ms,
duplicate, backwards, uint32 wrap, each with and without an IMU fault), gate identical on all, 2,386 usable, same class
on 2,386/2,386, largest probability difference 8.5e-7. The test fails on an empty fixture.

**Limits:** HC-SR04 pointed forward (edge rows rarely have an echo); short single-class sessions; obstacle on 2 sessions.
Fix: new recording with the sensor tilted down, longer mixed sessions.

**Reproduce:** `python3 build_f1_dataset.py data/raw data/f1_rows.csv --bluetooth-format old` → `python3 f1_pipeline.py eval data/f1_rows.csv`
→ `export` as above.

**Next recording:** `build_f1_dataset.py` also reads the new firmware's logs (#18/#19: `echo_ok` and `valid` columns,
where `valid` means the IMU is healthy), both as Bluetooth logs (`serial_*.txt`) and as CSV files from
`firmware/stage3_logging/tools/record.py` (laptop labelling). Run it on the new recording's folder with
`--bluetooth-format new` (the format must be stated: an unlabelled new-format line has as many fields as a labelled
old one; in `new` mode lines without a label key are skipped, never labelled). Keep old and new Bluetooth logs in
separate folders; `record.py` CSV files are recognised by their header in either mode. The output columns don't
change, so `f1_pipeline.py` needs no change. Check:
`python3 -m unittest ml/f1/test_build_f1_dataset.py` (includes a byte-identical rebuild of the 5 Dec dataset).
