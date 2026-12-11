#include <Arduino.h>
#include <Wire.h>
#include "config.h"
#include "sensor_math.h"
#if ENABLE_BENCH_INFERENCE
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "inference_core.h"
#include "model_generated.h"
#endif
#if ENABLE_F5_BENCH_RECEIVER
#include <SentraF5Receiver.h>
#endif

using stage3::Sample;
bool mpuReady = false;
uint32_t lastMpuAttempt = 0;
uint32_t lastSampleAt = 0;
struct TimingStats {
  uint32_t windowStartMs = 0, lastSampleMs = 0;
  uint32_t sampleCount = 0, sampleGapMaxMs = 0;
  uint32_t readMaxUs = 0, inferMaxUs = 0, oledMaxUs = 0, loopMaxUs = 0;
  bool hasSample = false;
  void sampleStarted(uint32_t now) {
    if (hasSample) {
      const uint32_t gap = now - lastSampleMs;
      if (gap > sampleGapMaxMs) sampleGapMaxMs = gap;
    }
    lastSampleMs = now;
    hasSample = true;
    ++sampleCount;
  }
  void report(uint32_t now) {
    const uint32_t elapsed = now - windowStartMs;
    if (elapsed < 5000) return;
    const float rate = elapsed ? 1000.0f * sampleCount / elapsed : 0.0f;
    Serial.printf("# TIMING window_ms=%lu samples=%lu rate_hz=%.3f gap_max_ms=%lu read_max_us=%lu infer_max_us=%lu oled_max_us=%lu loop_max_us=%lu\n",
        (unsigned long)elapsed, (unsigned long)sampleCount, rate,
        (unsigned long)sampleGapMaxMs, (unsigned long)readMaxUs, (unsigned long)inferMaxUs,
        (unsigned long)oledMaxUs, (unsigned long)loopMaxUs);
    windowStartMs = now;
    sampleCount = sampleGapMaxMs = readMaxUs = inferMaxUs = oledMaxUs = loopMaxUs = 0;
  }
} timing;
#if ENABLE_BENCH_INFERENCE
stage3::FeatureWindow featureWindow;
stage3::Stabilizer stabilizer;
stage3::Sos sos;
stage3::SosConfirmation sosConfirmation;
stage3::Class previousCue = stage3::Class::UNKNOWN;
stage3::Prediction rawPrediction = stage3::unknown();
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledReady = false;
bool motorOn = false, buzzerOn = false;
uint32_t cueSince = 0, lastDisplay = 0;
#endif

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

#if ENABLE_BENCH_INFERENCE
bool updateInference(const Sample& sample) {
  stage3::Features features{};
  rawPrediction = featureWindow.update(sample, features) ?
      stage3::predictGround(features) : stage3::unknown();
  return stabilizer.update(rawPrediction, millis());
}

void applyCue(stage3::Cue cue) {
  // Provisional active-high driver / passive buzzer; confirm physical modules.
  if (cue.motor != motorOn) {
    digitalWrite(PIN_MOTOR, cue.motor ? HIGH : LOW);
    motorOn = cue.motor;
  }
  if (cue.buzzer != buzzerOn) {
    if (cue.buzzer) tone(PIN_BUZZER, BUZZER_HZ);
    else noTone(PIN_BUZZER);
    buzzerOn = cue.buzzer;
  }
}

