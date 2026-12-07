# F1 ground classifier: dataset and held-out evaluation (7 Dec 2026)

**Status:** prototype (V1, logistic regression), **below the proposed bar** (macro F1 ≥ 0.85, edge recall ≥ 0.90; the Stage 3 guideline itself sets no minimum). Not yet run on the cane: `[TBD]`.
Whether F1 counts as working under the Tue 8 Dec cut-off rule is a team decision `[pending]`.

## Data
- 23 Bluetooth logs from 5 Dec 2026 (`ml/f1/data/raw/`), about 15 s each (the app saved only its screen buffer).
- 2,559 rows at 8 Hz. Label corrections from `label_corrections.csv` applied. No-echo rows kept with `echo_ok = 0` (D3 proposal, William to confirm).

| Class | Rows | Sessions | Rows with an echo | Median distance (echo rows) |
|---|---|---|---|---|
| SAFE_FLOOR | 1,164 | 13 | 27% | 79 cm |
| EDGE | 591 | 6 | 9% | 58 cm |
| OBSTACLE | 257 | 3 | 32% | 13 cm |

16 of 19 labelled sessions hold a single class.

## Evaluation
1 s windows (8 rows, step 4); **leave-one-session-out** (every session tested by a model that never saw it).
Proposed bar (William, `schemas/SCHEMAS.md` §4): macro F1 ≥ 0.85, EDGE recall ≥ 0.90.

| Variant (best of RF / logistic regression) | Macro F1 (95% range over sessions) | EDGE recall |
|---|---|---|
| Always "safe floor" | 0.24 | 0.00 |
| V0 baseline | 0.46 (0.34–0.56) | 0.52 |
| **V1 label clean-up** (OBSTACLE only with an echo ≤ 100 cm) | **0.73 (0.45–0.85)** | **0.66** |
| V2 + holding-style removal | 0.70 (0.41–0.82) | 0.50 |
| V3 + 2 s motion features | 0.64 (0.41–0.79) | 0.66 |
| V4 + smoothing over 3 windows | 0.64 (0.43–0.83) | 0.66 |
| V0 with a **random** split (leaky, for contrast only) | 0.86 | 0.87 |

- A random split would have passed the bar; testing on unseen sessions shows the real level.
- V1 (logistic regression) confusion, rows = true S/E/O: `[[214 61 2] [41 94 8] [0 1 16]]`; precision S/E/O 0.84 / 0.60 / 0.62.
- OBSTACLE after clean-up: only 17 windows from 2 sessions, so its high recall is thin evidence (it acts like a learned "echo within 1 m").
- The best of 10 configurations was chosen on the same 19 sessions, so 0.73 is slightly optimistic.

## Causes
1. HC-SR04 pointing forward: EDGE rows have an echo only 9% of the time, so distance cannot separate the classes.
2. Short, single-class sessions: the model can learn "which session" instead of "which class".
3. OBSTACLE often labelled before the obstacle was within 1 m.

## Model for the cane
`f1_model.h`: V1 logistic regression trained on all sessions; 19 features, 3 classes (~400 bytes of weights), plain C.
`f1_features()` builds the features from the last 8 rows; `f1_predict()` returns the class. Checked against Python:
608/608 windows give the same prediction (`test_f1_model.c`). On-device check `[TBD]`.

## Fix (Stage 4 recording plan)
HC-SR04 tilted down at the floor ~1 m ahead (gate: steady echo ≥ 90% on flat floor); app Log on (2 min ≈ 960 rows);
mixed sessions of 60–90 s (safe → obstacle/edge); OBSTACLE only within 1 m, EDGE within one step; at least 8 sessions
containing each class, 3+ places, 2+ people holding the cane.

## Files
- Model and code: `ml/f1/` (`f1_model.h`, `test_f1_model.c`, scripts); model card: `ml/README.md`
- Data: `ml/f1/data/` (raw logs, `label_corrections.csv`, `f1_rows.csv`); results: `ml/f1/results/`

## Advanced models, nested evaluation (7 Dec, 22:30)
Label clean-up on; features {1 s basic, 2 s + motion} × models {LogReg, RF, ExtraTrees, HistGradientBoosting, MLP}.
Plain leave-one-session-out per configuration ranged from macro F1 0.63 to 0.79 (best: ExtraTrees and MLP on 2 s + motion, 0.79,
EDGE recall 0.59 / 0.62). **Nested** evaluation (the configuration is picked using only the training sessions, then
scored once on the held-out session) gives the honest score for "try them all, keep the best":
**macro F1 0.64, recall safe / edge / obstacle 0.75 / 0.57 / 0.82**. The pick changed between folds
(ExtraTrees 1 s ×5, MLP 2 s ×5, ExtraTrees 2 s ×3, MLP 1 s ×3, RF ×1, LogReg ×1): no model is reliably better.
Decision: keep logistic regression (highest edge recall, 0.66; ~400 bytes on the ESP32). Its 0.73 is also a best-of
number, so the realistic level with this data is about macro F1 0.6–0.75.
Script: `ml/f1/nested_advanced.py`; output: `ml/f1/results/nested_advanced_result.txt`.
