// SENTRA Stage 3: all-parts bench test (Stanley). NOT the team firmware.
// Runs every wired part at once: I2C bus + OLED, HC-SR04, vibration module,
// passive buzzer, SOS button, and the IMU (MPU6050 or BNO055) when one is plugged in.
// Board: ESP32 Dev Module. Serial Monitor 115200.
// Libraries: Adafruit SSD1306, Adafruit GFX. Pins: William's C1 proposal (PR #17).

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <math.h>

const int PIN_SDA = 21, PIN_SCL = 22;
const int PIN_TRIG = 26, PIN_ECHO = 27;
const int PIN_MOTOR = 17, PIN_BUZZER = 14, PIN_SOS = 13;
const int BEEP_HZ = 3500;     // clearest on this buzzer (bench test, 3 Dec)
const float NEAR_CM = 30.0;   // closer than this: vibration pulses

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledOk = false;

enum ImuType { IMU_NONE, IMU_MPU6050, IMU_BNO055 };
ImuType imu = IMU_NONE;
uint8_t imuAddr = 0;
float pitchDeg = NAN, rollDeg = NAN;

bool lastBtn = false;
float distCm = -1;
String i2cList = "";
unsigned long lastScan = 0, lastImu = 0, lastPrint = 0, lastDraw = 0;

bool i2cPresent(uint8_t a) {
  Wire.beginTransmission(a);
  return Wire.endTransmission() == 0;
}

bool writeReg(uint8_t a, uint8_t reg, uint8_t val) {
  Wire.beginTransmission(a);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

bool readRegs(uint8_t a, uint8_t reg, uint8_t *buf, int n) {
  Wire.beginTransmission(a);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)a, n) != n) return false;
  for (int i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

const char *i2cName(uint8_t a) {
  if (a == 0x3C || a == 0x3D) return "(OLED)";
  if (a == 0x28 || a == 0x29) return "(BNO055?)";
  if (a == 0x68 || a == 0x69) return "(MPU6050?)";
  return "";
}

// Scans the bus; prints the list at start-up and whenever it changes.
void scanI2C(bool alwaysPrint) {
  String list = "";
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    if (i2cPresent(a)) {
      char b[6];
      snprintf(b, sizeof b, "%02X ", a);
      list += b;
      n++;
    }
  }
  if (alwaysPrint || list != i2cList) {
    Serial.printf("[I2C] %d device(s):", n);
    int start = 0;
    while (start < (int)list.length()) {
      uint8_t a = (uint8_t)strtol(list.substring(start, start + 2).c_str(), nullptr, 16);
      Serial.printf(" 0x%02X%s", a, i2cName(a));
      start += 3;
    }
    Serial.println();
  }
  i2cList = list;
}

void detectImu() {
  uint8_t id = 0;
  const uint8_t bnoAddrs[] = {0x28, 0x29};
  for (uint8_t a : bnoAddrs) {
    if (i2cPresent(a) && readRegs(a, 0x00, &id, 1) && id == 0xA0) {
      writeReg(a, 0x3D, 0x00); delay(25);   // OPR_MODE = CONFIG
      writeReg(a, 0x3D, 0x08); delay(25);   // OPR_MODE = IMUPLUS (accel + gyro fusion)
      imu = IMU_BNO055; imuAddr = a;
      Serial.printf("[IMU] BNO055 at 0x%02X (chip id 0xA0), IMUPLUS mode\n", a);
      return;
    }
  }
  const uint8_t mpuAddrs[] = {0x68, 0x69};
  for (uint8_t a : mpuAddrs) {
    if (i2cPresent(a)) {
      readRegs(a, 0x75, &id, 1);            // WHO_AM_I: 0x68 on a genuine MPU6050, clones differ
      writeReg(a, 0x6B, 0x00); delay(10);   // PWR_MGMT_1 = 0: wake up
      imu = IMU_MPU6050; imuAddr = a;
      Serial.printf("[IMU] MPU6050-type at 0x%02X (WHO_AM_I 0x%02X)\n", a, id);
      return;
    }
  }
}

void imuLost() {
  Serial.printf("[IMU] lost at 0x%02X: check the wires\n", imuAddr);
  imu = IMU_NONE; imuAddr = 0; pitchDeg = rollDeg = NAN;
}