void serviceBench(uint32_t now) {
  if (sos.update(digitalRead(PIN_SOS) == LOW, now)) {
    sosConfirmation.request();
    Serial.println("# HELP_REQUEST local latch; no remote transmission");
  }
  const stage3::Class cueClass = stabilizer.cueClass(now);
  if (cueClass != previousCue) {
    previousCue = cueClass;
    cueSince = now;
  }
  const bool confirmingSos = sosConfirmation.update(now, stage3::hazard(cueClass), SOS_CONFIRM_MS);
  applyCue(stage3::cueFor(cueClass, now - cueSince, confirmingSos));
  if (oledReady && uint32_t(now - lastDisplay) >= DISPLAY_PERIOD_MS) {
    lastDisplay = now;
    oled.clearDisplay();
    oled.setCursor(0, 0);
    oled.println("SENTRA BENCH ONLY");
    oled.println("F1 V2 CANDIDATE");
    oled.println(stage3::className(stabilizer.stable.cls));
    if (cueClass != stabilizer.stable.cls) oled.println("LAST HAZARD CUE");
    if (sos.latched) oled.println("SOS LATCHED");
#if ENABLE_F5_BENCH_RECEIVER
    oled.print("F5 ");
    oled.println(sentra_f5::Receiver::instance().displayClass(now));
#endif
    const uint32_t displayStart = micros();
    oled.display();
    const uint32_t displayUs = micros() - displayStart;
    if (displayUs > timing.oledMaxUs) timing.oledMaxUs = displayUs;
  }
}
#endif

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  digitalWrite(PIN_TRIG, LOW);
  Wire.begin(PIN_MPU_SDA, PIN_MPU_SCL);
  Wire.setTimeOut(I2C_TIMEOUT_MS);
  lastMpuAttempt = millis();
  mpuReady = initMpu();
#if ENABLE_BENCH_INFERENCE
  Serial.println("# SENTRA Stage 3: optional bench inference; CSV recording active");
#else
  Serial.println("# SENTRA Stage 3: recording only; no classification or alerts");
#endif
  Serial.println("t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid");
#if ENABLE_BENCH_INFERENCE
  pinMode(PIN_SOS, INPUT_PULLUP);
  pinMode(PIN_MOTOR, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_MOTOR, LOW);
  digitalWrite(PIN_BUZZER, LOW);
  oledReady = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS, false, false);
  if (oledReady) {
    oled.setTextColor(SSD1306_WHITE);
    oled.setTextSize(1);
  }
  cueSince = millis();
  Serial.println("# BENCH model=F1_V2; never use as a mobility aid");
#endif
#if ENABLE_F5_BENCH_RECEIVER
  sentra_f5::Receiver::instance().begin("# ");
#endif
  lastSampleAt = millis();
  timing.windowStartMs = lastSampleAt;
}

void loop() {
  const uint32_t loopStart = micros();
  const uint32_t now = millis();
  if (uint32_t(now - lastSampleAt) >= SAMPLE_PERIOD_MS) {
    // No catch-up burst after a delay. The actual timestamp records gaps.
    lastSampleAt = now;
    timing.sampleStarted(now);
    const uint32_t readStart = micros();
    const Sample sample = readSample(now);
    const uint32_t readUs = micros() - readStart;
    if (readUs > timing.readMaxUs) timing.readMaxUs = readUs;
#if ENABLE_BENCH_INFERENCE
    const bool wasUnavailable = rawPrediction.cls == stage3::Class::UNKNOWN;
    const uint32_t inferStart = micros();
    const bool changed = updateInference(sample);
    const uint32_t inferUs = micros() - inferStart;
    if (inferUs > timing.inferMaxUs) timing.inferMaxUs = inferUs;
    const uint32_t cueServiceAt = millis();
    serviceBench(cueServiceAt);
    if (wasUnavailable && rawPrediction.cls != stage3::Class::UNKNOWN) {
      Serial.printf("# INFERENCE_READY sample_ms=%lu at_ms=%lu\n",
          (unsigned long)sample.tMs, (unsigned long)cueServiceAt);
    }
    if (changed) {
      Serial.printf("# CLASS_CHANGED sample_ms=%lu at_ms=%lu stable=%s confidence=%.4f raw=%s\n",
          (unsigned long)sample.tMs, (unsigned long)cueServiceAt,
          stage3::className(stabilizer.stable.cls), stabilizer.stable.confidence,
          stage3::className(rawPrediction.cls));
    }
#endif
    printSample(sample);
  }
#if ENABLE_BENCH_INFERENCE
  else {
    serviceBench(now);
  }
#endif
#if ENABLE_F5_BENCH_RECEIVER
  sentra_f5::Receiver::instance().poll();
#endif
  delay(1);
  const uint32_t loopUs = micros() - loopStart;
  if (loopUs > timing.loopMaxUs) timing.loopMaxUs = loopUs;
  timing.report(millis());
}
