#include "../model_generated.h"
#include <cassert>
#include <iostream>
using namespace stage3;

int main() {
  FeatureWindow w;
  Features f{};
  Sample s{125, 20.123456f, -10, 5, 0, 0, 1, 0, 0, 0, true, true};
  assert(!w.update(s, f));
  s = Sample{250, NAN, -10, 5, 0, 0, 1, 0, 0, 0, false, true};
  for (int i = 1; i < F1_WIN; ++i, s.tMs += 125) {
    assert(w.update(s, f) == (i == F1_WIN - 1));
  }
  assert(f.values[0] == 1.0f / F1_WIN);
  assert(fabsf(f.values[1] - 20.1235f) < 1e-5f && f.values[1] == f.values[2]);
  assert(f.values[3] == -10 && f.values[4] == 0 && f.values[5] == 5);
  assert(w.update(s, f)); // stride one, oldest echo leaves the window
  assert(f.values[0] == 0 && f.values[1] == 400 && f.values[2] == 400);
  assert(validPrediction(predictGround(f)));

  // An IMU fault clears the full window, even when the echo survives.
  s.tMs += 125; s.echoOk = true; s.distanceCm = 50; s.valid = false;
  assert(!w.update(s, f));
  s.echoOk = false; s.distanceCm = NAN; s.valid = true;
  for (int i = 0; i < F1_WIN; ++i) {
    s.tMs += 125;
    assert(w.update(s, f) == (i == F1_WIN - 1));
  }
  s.tMs += 251; assert(!w.update(s, f));
  for (int i = 1; i < F1_WIN; ++i) {
    s.tMs += 125;
    assert(w.update(s, f) == (i == F1_WIN - 1));
  }
  assert(!w.update(s, f)); // repeated timestamp
  s.tMs = 0; assert(!w.update(s, f)); // timestamp restart/wrap
  s.tMs = 125; s.gzDps = NAN; assert(!w.update(s, f));

  Stabilizer st;
  Prediction edge{Class::EDGE, .91f};
  assert(!st.update(edge, 100)); assert(!st.update(edge, 100));
  assert(st.stable.cls == Class::UNKNOWN);
  assert(st.update(edge, 100) && st.stable.cls == Class::EDGE);
  assert(!st.update({Class::SAFE_FLOOR, .8f}, 125) && st.stable.cls == Class::EDGE);
  assert(!st.update(edge, 100)); // interrupts safe candidate
  assert(!st.update({Class::SAFE_FLOOR, .8f}, 125));
  assert(!st.update({Class::SAFE_FLOOR, .9f}, 250));
  assert(st.update({Class::SAFE_FLOOR, .9f}, 250) && st.stable.cls == Class::SAFE_FLOOR);
  assert(st.update({Class::EDGE, NAN}, 375) && st.stable.cls == Class::UNKNOWN);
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

  // Invalid prediction is still UNKNOWN, but the last hazard cue is briefly retained.
  Stabilizer held;
  held.update(edge, 0); held.update(edge, 125); held.update(edge, 250);
  assert(held.stable.cls == Class::EDGE);
  held.update(unknown(), 375);
  assert(held.stable.cls == Class::UNKNOWN && held.cueClass(375) == Class::EDGE);
  held.update(unknown(), 500);
  assert(held.cueClass(500) == Class::EDGE);
  assert(held.cueClass(749) == Class::EDGE);
  assert(held.cueClass(750) == Class::UNKNOWN); // bounded, not falsely live forever
  assert(cueFor(Class::UNKNOWN, 300, false).motor); // sustained distinct fault cue
  held.update(edge, 750); held.update(edge, 875); held.update(edge, 1000);
  assert(held.stable.cls == Class::EDGE && held.cueClass(1000) == Class::EDGE);
  held.update(unknown(), 1125);
  held.update({Class::SAFE_FLOOR, .9f}, 1250);
  held.update({Class::SAFE_FLOOR, .9f}, 1375);
  held.update({Class::SAFE_FLOOR, .9f}, 1500);
  assert(held.cueClass(1500) == Class::SAFE_FLOOR);

  SosConfirmation confirmation;
  confirmation.request();
  assert(!confirmation.update(0, true, 900));
  assert(!confirmation.update(2000, true, 900) && confirmation.pending);
  assert(confirmation.update(2100, false, 900));
  assert(confirmation.update(2500, false, 900));
  assert(!confirmation.update(2600, true, 900) && confirmation.pending);
  assert(confirmation.update(5000, false, 900));
  assert(confirmation.update(5899, false, 900));
  assert(!confirmation.update(5900, false, 900) && !confirmation.pending);

  std::cout << "PASS: F1 window/precision, faults, stabilization, SOS queue and hazard cue priority\n";
}