void readImu() {
  uint8_t b[6];
  if (imu == IMU_BNO055) {
    if (!readRegs(imuAddr, 0x1C, b, 4)) { imuLost(); return; }   // EUL_Roll, EUL_Pitch
    rollDeg  = (int16_t)(b[0] | (b[1] << 8)) / 16.0f;
    pitchDeg = (int16_t)(b[2] | (b[3] << 8)) / 16.0f;
  } else if (imu == IMU_MPU6050) {
    if (!readRegs(imuAddr, 0x3B, b, 6)) { imuLost(); return; }   // ACCEL_XOUT_H..ZOUT_L
    float ax = (int16_t)((b[0] << 8) | b[1]) / 16384.0f;
    float ay = (int16_t)((b[2] << 8) | b[3]) / 16384.0f;
    float az = (int16_t)((b[4] << 8) | b[5]) / 16384.0f;
    pitchDeg = atan2f(-ax, sqrtf(ay * ay + az * az)) * 180.0f / PI;   // tilt from the accelerometer only
    rollDeg  = atan2f(ay, az) * 180.0f / PI;
  }
}

float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000UL);
  return us == 0 ? -1.0f : us * 0.0343f / 2.0f;
}

const char *imuName() {
  return imu == IMU_BNO055 ? "BNO055" : imu == IMU_MPU6050 ? "MPU6050" : "none";
}

void drawOled(unsigned long now, bool btn, bool nearObj) {
  if (!oledOk) return;
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  oled.setCursor(0, 0);
  oled.printf("SENTRA all parts %lus\n", now / 1000);
  if (distCm > 0) oled.printf("Dist %6.1f cm %s\n", distCm, nearObj ? "NEAR" : "");
  else            oled.println("Dist  no echo");
  oled.printf("Btn  %s\n", btn ? "DOWN" : "UP");
  if (imu == IMU_NONE) oled.println("IMU  none");
  else oled.printf("IMU  %s 0x%02X\nP %+6.1f R %+6.1f\n", imuName(), imuAddr, pitchDeg, rollDeg);
  oled.printf("I2C  %s\n", i2cList.c_str());
  oled.display();
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n[BOOT] SENTRA all-parts bench test");

  pinMode(PIN_TRIG, OUTPUT); digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_MOTOR, OUTPUT); digitalWrite(PIN_MOTOR, LOW);
  pinMode(PIN_SOS, INPUT_PULLUP);

  Wire.begin(PIN_SDA, PIN_SCL);
  delay(700);   // a BNO055 needs ~650 ms after power-up before it answers
  scanI2C(true);

  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Serial.println(oledOk ? "[OLED] ok at 0x3C" : "[OLED] FAILED at 0x3C");

  detectImu();
  if (imu == IMU_NONE) Serial.println("[IMU] none found (fine until it is plugged in)");

  Serial.println("[OUT] vibration 0.3 s");
  digitalWrite(PIN_MOTOR, HIGH); delay(300); digitalWrite(PIN_MOTOR, LOW);
  delay(200);
  Serial.printf("[OUT] beep %d Hz 0.3 s\n", BEEP_HZ);
  tone(PIN_BUZZER, BEEP_HZ); delay(300); noTone(PIN_BUZZER);

  Serial.println("[READY] move a hand in front of the sensor, hold the button, tilt the IMU");
}

void loop() {
  unsigned long now = millis();

  bool btn = digitalRead(PIN_SOS) == LOW;
  if (btn != lastBtn) {
    Serial.printf("[BTN] button %s\n", btn ? "DOWN" : "UP");
    if (btn) tone(PIN_BUZZER, BEEP_HZ); else noTone(PIN_BUZZER);
    lastBtn = btn;
  }

  distCm = readDistanceCm();
  bool nearObj = distCm > 0 && distCm < NEAR_CM;

  // Button: steady vibration + beep. Object nearer than NEAR_CM: vibration pulses 4x per second.
  bool motorOn = btn || (nearObj && (now / 125) % 2 == 0);
  digitalWrite(PIN_MOTOR, motorOn ? HIGH : LOW);

  if (now - lastImu >= 100) { lastImu = now; readImu(); }

  if (now - lastScan >= 5000) {   // rescan: shows a loose I2C wire, picks up the IMU
    lastScan = now;
    scanI2C(false);
    if (imu == IMU_NONE) detectImu();
  }

  if (now - lastPrint >= 500) {
    lastPrint = now;
    char d[16];
    if (distCm > 0) snprintf(d, sizeof d, "%.1fcm", distCm); else snprintf(d, sizeof d, "no-echo");
    Serial.printf("t=%.1fs dist=%s near=%s btn=%s imu=%s", now / 1000.0f, d,
                  nearObj ? "yes" : "no", btn ? "DOWN" : "UP", imuName());
    if (imu != IMU_NONE) Serial.printf(" pitch=%+.1f roll=%+.1f", pitchDeg, rollDeg);
    Serial.println();
  }

  if (now - lastDraw >= 200) { lastDraw = now; drawOled(now, btn, nearObj); }

  delay(20);
}
