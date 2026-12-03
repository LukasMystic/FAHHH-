// SENTRA wiring test 1: I2C scan + OLED (bench only, not team firmware).
// Wiring: OLED VCC -> 3V3, GND -> GND, SDA -> D21, SCL -> D22.
// Needs libraries: Adafruit SSD1306 + Adafruit GFX. Serial Monitor at 115200.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

Adafruit_SSD1306 oled(128, 64, &Wire, -1);

void scanI2C() {
  Serial.println("Scanning I2C (SDA 21, SCL 22)...");
  int found = 0;
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  found device at 0x%02X\n", addr);
      found++;
    }
  }
  Serial.printf("Done: %d device(s). Expected: 0x3C (OLED).\n", found);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Wire.begin(21, 22);
  scanI2C();
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED init FAILED at 0x3C");
    return;
  }
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.setTextSize(2);
  oled.setCursor(0, 0);
  oled.println("SENTRA");
  oled.println("OK");
  oled.setTextSize(1);
  oled.println();
  oled.println("I2C test 1");
  oled.display();
  Serial.println("OLED OK: text written");
}

void loop() {
  delay(5000);
  scanI2C();  // repeats so a loose wire shows up as the device disappearing
}
