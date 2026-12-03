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

// Page 0, 24 bytes from ACC_DATA_X_LSB (0x08) to EUL_Pitch_MSB (0x1F).
constexpr uint8_t BNO055_DATA_START = 0x08;
constexpr uint8_t BNO055_DATA_SIZE = 24;

inline bool decodeBno055(const uint8_t (&data)[BNO055_DATA_SIZE], Sample& s,
                         float& fusedPitchDeg, float& fusedRollDeg) {
  constexpr float LSB_PER_G = 100.0f * 9.80665f;
  constexpr float LSB_PER_DPS = 16.0f;
  constexpr float LSB_PER_DEG = 16.0f;
  s.axG = decodeWord(data[1], data[0]) / LSB_PER_G;
  s.ayG = decodeWord(data[3], data[2]) / LSB_PER_G;
  s.azG = decodeWord(data[5], data[4]) / LSB_PER_G;
  s.gxDps = decodeWord(data[13], data[12]) / LSB_PER_DPS;
  s.gyDps = decodeWord(data[15], data[14]) / LSB_PER_DPS;
  s.gzDps = decodeWord(data[17], data[16]) / LSB_PER_DPS;
  fusedRollDeg = decodeWord(data[21], data[20]) / LSB_PER_DEG;
  fusedPitchDeg = decodeWord(data[23], data[22]) / LSB_PER_DEG;

  // Preserve the logger's accelerometer-only formula. Fusion is a separate diagnostic.
  const float norm = sqrtf(s.axG*s.axG + s.ayG*s.ayG + s.azG*s.azG);
  if (norm < 0.1f) return false;
  constexpr float RAD_TO_DEG_F = 57.295779513f;
  s.pitchDeg = atan2f(-s.axG, sqrtf(s.ayG*s.ayG + s.azG*s.azG)) * RAD_TO_DEG_F;
  s.rollDeg = atan2f(s.ayG, s.azG) * RAD_TO_DEG_F;
  return isfinite(s.pitchDeg) && isfinite(s.rollDeg);
}
}
