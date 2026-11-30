#include "../model_generated.h"
#include <cassert>
#include <iostream>
using namespace stage3;

int main() {
  FeatureWindow w;
  Features f{};
  Sample s = emptySample(100);
  s.valid = true; s.distanceCm = 50.123456f; s.pitchDeg = -10; s.rollDeg = 5;
  assert(!w.update(s, f));
  s.tMs = 225; s.distanceCm = 55.123456f;
  assert(w.update(s, f) && fabsf(f.delta_cm - 5) < 1e-4);
  assert(f.pitch_deg == -10 && f.roll_deg == 5);
  s.tMs = 350; s.valid = false; assert(!w.update(s, f));
  s.tMs = 475; s.valid = true; assert(!w.update(s, f));
  s.tMs = 800; assert(!w.update(s, f));
  s.tMs = 925; assert(w.update(s, f));
  s.tMs = 0; assert(!w.update(s, f));
  s.tMs = 125; assert(w.update(s, f));
  assert(!w.update(s, f)); // repeated sample

  Stabilizer st;
  Prediction edge{Class::EDGE, .91f};
  assert(!st.update(edge)); assert(!st.update(edge));
  assert(st.stable.cls == Class::UNKNOWN);
  assert(st.update(edge) && st.stable.cls == Class::EDGE);
  assert(!st.update({Class::SAFE_FLOOR, .8f}) && st.stable.cls == Class::EDGE);
  assert(!st.update(edge)); // interrupts safe candidate
  assert(!st.update({Class::SAFE_FLOOR, .8f}));
  assert(!st.update({Class::SAFE_FLOOR, .9f}));
  assert(st.update({Class::SAFE_FLOOR, .9f}) && st.stable.cls == Class::SAFE_FLOOR);
  assert(st.update({Class::EDGE, NAN}) && st.stable.cls == Class::UNKNOWN);
  assert(!validPrediction({Class::EDGE, 1.01f}));
  assert(!validPrediction({Class::EDGE, -0.01f}));

  Sos sos;
  assert(!sos.update(true, 0)); assert(!sos.update(true, 40));
  assert(!sos.update(true, 3039)); assert(sos.update(true, 3040));
  assert(sos.latched && !sos.update(true, 6040));
  assert(!sos.update(false, 6080)); assert(!sos.update(false, 6120));
  assert(!sos.update(true, 6200)); assert(!sos.update(true, 6240));
  assert(!sos.update(true, 9240) && sos.latched); // no duplicate or clear
  Sos released;
  released.update(true, 100); released.update(true, 140);
  assert(!released.update(false, 3139)); assert(!released.update(false, 3140));
  assert(!released.latched);
  Sos wrap;
  const uint32_t t = UINT32_MAX - 100;
  assert(!wrap.update(true, t)); assert(!wrap.update(true, t+40));
  assert(wrap.update(true, t+3040));

  assert(cueFor(Class::EDGE, 0, true).motor && cueFor(Class::EDGE, 0, true).buzzer);
  assert(cueFor(Class::EDGE, 150, true).motor && !cueFor(Class::EDGE, 150, true).buzzer);
  assert(!cueFor(Class::OBSTACLE, 300, true).motor);
  assert(!cueFor(Class::SAFE_FLOOR, 0, false).motor);
  assert(cueFor(Class::SAFE_FLOOR, 0, true).motor);
  assert(cueFor(Class::UNKNOWN, 500, true).motor);
  if (!MODEL_READY) assert(predictGround(f).cls == Class::UNKNOWN);
  std::cout << "PASS: feature continuity/precision, stabilization, invalid predictions, SOS, cue priority and model placeholder\n";
}
