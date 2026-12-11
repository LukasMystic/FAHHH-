// F5 decision rule for the ESP32-CAM: average the class probabilities of the last 3 photos,
// no confidence threshold. Measured on the held-out test set with E2b int8 (7 Dec 2026):
// accuracy 57.0% -> 73.5%, warning-block recall 60% -> 87% (vs per photo with Edge Impulse's 0.6 threshold).
// Caveat: the test folders hold one class each, so the delay at a class change (about 2 photos) was not measured.
//
// Use with the Edge Impulse Arduino library example (esp32_camera), after run_classifier():
//   float p[EI_CLASSIFIER_LABEL_COUNT];
//   for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) p[i] = result.classification[i].value;
//   int cls = f5_smooth_push(p, millis());
//   Serial.printf("class=%s\n", ei_classifier_inferencing_categories[cls]);
//   then send cls to the cane over ESP-NOW: the cane runs neither the model nor this averaging.
#pragma once
#include <stdint.h>
#include <string.h>

#ifndef F5_N_CLASS
#define F5_N_CLASS 4          // line_block, plain_floor, train_crossing, warning_block (Edge Impulse order)
#endif
#define F5_K 3                // photos averaged
#define F5_RESET_MS 3500      // start over after a gap of 4+ s (more than 3 missing photos at 1 photo/s)

static float f5_buf[F5_K][F5_N_CLASS];
static int f5_count = 0, f5_next = 0;
static uint32_t f5_last_ms = 0;

// Adds one photo's probabilities; returns the index of the class with the highest average.
static int f5_smooth_push(const float *probs, uint32_t now_ms) {
  if (f5_count && now_ms - f5_last_ms > F5_RESET_MS) { f5_count = 0; f5_next = 0; }
  f5_last_ms = now_ms;
  memcpy(f5_buf[f5_next], probs, sizeof(float) * F5_N_CLASS);
  f5_next = (f5_next + 1) % F5_K;
  if (f5_count < F5_K) f5_count++;
  int best = 0; float best_v = -1;
  for (int c = 0; c < F5_N_CLASS; c++) {
    float s = 0;
    for (int i = 0; i < f5_count; i++) s += f5_buf[i][c];
    if (s > best_v) { best_v = s; best = c; }
  }
  return best;
}
