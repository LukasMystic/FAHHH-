# Bench wiring tests (Stage 3)

Short Arduino sketches that check each part of the real build on its own, before the team firmware (`firmware/stage3_logging/`, PRs #18, #19, #22) runs on it. They are **Stanley's tests, not the team firmware**: no model, no MQTT, nothing here is used on the cane.

Board: ESP32 Dev Module. Serial Monitor at 115200. Libraries: Adafruit SSD1306 and Adafruit GFX (only `oled_i2c_test` and `hcsr04_test` use them).

| Sketch | Checks | Pass when |
|---|---|---|
| `oled_i2c_test/` | I2C bus (SDA 21, SCL 22) and the OLED | Serial: `found device at 0x3C`; OLED: *SENTRA OK*. Rescans every 5 s, so a loose wire shows as the device disappearing. The BNO055 should also appear (0x28 or 0x29) once it is wired |
| `hcsr04_test/` | HC-SR04 on Trig D26 / Echo D27, powered from 3V3 | Distance in cm on Serial and the OLED about 4 times a second; `no echo` when nothing is within ~4 m |
| `outputs_test/` | Vibration module (GPIO 17), passive buzzer (D14), SOS button (D13) | Start-up: 0.5 s vibration, then a beep sweep 600–4000 Hz with each frequency on Serial; holding the button vibrates and beeps and prints `button DOWN` / `button UP` |

Wiring and results: `tests/results/2026-12-03_bench-wiring/README.md`. The pins are William's proposal (PR #17); C1 is Gebi's and still to be approved.
