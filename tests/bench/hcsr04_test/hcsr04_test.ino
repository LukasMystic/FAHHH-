// SENTRA wiring test 2: HC-SR04 distance on Serial and OLED (bench only, not team firmware).
// Wiring: HC-SR04 Vcc -> 3V3, Gnd -> GND, Trig -> D26, Echo -> D27. OLED as in test 1.
// Serial Monitor at 115200. "no echo" = nothing within ~4 m, or a wiring/power problem.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int PIN_TRIG = 26;
const int PIN_ECHO = 27;
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledOk = false;

float readCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000);  // 25 ms timeout, as in William's sketch
  if (us == 0) return -1;
  return us * 0.0343f / 2.0f;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  Wire.begin(21, 22);
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  if (oledOk) { oled.setTextColor(SSD1306_WHITE); }
  Serial.println("HC-SR04 test: Trig D26, Echo D27, powered from 3V3");
}

void loop() {
  float cm = readCm();
  if (cm < 0) Serial.println("no echo");
  else Serial.printf("%.1f cm\n", cm);
  if (oledOk) {
    oled.clearDisplay();
    oled.setTextSize(1); oled.setCursor(0, 0); oled.println("HC-SR04 test 2");
    oled.setTextSize(3); oled.setCursor(0, 24);
    if (cm < 0) oled.println("--"); else oled.printf("%.0fcm", cm);
    oled.display();
  }
  delay(250);
}
