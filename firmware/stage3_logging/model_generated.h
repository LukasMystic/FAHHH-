#pragma once
#include "f1_model.h"
#include "inference_core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace stage3 {
struct Features {
  float values[F1_N_FEAT];
};

// Match the decimal precision of the Serial fields used to train F1.
inline float recordedPrecision(float value, int places) {
  char buffer[32];
  const int n = snprintf(buffer, sizeof(buffer), "%.*f", places, double(value));
  return n > 0 && size_t(n) < sizeof(buffer) ? strtof(buffer, nullptr) : NAN;
}

struct FeatureWindow {
  bool update(const Sample& s, Features& out) {
    if (!s.valid || !isfinite(s.pitchDeg) || !isfinite(s.rollDeg) ||
        !isfinite(s.axG) || !isfinite(s.ayG) || !isfinite(s.azG) ||
        !isfinite(s.gxDps) || !isfinite(s.gyDps) || !isfinite(s.gzDps) ||
        (s.echoOk && !(s.distanceCm > 0.0f && s.distanceCm <= 400.0f)) ||
        (!s.echoOk && !isnan(s.distanceCm))) {
      count = 0;
      return false;
    }

    if (count && (s.tMs <= lastTime || s.tMs - lastTime > F1_MAX_GAP_MS)) count = 0;
    const f1_row_t row{
      s.tMs,
      s.echoOk ? recordedPrecision(s.distanceCm, 4) : NAN,
      recordedPrecision(s.pitchDeg, 4), recordedPrecision(s.rollDeg, 4),
      recordedPrecision(s.axG, 5), recordedPrecision(s.ayG, 5), recordedPrecision(s.azG, 5),
      recordedPrecision(s.gxDps, 4), recordedPrecision(s.gyDps, 4), recordedPrecision(s.gzDps, 4),
      s.echoOk, s.valid
    };
    if (count == F1_WIN) {
      memmove(rows, rows + 1, sizeof(rows) - sizeof(rows[0]));
      --count;
    }
    rows[count++] = row;
    lastTime = s.tMs;
    if (count < F1_WIN || !f1_window_ok(rows)) return false;
    f1_features(rows, out.values);
    return true;
  }

 private:
  f1_row_t rows[F1_WIN];
  uint8_t count = 0;
  uint32_t lastTime = 0;
};

inline Prediction predictGround(const Features& features, float* classProbabilities = nullptr) {
  // The generated class order differs from the application enum.
  constexpr Class classes[F1_N_CLASS] = {Class::EDGE, Class::OBSTACLE, Class::SAFE_FLOOR};
  float localProbabilities[F1_N_CLASS];
  float* probabilities = classProbabilities ? classProbabilities : localProbabilities;
  const int index = f1_predict(features.values, probabilities);
  const Prediction p{classes[index], probabilities[index]};
  return validPrediction(p) ? p : unknown();
}
}
