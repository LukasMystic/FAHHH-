# Stage 3 models (F1 ground classifier, F5 guiding-block camera)

Trained and evaluated by Stanley, 5–7 Dec 2026. Both are **prototypes**: the numbers below come from sessions the
model never saw in training. Neither meets the proposed acceptance bar (macro F1 ≥ 0.85, edge recall ≥ 0.90); whether
they count under the Tue 8 Dec cut-off rule is a team decision `[pending]`. Neither has run on the real device yet `[TBD]`.
Full write-ups: `tests/results/2026-12-07_f5-camera-model/` and `tests/results/2026-12-07_f1-ground-classifier/`.

## F5 camera model (ESP32-CAM): `f5/`
| | |
|---|---|
| Version | Edge Impulse project 1184709, version 5 "E2b" (deploy version 1) |
| Model | MobileNetV1 0.25 transfer learning, 16-neuron dense layer, dropout 0.1, 40 cycles, LR 0.0005, augmentation on |
| Input | 96×96 RGB, resize mode **Squash** |
| Output | `line_block`, `plain_floor`, `train_crossing`, `warning_block` (this order) |
| Format | Arduino library, int8, EON compiled: `edge_impulse/SIC_8_inferencing.zip` |
| Size (Edge Impulse estimate, ESP32) | 957 ms per photo, 126 KB RAM, 290 KB flash |
| Data | 1,366 labelled ESP32-CAM photos, 5 Dec 2026 (`data/f5_labels_final.csv`, `data/manifest.csv`; photos not in the repo) |
| Test set | 249 photos from 5 sessions never used in training (s007, s010, s017, s022, s027) |

**Decision rule on the cane** (`f5_smoothing.h`): average the probabilities of the last 3 photos, no confidence threshold.

| Test result (int8) | Accuracy | Line | Plain | Crossing | Warning |
|---|---|---|---|---|---|
| Per photo, Edge Impulse 0.6 threshold | 57.0% | 65% | 30% | 79% | 60% |
| **Average of last 3 photos** | **73.5%** | 81% | 44% | 86% | **87%** |

Limits: one session per test class; plain floor weak; the averaging delay at a class change (~2 photos) is not measured.

**Use:**
1. Arduino IDE → *Sketch → Include Library → Add .ZIP Library* → `SIC_8_inferencing.zip`.
2. Open *File → Examples → SIC_8_inferencing → esp32 → esp32_camera*. **Change the camera model**: comment out
   `#define CAMERA_MODEL_ESP_EYE` (line 35) and enable `#define CAMERA_MODEL_AI_THINKER`. Board: *AI Thinker ESP32-CAM*.
3. Add `#include "f5_smoothing.h"` and, after `run_classifier()`, call `f5_smooth_push()` as shown at the top of that file.
4. Record the real time per photo from Serial Monitor `[TBD]`.

## F1 ground classifier (ESP32, HC-SR04 + MPU6050): `f1/`
| | |
|---|---|
| Version | V1, 7 Dec 2026 (`export_f1_model.py`) |
| Model | Logistic regression (scikit-learn, balanced classes), exported to plain C |
| Input | Last 8 rows (~1 s at 8 Hz), predicted every 4 rows; 19 features (echo fraction, min/median distance of echo rows, mean and std of pitch, roll, ax, ay, az, gx, gy, gz) |
| Output | `EDGE`, `OBSTACLE`, `SAFE_FLOOR` (this order) |
| Format | `f1_model.h`: `f1_features()` + `f1_predict()`; about 400 bytes of weights |
| Data | 23 Bluetooth sessions, 5 Dec 2026, 2,559 rows (`data/raw/`, built into `data/f1_rows.csv`); OBSTACLE rows kept only with an echo ≤ 100 cm (matches the labelling rule) |
| Evaluation | Leave-one-session-out: macro F1 **0.73** (95% range 0.45–0.85), recall safe / edge / obstacle 0.77 / 0.66 / 0.94 |
| Realistic level | Nested test of 10 model/feature options: 0.64 → expect about macro F1 0.6–0.75 with this data |

Limits: the HC-SR04 pointed forward (edge rows have an echo only 9% of the time); short single-class sessions; obstacle
rests on 2 sessions. A random split would have shown 0.86 (misleading). Fix: new recording with the sensor tilted down.

**Check the C code:** `gcc test_f1_model.c -lm && ./a.out data/f1_testvec.csv` → 608/608 windows match Python.
For F5: `python3 test_f5_smoothing.py results/e2b_int8_test_probs.txt` → same 73.5% / 87% as Python.

## Reproduce
- F1: `python3 build_f1_dataset.py data/raw data/f1_rows.csv` → `baseline_loso.py`, `processing_experiments.py`,
  `nested_advanced.py` (results in `f1/results/`) → `export_f1_model.py data/f1_rows.csv f1_model.h data/f1_testvec.csv`.
- F5: `scan_photos.py`, `make_review_page_v2.py`, `sort_photos.py` (split by folder), `eda.py`, `make_blind_check.py` /
  `score_blind_check.py`, `f5_postprocessing.py`. They expect the photo folders on Stanley's laptop (`Dataset/`).
