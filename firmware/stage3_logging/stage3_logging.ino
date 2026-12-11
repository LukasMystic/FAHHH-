#include <Arduino.h>
#include <Wire.h>
#include "config.h"
#include "sensor_math.h"

using stage3::Sample;
bool mpuReady = false;
uint32_t lastMpuAttempt = 0;
uint32_t lastSampleAt = 0;

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool initMpu() {
  // Wake MPU6050; configure ±2 g and ±250 degrees/s.
  return writeRegister(0x6B, 0x00) &&
         writeRegister(0x1B, 0x00) &&
         writeRegister(0x1C, 0x00);
}

bool readImu(Sample& sample) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(uint8_t(0x3B));
  if (Wire.endTransmission(false) != 0) return false;
  uint8_t data[14];
  if (Wire.requestFrom(MPU_ADDRESS, uint8_t(sizeof(data))) != sizeof(data)) {
    while (Wire.available()) Wire.read();
    return false;
  }
  for (size_t i = 0; i < sizeof(data); ++i) {
    const int value = Wire.read();
    if (value < 0) return false;
    data[i] = uint8_t(value);
  }
  return stage3::decodeImu(data, sample);
}

float readDistance() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  return stage3::distanceFromEcho(pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US));
}

Sample readSample(uint32_t now) {
  Sample sample = stage3::emptySample(now);
  sample.distanceCm = readDistance();
  sample.echoOk = isfinite(sample.distanceCm);
  if (!mpuReady && uint32_t(now - lastMpuAttempt) >= MPU_RETRY_MS) {
    lastMpuAttempt = now;
    mpuReady = initMpu();
    Serial.println(mpuReady ? "# MPU initialized" : "# MPU initialization failed");
  }
  if (mpuReady) {
    sample.valid = readImu(sample);
    // Transient I2C failure: retry later without blocking the whole loop.
    if (!sample.valid) mpuReady = false;
  }
  return sample;
}

void printSample(const Sample& s) {
  Serial.printf("%lu,%.4f,%.4f,%.4f,%.5f,%.5f,%.5f,%.4f,%.4f,%.4f,%d,%d\n",
      static_cast<unsigned long>(s.tMs), s.distanceCm, s.pitchDeg, s.rollDeg,
      s.axG, s.ayG, s.azG, s.gxDps, s.gyDps, s.gzDps, s.echoOk ? 1 : 0, s.valid ? 1 : 0);
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  digitalWrite(PIN_TRIG, LOW);
  Wire.begin(PIN_MPU_SDA, PIN_MPU_SCL);
  Wire.setTimeOut(I2C_TIMEOUT_MS);
  lastMpuAttempt = millis();
  mpuReady = initMpu();
  Serial.println("# SENTRA Stage 3: recording only; no classification or alerts");
  Serial.println("t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid");
  lastSampleAt = millis();
}

void loop() {
  const uint32_t now = millis();
  if (uint32_t(now - lastSampleAt) >= SAMPLE_PERIOD_MS) {
    // No catch-up burst after a delay. The actual timestamp records gaps.
    lastSampleAt = now;
    printSample(readSample(now));
  }
  delay(1);
}
