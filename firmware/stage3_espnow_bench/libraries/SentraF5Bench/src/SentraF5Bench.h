#pragma once

#include <stddef.h>
#include <stdint.h>

namespace sentra_f5 {

constexpr uint8_t CHANNEL = 6;
constexpr uint32_t SEND_INTERVAL_MS = 1000;
constexpr uint32_t STALE_MS = 2000;
constexpr uint8_t VERSION = 1;
constexpr uint8_t CLASS_COUNT = 4;
constexpr uint16_t FULL_PROBABILITY = 1000;

// Edge Impulse E2b output order. This is independent of the cane's F1 classes.
inline const char *className(uint8_t index) {
  const char *const names[] = {"line_block", "plain_floor", "train_crossing", "warning_block"};
  return index < CLASS_COUNT ? names[index] : "UNKNOWN";
}

inline const char *mqttClassName(uint8_t index) {
  const char *const names[] = {"LINE_BLOCK", "PLAIN_FLOOR", "TRAIN_CROSSING", "WARNING_BLOCK"};
  return index < CLASS_COUNT ? names[index] : "UNKNOWN";
}

struct Frame {
  uint32_t bootId;
  uint32_t sequence;
  uint32_t cameraMs;
  uint8_t classIndex;
  uint16_t probabilities[CLASS_COUNT];
};

// All multi-byte fields use little endian. The wire format does not inherit C++ padding.
using Payload = uint8_t[24];

inline void writeU32(uint8_t *out, uint32_t value) {
  for (uint8_t i = 0; i < 4; ++i) {
    out[i] = static_cast<uint8_t>(value >> (8 * i));
  }
}

inline uint32_t readU32(const uint8_t *in) {
  uint32_t value = 0;
  for (uint8_t i = 0; i < 4; ++i) {
    value |= static_cast<uint32_t>(in[i]) << (8 * i);
  }
  return value;
}

inline void encode(const Frame &frame, Payload &out) {
  out[0] = 'F';
  out[1] = '5';
  out[2] = VERSION;
  out[3] = frame.classIndex;
  writeU32(out + 4, frame.bootId);
  writeU32(out + 8, frame.sequence);
  writeU32(out + 12, frame.cameraMs);
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    const uint16_t probability = frame.probabilities[i];
    out[16 + 2 * i] = static_cast<uint8_t>(probability);
    out[17 + 2 * i] = static_cast<uint8_t>(probability >> 8);
  }
}

inline bool decode(const uint8_t *data, size_t length, Frame &frame) {
  if (!data || length != sizeof(Payload) || data[0] != 'F' || data[1] != '5' ||
      data[2] != VERSION || data[3] >= CLASS_COUNT) {
    return false;
  }
  Frame decoded = {readU32(data + 4), readU32(data + 8), readU32(data + 12), data[3], {}};
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    const uint16_t low = data[16 + 2 * i];
    const uint16_t high = data[17 + 2 * i];
    decoded.probabilities[i] = low | (high << 8);
    if (decoded.probabilities[i] > FULL_PROBABILITY) return false;
  }
  frame = decoded;
  return true;
}

struct LinkState {
  bool received = false;
  uint32_t bootId = 0;
  uint32_t sequence = 0;
  uint32_t lastReceivedMs = 0;

  bool accept(const Frame &frame, uint32_t receivedMs, uint32_t &missed) {
    missed = 0;
    if (received && frame.bootId == bootId) {
      const uint32_t advance = frame.sequence - sequence;
      if (advance == 0 || advance >= 0x80000000u) return false;
      missed = advance - 1;
    }
    received = true;
    bootId = frame.bootId;
    sequence = frame.sequence;
    lastReceivedMs = receivedMs;
    return true;
  }

  bool fresh(uint32_t now) const {
    return received && now - lastReceivedMs < STALE_MS;
  }
};

}  // namespace sentra_f5
