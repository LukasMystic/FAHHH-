#pragma once
#include <stdint.h>
#include <math.h>

namespace stage3 {
struct Sample {
  uint32_t tMs;
  float distanceCm, pitchDeg, rollDeg;
  float axG, ayG, azG, gxDps, gyDps, gzDps;
  bool echoOk, valid;
};

inline Sample emptySample(uint32_t tMs) {
  return {tMs, NAN, NAN, NAN, NAN, NAN, NAN, NAN, NAN, NAN, false, false};
}

inline int16_t decodeWord(uint8_t hi, uint8_t lo) {
  uint16_t word = (uint16_t(hi) << 8) | lo;
  return int16_t(word <= 32767 ? int32_t(word) : int32_t(word) - 65536);
}

inline float distanceFromEcho(uint32_t durationUs) {
  const float cm = float(durationUs) * 0.0343f / 2.0f;
  return durationUs && cm > 0.0f && cm <= 400.0f ? cm : NAN;
}

inline bool decodeImu(const uint8_t* data, Sample& s) {
  // Register block: accelerometer XYZ, temperature (ignored), gyroscope XYZ.
  s.axG = decodeWord(data[0], data[1]) / 16384.0f;
  s.ayG = decodeWord(data[2], data[3]) / 16384.0f;
  s.azG = decodeWord(data[4], data[5]) / 16384.0f;
  s.gxDps = decodeWord(data[8], data[9]) / 131.0f;
  s.gyDps = decodeWord(data[10], data[11]) / 131.0f;
  s.gzDps = decodeWord(data[12], data[13]) / 131.0f;
  // Accelerometer-only tilt estimate, not a fused attitude solution.
  const float norm = sqrtf(s.axG*s.axG + s.ayG*s.ayG + s.azG*s.azG);
  if (norm < 0.1f) return false;
  constexpr float RAD_TO_DEG_F = 57.295779513f;
  s.pitchDeg = atan2f(-s.axG, sqrtf(s.ayG*s.ayG + s.azG*s.azG)) * RAD_TO_DEG_F;
  s.rollDeg = atan2f(s.ayG, s.azG) * RAD_TO_DEG_F;
  return isfinite(s.pitchDeg) && isfinite(s.rollDeg);
}
}
