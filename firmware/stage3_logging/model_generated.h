#pragma once
#include "inference_core.h"

// Intentional placeholder. No trained model, no simulated classification.
// Replace only with reviewed export from Stanley's real-dataset model.
// Preserve API, exact float feature ordering, and class enum.
static constexpr bool MODEL_READY = false;
inline stage3::Prediction predictGround(const stage3::Features&) {
  return stage3::unknown();
}
