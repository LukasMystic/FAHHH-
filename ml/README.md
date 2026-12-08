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
| Skip rule | No prediction (keep the previous output) if any of the 8 rows has `imu_ok = 0` or two rows are > 250 ms apart. Same rule in training and firmware |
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
8 Dec result: 2,398 windows, skip rule identical on all, 2,385 usable, same class on 2,385/2,385,
largest probability difference 8.5e-7.

**Limits:** HC-SR04 pointed forward (edge rows rarely have an echo); short single-class sessions; obstacle on 2 sessions.
Fix: new recording with the sensor tilted down, longer mixed sessions.

**Reproduce:** `python3 build_f1_dataset.py data/raw data/f1_rows.csv` → `python3 f1_pipeline.py eval data/f1_rows.csv`
→ `export` as above.
