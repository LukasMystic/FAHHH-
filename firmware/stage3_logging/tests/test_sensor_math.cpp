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
  uint8_t data[14]={};
  assert(!decodeImu(data,sample));
  data[4]=0x40; // +1g Z, stationary horizontal reference
  data[8]=0xff;data[9]=0x7d; // -131 = -1 degree/s
  assert(decodeImu(data,sample));
  assert(fabsf(sample.azG-1.0f)<0.001f);
  assert(fabsf(sample.gxDps+1.0f)<0.001f);
  assert(fabsf(sample.pitchDeg)<0.001f && fabsf(sample.rollDeg)<0.001f);
  std::cout<<"PASS: signed conversion, distance, invalid echo, IMU scale and tilt\n";
}
