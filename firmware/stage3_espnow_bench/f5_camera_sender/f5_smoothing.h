#pragma once

#include <stdint.h>
#include <string.h>

// Adapted from PR #25, 7c4130c, ml/f5/f5_smoothing.h.
// Preserve its window, gap reset, summation order and first-class tie break.
// Expose the average as well so the transmitted scores match the decision.
namespace sentra_f5 {

class Smoother {
 public:
  uint8_t push(const float (&scores)[4], uint32_t now, float (&averages)[4]) {
    if (count_ && now - lastMs_ > 3500) {
      count_ = 0;
      next_ = 0;
    }
    lastMs_ = now;
    memcpy(window_[next_], scores, sizeof(scores));
    next_ = (next_ + 1) % 3;
    if (count_ < 3) ++count_;

    uint8_t best = 0;
    float bestSum = -1.0f;
    for (uint8_t cls = 0; cls < 4; ++cls) {
      float sum = 0.0f;
      for (uint8_t i = 0; i < count_; ++i) sum += window_[i][cls];
      averages[cls] = sum / count_;
      if (sum > bestSum) {
        best = cls;
        bestSum = sum;
      }
    }
    return best;
  }

 private:
  float window_[3][4] = {};
  uint32_t lastMs_ = 0;
  uint8_t count_ = 0;
  uint8_t next_ = 0;
};

}  // namespace sentra_f5
