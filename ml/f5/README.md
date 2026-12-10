# F5 guiding-block camera model (ESP32-CAM)

Separate from the F1 handoff (#24). Trained and evaluated by Stanley, 6–7 Dec 2026. F5 stays in Stage 3, and
`train_crossing` is its 4th class (both agreed by all four on 8 Dec).

**Bench test, 9 Dec (William, with Gebi):** E2b runs on the ESP32-CAM and its predictions reach the cane's ESP32 over
ESP-NOW. With dummy data first: the cane detects when the camera goes off, and data resumes when it comes back without
restarting the cane. On-device time per photo and the line-to-warning delay at a block change: `[TBD]`.

| | |
|---|---|
| Version | Edge Impulse project 1184709, version 5 "E2b" (deploy version 1) |
| Model | MobileNetV1 0.25 transfer learning, 16-neuron dense layer, dropout 0.1, 40 cycles, LR 0.0005, augmentation on |
| Input | 96×96 RGB, resize mode **Squash** |
| Output order | `line_block`, `plain_floor`, `train_crossing`, `warning_block` |
| Format | Arduino library, int8, EON compiled: `edge_impulse/SIC_8_inferencing.zip` |
| Size (Edge Impulse estimate, ESP32) | 957 ms per photo, 126 KB RAM, 290 KB flash (on-device time per photo: `[TBD]`) |
| Data | 1,366 labelled photos, 5 Dec 2026 (`data/f5_labels_final.csv`, `data/manifest.csv`; photos not in the repo) |
| Test set | 249 photos from 5 sessions never used in training (s007, s010, s017, s022, s027) |

Decision rule, run on the ESP32-CAM (`f5_smoothing.h`): average the probabilities of the last 3 photos, no threshold.
The ESP32-CAM then sends only the decided class to the cane over ESP-NOW (agreed 8 Dec); the cane runs neither the
model nor the averaging.

| Test result (int8) | Accuracy | Line | Plain | Crossing | Warning |
|---|---|---|---|---|---|
| Per photo, Edge Impulse 0.6 threshold | 57.0% | 65% | 30% | 79% | 60% |
| Per photo, no threshold | 66.7% | 78% | 41% | 79% | 72% |
| **Average of last 3 photos, no threshold** | **73.5%** | 81% | 44% | 86% | **87%** |

Removing the threshold accounts for 57.0% → 66.7%; averaging adds 66.7% → 73.5% (paired test on the same photos:
33 fixed vs 16 broken, p = 0.02; warning 12 vs 3, p = 0.035).

Limits: one session per test class; plain floor weak; the delay at a class change (~2 photos) not measured.

**Use:**
1. Arduino IDE → Add .ZIP Library → `SIC_8_inferencing.zip`; open *Examples → SIC_8_inferencing → esp32 →
   esp32_camera*; board *AI Thinker ESP32-CAM*.
2. **Comment out `#define CAMERA_MODEL_ESP_EYE` (line 35) and enable `CAMERA_MODEL_AI_THINKER`.**
3. **Resize the whole frame (Squash), don't crop.** E2b was trained on photos squashed to 96×96, but the example's
   `ei_camera_capture()` calls `crop_and_interpolate_rgb888(...)` (about line 347), which crops to a square first. Replace
   that call with:
   ```cpp
   ei::image::processing::resize_image_using_mode(out_buf, EI_CAMERA_RAW_FRAME_BUFFER_COLS,
       EI_CAMERA_RAW_FRAME_BUFFER_ROWS, out_buf, img_width, img_height, 3, EI_CLASSIFIER_RESIZE_MODE);
   ```
   `EI_CLASSIFIER_RESIZE_MODE` is Squash for this model, so the full frame is resized with no crop (3 = bytes per RGB
   pixel). The example captures 320×240 and the training photos were 640×480: both 4:3, so the squash is the same shape.
4. Don't use the library's 0.6 threshold (`EI_CLASSIFIER_THRESHOLD`): add `#include "f5_smoothing.h"` and call
   `f5_smooth_push()` after `run_classifier()` (average of the last 3 photos, no threshold), then send the returned
   class to the cane over ESP-NOW (William builds both sides; bench-tested 9 Dec).
Check: `python3 test_f5_smoothing.py results/e2b_int8_test_probs.txt` compares the C decision with Python photo by
photo (249/249 must match) and fails if accuracy or warning recall differ from 73.5% / 87%.
