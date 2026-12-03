#include "../sensor_math.h"
#include <cassert>
#include <iostream>
using namespace stage3;

int main() {
  assert(decodeWord(0x40,0x00)==16384);
  assert(decodeWord(0xff,0xff)==-1);
  assert(decodeWord(0x80,0x00)==-32768);
  assert(isnan(distanceFromEcho(0)));
  assert(isnan(distanceFromEcho(25000)));
  assert(fabsf(distanceFromEcho(1000)-17.15f)<0.01f);
  Sample sample=emptySample(125);
  assert(sample.tMs==125 && !sample.echoOk && !sample.valid && isnan(sample.distanceCm));
  uint8_t data[BNO055_DATA_SIZE] = {};
  float fusedPitch = NAN, fusedRoll = NAN;
  assert(!decodeBno055(data, sample, fusedPitch, fusedRoll));
  data[4] = 0xd5; data[5] = 0x03;  // +981 LSB on Z (approximately +1 g).
  data[12] = 0xf0; data[13] = 0xff;  // -16 LSB on gyro X (-1 deg/s).
  data[20] = 0xa0; data[21] = 0xff;  // Fused roll -6°.
  data[22] = 0x80; data[23] = 0x00;  // Fused pitch +8°.
  assert(decodeBno055(data, sample, fusedPitch, fusedRoll));
  assert(fabsf(sample.azG - 1.0f) < 0.001f);
  assert(fabsf(sample.gxDps + 1.0f) < 0.001f);
  assert(fabsf(sample.pitchDeg) < 0.001f && fabsf(sample.rollDeg) < 0.001f);
  assert(fusedPitch == 8.0f && fusedRoll == -6.0f);
  data[0] = 0x2b; data[1] = 0xfc;  // -981 LSB on X, with +981 on Z.
  assert(decodeBno055(data, sample, fusedPitch, fusedRoll));
  assert(fabsf(sample.pitchDeg - 45.0f) < 0.001f);
  std::cout << "PASS: echo, signed BNO055 units, tilt and separate fused angles\n";
}
