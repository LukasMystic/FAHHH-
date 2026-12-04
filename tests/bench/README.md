# Bench wiring tests (Stage 3)

Short Arduino sketches that check each part of the real build on its own, before the team firmware (`firmware/stage3_logging/`, PRs #18, #19, #22) runs on it. They are **Stanley's tests, not the team firmware**: no model, no MQTT, nothing here is used on the cane.

Board: ESP32 Dev Module. Serial Monitor at 115200. Libraries: Adafruit SSD1306 and Adafruit GFX (all except `outputs_test` use them).

| Sketch | Checks | Pass when |
|---|---|---|
| `oled_i2c_test/` | I2C bus (SDA 21, SCL 22) and the OLED | Serial: `found device at 0x3C`; OLED: *SENTRA OK*. Rescans every 5 s, so a loose wire shows as the device disappearing. The BNO055 should also appear (0x28 or 0x29) once it is wired |
| `hcsr04_test/` | HC-SR04 on Trig D26 / Echo D27, powered from 3V3 | Distance in cm on Serial and the OLED about 4 times a second; `no echo` when nothing is within ~4 m |
| `outputs_test/` | Vibration module (GPIO 17), passive buzzer (D14), SOS button (D13) | Start-up: 0.5 s vibration, then a beep sweep 600–4000 Hz with each frequency on Serial; holding the button vibrates and beeps and prints `button DOWN` / `button UP` |
| `all_parts_test/` | Everything at once, plus the IMU when one is plugged in (MPU6050 at 0x68 or BNO055 at 0x28/0x29, found automatically) | Start-up: I2C list, 0.3 s vibration, 3.5 kHz beep. Then live distance, button and IMU pitch/roll on Serial (every 0.5 s) and the OLED. Object closer than 30 cm: vibration pulses. Button held: steady vibration + beep. I2C rescanned every 5 s |

Wiring (handover for Gebi): `WIRING.md`. Results: `tests/results/2026-12-03_bench-wiring/` (each part alone) and `tests/results/2026-12-04_all-parts-mpu6050/` (everything together, with the MPU6050). The pins are William's proposal (PR #17); C1 is Gebi's and still to be approved.
