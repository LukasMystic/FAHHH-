# F5 guiding-block camera model (ESP32-CAM)

Separate from the F1 handoff (#24). Trained and evaluated by Stanley, 6–7 Dec 2026. Not yet run on the ESP32-CAM
`[TBD]`. The team decided on 2 Dec that both models are Must; whether F5 stays Must or becomes exploratory is for
the team to confirm.

| | |
|---|---|
| Version | Edge Impulse project 1184709, version 5 "E2b" (deploy version 1) |
| Model | MobileNetV1 0.25 transfer learning, 16-neuron dense layer, dropout 0.1, 40 cycles, LR 0.0005, augmentation on |
| Input | 96×96 RGB, resize mode **Squash** |
| Output order | `line_block`, `plain_floor`, `train_crossing`, `warning_block` |
| Format | Arduino library, int8, EON compiled: `edge_impulse/SIC_8_inferencing.zip` |
| Size (Edge Impulse estimate, ESP32) | 957 ms per photo, 126 KB RAM, 290 KB flash |
| Data | 1,366 labelled photos, 5 Dec 2026 (`data/f5_labels_final.csv`, `data/manifest.csv`; photos not in the repo) |
| Test set | 249 photos from 5 sessions never used in training (s007, s010, s017, s022, s027) |

Decision rule on the cane (`f5_smoothing.h`): average the probabilities of the last 3 photos, no threshold.

| Test result (int8) | Accuracy | Line | Plain | Crossing | Warning |
|---|---|---|---|---|---|
| Per photo, Edge Impulse 0.6 threshold | 57.0% | 65% | 30% | 79% | 60% |
| **Average of last 3 photos** | **73.5%** | 81% | 44% | 86% | **87%** |

Limits: one session per test class; plain floor weak; the delay at a class change (~2 photos) not measured.

**Use:** Arduino IDE → Add .ZIP Library → `SIC_8_inferencing.zip`; open *Examples → SIC_8_inferencing → esp32 →
esp32_camera*; **comment out `#define CAMERA_MODEL_ESP_EYE` (line 35) and enable `CAMERA_MODEL_AI_THINKER`**; board
*AI Thinker ESP32-CAM*; add `#include "f5_smoothing.h"` and call `f5_smooth_push()` after `run_classifier()`.
Check: `python3 test_f5_smoothing.py results/e2b_int8_test_probs.txt` → 73.5% / 87%, as Python.
