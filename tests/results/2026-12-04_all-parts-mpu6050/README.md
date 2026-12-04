# All parts together, with the MPU6050 (Stage 3): 4 Dec 2026

| | |
|---|---|
| **Date** | Fri 4 Dec 2026, about 11:40–11:47 WIB, at the academy |
| **Run by** | Stanley; Claude wrote the sketch and the checklist |
| **What** | The whole bench build from 3 Dec (`../2026-12-03_bench-wiring/`) plus the new IMU, running together in one sketch for the first time |
| **Sketch** | `tests/bench/all_parts_test/` (Stanley's test, not the team firmware) |
| **Wiring** | `tests/bench/WIRING.md` (the handover for Gebi) |

## Why the IMU changed

The borrowed BNO055 arrived **soldered into its owner's own board** (a Seeed XIAO ESP32-C3 on a perfboard, with a battery switch and antenna). It can't be used without soldering wires onto that board or reprogramming the XIAO, which isn't ours to change. We had no other IMU, so on 4 Dec we bought an **MPU6050 (GY-521) with header pins already soldered**, delivered the same morning: Shopee, shop 3ycell, variant *Soldered Pin*, Rp45.000 (Rp59.400 with shipping and fees). The borrowed board goes back to its owner as it came.

## MPU6050 wiring

Four female-female jumpers on the module's pins. **XDA, XCL, AD0 and INT stay empty** (AD0 unconnected = address 0x68).

| MPU6050 pin | Goes to |
|---|---|
| VCC | 3V3 rail + (the GY-521 has its own regulator, so 3.3 V or 5 V both work) |
| GND | − rail |
| SCL | the breadboard column of the OLED's SCL pin (yellow jumper to D22) |
| SDA | the breadboard column of the OLED's SDA pin (white jumper to D21) |

The OLED (0x3C) and the MPU6050 (0x68) share the same two I2C wires.

## Results

| Check | Result | Status |
|---|---|---|
| MPU6050 found on the I2C bus | `imu=MPU6050` on every line, pitch and roll printed | Pass |
| Pitch and roll follow the module | Change as it is moved and tilted (see log below, taken while the module was hanging from its wires); flat and still near 0, tilting changes them: **reported by Stanley**, numbers not saved | Pass (reported) |
| HC-SR04 | Follows a hand; `near=yes` and vibration pulses under 30 cm: **reported by Stanley**. In the log below it pointed at open space (`no-echo`, one reading at 331.1 cm) | Pass (reported) |
| Vibration, buzzer, SOS button | Start-up buzz and beep; button gives steady vibration + beep and `button DOWN` / `button UP`: **reported by Stanley** | Pass (reported) |
| Start-up lines (I2C list, `WHO_AM_I` value) | Not saved | `[TBD — copy from the next run]` |

Serial excerpt as pasted by Stanley (11:46):

```
t=28.7s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+48.3 roll=+74.9
t=29.3s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+59.5 roll=-149.2
t=29.8s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+21.2 roll=+78.7
t=30.3s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+46.1 roll=-155.4
t=30.8s dist=331.1cm near=no btn=UP imu=MPU6050 pitch=+25.6 roll=+171.2
t=31.3s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+26.1 roll=+138.0
t=31.9s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+18.4 roll=+148.4
t=32.4s dist=no-echo near=no btn=UP imu=MPU6050 pitch=+21.4 roll=+152.6
```

Roll runs from −180 to +180; values near ±150–180 mean the module was close to upside down. The pitch and roll in this sketch come from the accelerometer only, so they jump when the module is shaken. The team firmware should combine accelerometer and gyro (for example a complementary filter) for steadier angles.

## For the team

- **Buzzer (C2):** William agreed on PR #23 (4 Dec): about **3.5 kHz** as the starting tone, with a distinct pulse pattern per alert.
- **William:** the IMU is now an **MPU6050 at 0x68**, not the BNO055. PR #22's BNO055 code doesn't apply; the earlier MPU6050 reader (register 0x3B, as in `stage3-sensor-logging`) comes back, plus pitch/roll worked out on the ESP32. Pins don't change.
- **Gebi:** the full wiring, checks and mounting notes are in `tests/bench/WIRING.md`. The MPU6050 must be fixed flat and firmly in the box, the same way for recording and for the demo.

## Not covered yet

The HC-SR04's Echo-high voltage (Echo goes straight to GPIO 27 with no divider: **provisional, pending Gebi's C1 check**, see `tests/bench/WIRING.md`); team firmware on this wiring; the MPU6050 mounted on the cane; battery power; the ESP32-CAM link over UART.
