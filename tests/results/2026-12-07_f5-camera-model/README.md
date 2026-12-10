# F5 guiding-block camera model: training runs and evaluation (7 Dec 2026)

**Status:** prototype selected (E2b + 3-photo averaging). The Stage 3 guideline sets no minimum score; it asks for accuracy, precision, recall/F1, a confusion matrix and insight into the results. Bench test 9 Dec (William, with Gebi): E2b runs on the ESP32-CAM and its predictions reach the cane over ESP-NOW; the link recovers when the camera restarts. On-device time per photo and the line-to-warning delay are `[TBD]`.

## Data
- 1,366 labelled photos from the ESP32-CAM (VGA, 1 photo/s), 5 Dec 2026, folders `s005`–`s029`.
- Classes: `line_block`, `plain_floor`, `warning_block`, `train_crossing` (the 4th class, agreed by all four on 8 Dec).
- **Split by folder** (whole sessions held out): test = `s007`, `s010`, `s017`, `s022`, `s027` (249 photos: line 81, plain 66, warning 60, crossing 42). Train = the other 20 folders (1,117 photos). Edge Impulse's validation split (20%) is random within training folders, so only the **test** numbers count.
- Each test class comes from 1–2 sessions, so every number describes those places only.

## Data checks
- **Blind label check:** 60 random photos (15 per class) relabelled without seeing the labels: 52/60 agree (87%, 95% range 76–93%). Same person both times, so this measures consistency. No full relabel.
- **Crop:** "Fit shortest axis" (centre crop 640×480 → 480×480) removed over half the yellow pixels in 25% of training warning photos. Switched to **Squash**.
- Warning-block failures are not label noise: 54/60 test warning photos clearly show the strip; right and wrong predictions have the same yellow coverage.

## Runs (Edge Impulse, transfer learning, 40 cycles, LR 0.0005, augmentation on, dropout 0.1)
Test recall at Edge Impulse's 0.6 confidence threshold; speed = Edge Impulse estimate for ESP32.

| Run | Model | Input | int8 overall | int8 warning | int8 line | int8 plain | int8 crossing | int8 ms/photo | RAM |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | MobileNetV2 0.35, 16 n | 96, fit shortest | 56.6% | 10% | 49% | 97% | 74% | ~1,494 | ~255 KB |
| E1 | MobileNetV2 0.35, 16 n | 96, squash | 56.6% | 17% | 58% | 85% | 67% | 1,494 | 255 KB |
| E2 | MobileNetV1 0.25, 0 n | 96, squash | 49.8% | 42% | 54% | 32% | 81% | 942 | 126 KB |
| E3 | MobileNetV1 0.25, 0 n | 160, squash | 49.8% | 45% | 53% | 30% | 81% | 2,523 | 257 KB |
| **E2b** | MobileNetV1 0.25, 16 n | 96, squash | **57.0%** | **60%** | 65% | 30% | 79% | **957** | **126 KB** |

Baseline speed/RAM: same architecture and input as E1, so taken as equal (the baseline model was overwritten before its ESP32 estimate was read).

Paired comparisons on the same 60 warning photos (McNemar): E2 vs E1 int8 p = 0.006; E3 vs E2 p = 0.85 (resolution does not help); E2b vs E2 p = 0.019 (mostly higher confidence: top-class only p = 0.39).

**Selection rule (set before the runs):** highest int8 warning recall within ≤ 1 s per photo (proposed budget) → **E2b**.

## Decision rule on the ESP32-CAM (no retraining)
| Rule (E2b int8) | Accuracy | Line | Plain | Crossing | Warning | No answer |
|---|---|---|---|---|---|---|
| Per photo, 0.6 threshold | 57.0% | 65% | 30% | 79% | 60% | 25% |
| Per photo, no threshold | 66.7% | 78% | 41% | 79% | 72% | 0% |
| **Average of last 3 photos, no threshold** | **73.5%** | 81% | 44% | 86% | **87%** | 0% |

- Average-3 vs per photo (both no threshold), same photos: 33 fixed vs 16 broken, p = 0.02; warning 12 vs 3, p = 0.035.
- **Caveat:** all test folders hold one class, so the delay at a class change (about 2 photos, ~2 s) is not measured.
- Implemented in `f5_smoothing.h`; the C version reproduces the Python result (73.5%, warning 87%) on the 249 test photos.
- Runs on the ESP32-CAM, which then sends only the decided class to the cane over ESP-NOW (agreed 8 Dec).

## Limitations
- Plain floor is weak (44% with averaging): test folder `s007` is unlike any training plain floor (needs more varied recordings).
- One training run per setting; differences of a few photos can be training randomness.
- Several settings were compared on the same test set, so the chosen numbers are slightly optimistic.

## Next
1. Deployed E2b int8 to the ESP32-CAM (9 Dec); measure real ms/photo `[TBD]`.
2. Done 9 Dec: the decided class reaches the cane over ESP-NOW (William built both sides; bench test on the two boards).
3. Record sessions with class changes (line → warning) to measure the averaging delay, end to end on the cane.
4. Stage 4: more varied plain-floor and warning-strip sessions.

## Files
- Model: `ml/f5/edge_impulse/SIC_8_inferencing.zip` (Edge Impulse version 5 "E2b", int8, EON); decision rule: `ml/f5/f5_smoothing.h`; model card and flashing steps: `ml/f5/README.md`
- Labels and split: `ml/f5/data/` (`f5_labels_final.csv`, `manifest.csv`, blind check); data checks and results: `ml/f5/results/`
- Scripts: `ml/f5/`. The photos stay on Stanley's laptop (`Dataset/`), not in the repo: some show passers-by.
