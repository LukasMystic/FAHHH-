#pragma once
#include "sensor_math.h"
#include <stdio.h>
#include <stdlib.h>

namespace stage3 {
enum class Class : uint8_t { UNKNOWN, SAFE_FLOOR, EDGE, OBSTACLE };
inline const char* className(Class cls) {
  switch (cls) {
    case Class::SAFE_FLOOR: return "SAFE_FLOOR";
    case Class::EDGE: return "EDGE";
    case Class::OBSTACLE: return "OBSTACLE";
    default: return "UNKNOWN";
  }
}
struct Features { float distance_cm, pitch_deg, roll_deg, delta_cm; };
struct Prediction { Class cls; float confidence; };
inline Prediction unknown() { return {Class::UNKNOWN, 0.0f}; }
inline bool validPrediction(Prediction p) {
  return p.cls >= Class::SAFE_FLOOR && p.cls <= Class::OBSTACLE &&
         isfinite(p.confidence) && p.confidence >= 0 && p.confidence <= 1;
}

// Match the four decimal places emitted by the sensor-logging PR's Serial CSV.
inline float recordedPrecision(float x) {
  char buffer[32];
  const int n = snprintf(buffer, sizeof(buffer), "%.4f", double(x));
  return n > 0 && size_t(n) < sizeof(buffer) ? strtof(buffer, nullptr) : NAN;
}

struct FeatureWindow {
  bool ready = false;
  float previous = 0;
  uint32_t lastTime = 0;

  bool update(const Sample& s, Features& out) {
    if (!s.valid || !isfinite(s.distanceCm) || s.distanceCm <= 0 ||
        s.distanceCm > 400 || !isfinite(s.pitchDeg) || !isfinite(s.rollDeg)) {
      ready = false;
      return false;
    }
    const float d = recordedPrecision(s.distanceCm);
    const float pitch = recordedPrecision(s.pitchDeg);
    const float roll = recordedPrecision(s.rollDeg);
    if (!isfinite(d) || d <= 0 || !isfinite(pitch) || !isfinite(roll)) {
      ready = false;
      return false;
    }
    // Device restart/wrap, repeated timestamps, missing samples: new window.
    const bool contiguous = ready && s.tMs > lastTime && s.tMs - lastTime <= 250;
    out = {d, pitch, roll, contiguous ? d - previous : 0.0f};
    previous = d;
    lastTime = s.tMs;
    ready = true;
    return contiguous;
  }
};

inline bool hazard(Class cls) { return cls == Class::EDGE || cls == Class::OBSTACLE; }
// Provisional bench policy, not a final C2 contract. A stale hazard is a
// local warning cue only, not a new valid prediction or confidence.
constexpr uint32_t HAZARD_CUE_HOLD_MS = 375;
struct Stabilizer {
  Prediction stable = unknown();
  Class candidate = Class::UNKNOWN;
  uint8_t count = 0;
  Class heldHazard = Class::UNKNOWN;
  uint32_t heldSince = 0;

  Class cueClass(uint32_t now) const {
    if (stable.cls == Class::UNKNOWN && hazard(heldHazard) &&
        uint32_t(now - heldSince) < HAZARD_CUE_HOLD_MS) return heldHazard;
    return stable.cls;
  }

  bool update(Prediction p, uint32_t now) {
    Class old = stable.cls;
    if (!validPrediction(p)) {
      if (hazard(stable.cls)) {
        heldHazard = stable.cls;
        heldSince = now;
      }
      stable = unknown();
      candidate = Class::UNKNOWN;
      count = 0;
    } else {
      if (candidate != p.cls) { candidate = p.cls; count = 1; }
      else if (count < 3) ++count;
      if (count == 3) {
        stable = p;
        heldHazard = Class::UNKNOWN;
      }
    }
    return old != stable.cls;
  }
};

struct Sos {
  bool raw = false, debounced = false, fired = false, latched = false;
  uint32_t changedAt = 0, pressedAt = 0;
  bool update(bool down, uint32_t now) {
    if (down != raw) { raw = down; changedAt = now; }
    if (raw != debounced && uint32_t(now - changedAt) >= 40) {
      debounced = raw;
      if (debounced) { pressedAt = now; fired = false; }
    }
    // A release just before the threshold must not activate SOS while debouncing.
    if (raw && debounced && !fired && uint32_t(now - pressedAt) >= 3000) {
      fired = true;
      if (!latched) { latched = true; return true; }
    }
    return false;
  }
};

// Queue confirmation until the hazard cue ends. If interrupted, restart the
// confirmation interval on the next non-hazard period instead of expiring it.
struct SosConfirmation {
  bool pending = false;
  bool playing = false;
  uint32_t started = 0;
  void request() { pending = true; playing = false; }
  bool update(uint32_t now, bool hazardActive, uint32_t durationMs) {
    if (!pending) return false;
    if (hazardActive) { playing = false; return false; }
    if (!playing) { started = now; playing = true; }
    if (uint32_t(now - started) >= durationMs) {
      pending = playing = false;
      return false;
    }
    return true;
  }
};

struct Cue { bool motor, buzzer; };
inline Cue cueFor(Class cls, uint32_t elapsed, bool confirmSos) {
  // Hazard patterns win over SOS confirmation; OLED/Serial still report SOS.
  if (cls == Class::EDGE) return {true, elapsed % 200 < 100};
  if (cls == Class::OBSTACLE) return {elapsed % 500 < 250, elapsed % 800 < 200};
  // Provisional distinct fault cue, more noticeable than the old short blip.
  // SOS confirmation may extend motor-on but must not suppress fault audio.
  if (cls == Class::UNKNOWN) return {confirmSos || elapsed % 1000 < 500, elapsed % 1000 < 500};
  return {confirmSos, false};
}
}
