# F1 ground classifier: dataset and held-out evaluation (7–8 Dec 2026)

**Status:** prototype for a controlled demo (v2, logistic regression), **below the proposed bar** (macro F1 ≥ 0.85,
EDGE recall ≥ 0.90; the Stage 3 guideline sets no minimum). On-device check `[TBD]`. Whether F1 counts under the
Tue 8 Dec cut-off rule is a team decision `[pending]`. Model handoff: `ml/README.md`.

## Data
- 23 Bluetooth logs from 5 Dec 2026 (`ml/f1/data/raw/`), about 15 s each (the app saved only its screen buffer).
- 2,559 rows at 8 Hz; label corrections from `label_corrections.csv`; no-echo rows kept.
- v2 (8 Dec, after William's review of #24): the firmware's single `valid` flag is split into `echo_ok`
  (distance present, 0–400 cm) and `imu_ok` (all IMU values present). 10 rows have `imu_ok = 0`; 8 of them had a
  real echo and were wrongly counted as "no echo" in v1.

| Class | Rows | Sessions | Rows with an echo | Median distance (echo rows) |
|---|---|---|---|---|
| SAFE_FLOOR | 1,164 | 13 | 27% | 79 cm |
| EDGE | 591 | 6 | 9% | 58 cm |
| OBSTACLE | 257 | 3 | 32% | 13 cm |

16 of 19 labelled sessions hold a single class.

## Evaluation (v2)
Windows of 8 rows; a window is used only if every row has `imu_ok = 1` and timestamps strictly increase in steps of
at most 250 ms (same gate as the firmware; otherwise the prediction is UNKNOWN). OBSTACLE counts only with an echo ≤ 100 cm (the labelling rule). Leave-one-session-out.

| Evaluation | Macro F1 (95% range) | Recall S / E / O | Precision S / E / O |
|---|---|---|---|
| **Stride 1 (firmware cadence)** | **0.68 (0.45–0.85)** | 0.74 / 0.69 / 0.97 | 0.85 / 0.65 / 0.42 |
| Stride 4 | 0.75 (0.48–0.87) | 0.80 / 0.70 / 0.94 | 0.87 / 0.65 / 0.62 |

Confusion at stride 1 (rows true S/E/O, columns predicted S/E/O): `[[805, 208, 68], [145, 389, 27], [2, 0, 68]]`.

## Earlier experiments (v1 data, 7 Dec; `ml/f1/experiments_v1/`)
| Variant | Macro F1 | EDGE recall |
|---|---|---|
| Always "safe floor" | 0.24 | 0.00 |
| Baseline (no clean-up) | 0.46 | 0.52 |
| + label clean-up (chosen) | 0.73 | 0.66 |
| + holding-style removal / motion features / smoothing | 0.64–0.70 | 0.50–0.66 |
| Random split (leaky, for contrast) | 0.86 | 0.87 |
| Nested choice among 10 models (honest "pick the best") | 0.64 | 0.57 |

A random split would have passed the bar; testing on unseen sessions shows the real level. No model beat logistic
regression reliably, and it has the best edge recall.

## Causes
1. HC-SR04 pointing forward: EDGE rows have an echo only 9% of the time.
2. Short, single-class sessions: the model can learn "which session" instead of "which class".
3. OBSTACLE often labelled before the obstacle was within 1 m (handled by the clean-up; leaves 2 sessions).

## Latency
Prediction every row (~125 ms) once 8 rows are buffered. A change fills the window only after up to ~1 s, so the
300 ms target has to be checked on the device: hazard transition to physical cue, warm-up measured separately `[TBD]`.

## Fix (Stage 4 recording plan)
HC-SR04 tilted down at the floor ~1 m ahead (gate: steady echo ≥ 90% on flat floor); app Log on (2 min ≈ 960 rows);
mixed sessions of 60–90 s; OBSTACLE only within 1 m, EDGE within one step; at least 8 sessions containing each class,
3+ places, 2+ people holding the cane.

## Files
- Model and code: `ml/f1/` (`f1_model.h`, `f1_pipeline.py`, `build_f1_dataset.py`, `test_f1_model.c`)
- Data: `ml/f1/data/` (raw logs, `label_corrections.csv`, `f1_rows.csv`); results: `ml/f1/results/`
