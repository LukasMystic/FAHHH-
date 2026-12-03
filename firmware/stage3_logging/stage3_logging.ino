#include <Arduino.h>
#include <Wire.h>
#include "config.h"
#include "sensor_math.h"

using stage3::Sample;
bool imuReady = false;
uint32_t lastImuAttempt = 0;
uint32_t lastSampleAt = 0;

bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(BNO055_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

constexpr uint8_t REG_CHIP_ID = 0x00;
constexpr uint8_t REG_PAGE_ID = 0x07;
constexpr uint8_t REG_UNIT_SEL = 0x3B;
constexpr uint8_t REG_OPR_MODE = 0x3D;
constexpr uint8_t REG_PWR_MODE = 0x3E;
constexpr uint8_t CHIP_ID_BNO055 = 0xA0;
constexpr uint8_t MODE_CONFIG = 0x00;
constexpr uint8_t MODE_IMUPLUS = 0x08;

bool readRegisters(uint8_t reg, uint8_t* data, uint8_t length) {
  Wire.beginTransmission(BNO055_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(BNO055_ADDRESS, length) != length) {
    while (Wire.available()) Wire.read();
    return false;
  }
  for (uint8_t i = 0; i < length; ++i) {
    const int value = Wire.read();
    if (value < 0) return false;
    data[i] = uint8_t(value);
  }
  return true;
}

bool initBno055() {
  uint8_t id = 0;
  if (!writeRegister(REG_PAGE_ID, 0) ||
      !readRegisters(REG_CHIP_ID, &id, 1) || id != CHIP_ID_BNO055 ||
      !writeRegister(REG_OPR_MODE, MODE_CONFIG)) return false;
  delay(20);  // Datasheet: allow 19 ms to enter configuration mode.
  // Normal power; acceleration m/s², gyro deg/s, Euler degrees.
  if (!writeRegister(REG_PWR_MODE, 0) || !writeRegister(REG_UNIT_SEL, 0) ||
      !writeRegister(REG_OPR_MODE, MODE_IMUPLUS)) return false;
  delay(10);  // Datasheet: allow 7 ms to enter the operating mode.
  uint8_t mode = 0;
  return readRegisters(REG_OPR_MODE, &mode, 1) && mode == MODE_IMUPLUS;
}

bool readImu(Sample& sample, float& fusedPitchDeg, float& fusedRollDeg) {
  uint8_t mode = 0;
  uint8_t data[stage3::BNO055_DATA_SIZE];
  return readRegisters(REG_OPR_MODE, &mode, 1) && mode == MODE_IMUPLUS &&
         readRegisters(stage3::BNO055_DATA_START, data, sizeof(data)) &&
         stage3::decodeBno055(data, sample, fusedPitchDeg, fusedRollDeg);
}

float readDistance() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  return stage3::distanceFromEcho(pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US));
}

Sample readSample(uint32_t now, float& fusedPitchDeg, float& fusedRollDeg) {
  Sample sample = stage3::emptySample(now);
  sample.distanceCm = readDistance();
  sample.echoOk = isfinite(sample.distanceCm);
  if (!imuReady && uint32_t(now - lastImuAttempt) >= IMU_RETRY_MS) {
    lastImuAttempt = now;
    imuReady = initBno055();
    Serial.println(imuReady ? "# BNO055 IMUPLUS initialized" : "# BNO055 IMUPLUS initialization failed");
  }
  if (imuReady) {
    sample.valid = readImu(sample, fusedPitchDeg, fusedRollDeg);
    if (!sample.valid) fusedPitchDeg = fusedRollDeg = NAN;
    // Transient I2C failure: retry later without blocking the whole loop.
    if (!sample.valid) imuReady = false;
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
  Wire.begin(PIN_IMU_SDA, PIN_IMU_SCL, 100000);
  Wire.setTimeOut(I2C_TIMEOUT_MS);
  lastImuAttempt = millis();
  Serial.println("# SENTRA Stage 3 BNO055 IMUPLUS bench build; recording only");
  Serial.println("t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid");
  lastSampleAt = millis();
}

void loop() {
  const uint32_t now = millis();
  if (uint32_t(now - lastSampleAt) >= SAMPLE_PERIOD_MS) {
    // No catch-up burst after a delay. The actual timestamp records gaps.
    lastSampleAt = now;
    float fusedPitchDeg = NAN, fusedRollDeg = NAN;
    const Sample sample = readSample(now, fusedPitchDeg, fusedRollDeg);
    printSample(sample);
    if (isfinite(fusedPitchDeg) && isfinite(fusedRollDeg)) {
      Serial.printf("# FUSION t_ms=%lu bno_pitch_deg=%.4f bno_roll_deg=%.4f\n",
          static_cast<unsigned long>(sample.tMs), fusedPitchDeg, fusedRollDeg);
    }
  }
  delay(1);
}
