# Bench wiring and part tests (Stage 3): 3 Dec 2026

> **Update 4 Dec:** the IMU is now an **MPU6050 (GY-521) at 0x68**, not the BNO055 (it came soldered into its owner's board). Current wiring: `tests/bench/WIRING.md`; test with everything together: `../2026-12-04_all-parts-mpu6050/`.

| | |
|---|---|
| **Date** | Thu 3 Dec 2026, 19:10–22:00 WIB |
| **Run by** | Stanley, wiring by hand on his desk; Claude guided the steps from photos and wrote the test sketches |
| **What** | Every Stage 3 part except the IMU (the borrowed BNO055 arrives Fri 4 Dec), wired to the real ESP32 on Gebi's half-size breadboard, outside the cane |
| **Sketches** | `tests/bench/` (`oled_i2c_test`, `hcsr04_test`, `outputs_test`): Stanley's tests, not the team firmware |
| **Evidence** | Serial output quoted below; photos in this folder (`bench-01` … `bench-06`). More photos (IMG_1015–IMG_1059) are on Stanley's phone |

## As-built wiring

The ESP32 is **not** on the breadboard: a 30-pin board covers all but one row of holes. It sits beside it and connects with female-female jumpers onto header pins pushed into the breadboard. Pins follow William's proposal in PR #17; **C1 is Gebi's and still needs her approval.**

| Part | Part pin → | ESP32 pin or rail |
|---|---|---|
| Rails | a–e side rail: **+ = 3V3** (brown), **− = GND** (black) · f–j side rail: **+ = 5V** (red, from VIN), **− = GND** (orange) | 3V3, VIN, both GND pins (joined inside the ESP32) |
| OLED SSD1306 0.96" (I2C 0x3C) | VCC, GND, SDA (white), SCL (yellow) | 3V3 rail, −, **D21**, **D22** |
| HC-SR04 (Gebi's, multi-mode board in GPIO mode) | Vcc (orange), Gnd (grey), Trig (white), Echo (purple) | **3V3** rail, −, **D26**, **D27**. VCC on the 3.3 V rail. Direct Echo to GPIO 27 (no voltage divider) was used on the bench and remains **provisional until Gebi checks the exact module for C1**: the Echo-high voltage was not measured |
| Vibration module (IN / VCC / GND, on-board MOSFET) | IN (brown), VCC (white), GND (yellow) | **TX2 = GPIO 17**, **5V** rail, − |
| Passive buzzer (12 mm, green board underneath) | + leg → **1 kΩ** → D14 (red); other leg → − | **D14** |
| SOS button (12 mm push button across the centre gap, legs e15, e17, h15, h17) | column 15 → D13; diagonally opposite column 17 → − | **D13** (internal pull-up, pressed = LOW) |
| BNO055 (Fri 4 Dec) | VIN, GND, SDA, SCL | 3V3 rail, −, D21, D22 (same I2C bus as the OLED) |

## Results

| Time | Check | Result | Status |
|---|---|---|---|
| ~20:00 | Power only (3V3 and 5V rails, ESP32 on USB) | Power LED on; after 10 s nothing warm, no smell | Pass |
| 20:28 | OLED (`oled_i2c_test`) | `found device at 0x3C`, `Done: 1 device(s)`; OLED shows *SENTRA / OK / I2C test 1*. Photo `bench-01` | Pass |
| 20:43 | HC-SR04 on 3V3 (`hcsr04_test`) | Serial: `56.8 cm`, `61.9 cm`, `119.5 cm`, `56.9 cm`, `no echo` (hand and room). Checked against a ruler up to 30 cm: consistent (no 50 cm ruler; longer distances not checked against a reference). Photo `bench-02` | Pass |
| 20:58 | Vibration module, VCC on 3V3 (`outputs_test`) | 0.5 s start-up pulse felt | Pass |
| 21:00 | Vibration module, VCC moved to 5V | Clearly stronger: **keep it on 5V**. Photo `bench-03` | Pass |
| 21:12 | Buzzer with the first resistor | Audible but faint at every pitch. The resistor was **10 kΩ** (brown-black-black-red-brown) | Fixed |
| 21:26–21:32 | Buzzer with **1 kΩ** (brown-black-black-brown-brown), sweep 600–4000 Hz | Clearly audible; **3500 and 4000 Hz are the clearest**. Photo `bench-04` | Pass |
| 21:59 | SOS button | `button DOWN` while held (vibration + beep), `button UP` on release. Photo `bench-05`. Overview: `bench-06` | Pass |

## Problems found on the way (and fixed)

- **5V into the − rail, caught before power-on:** the VIN wire was first in the 5V rail's − row (the outer row on that side). Moved to the + row before the USB went in.
- **OLED covering its own holes:** with the module lying over the board, holes f–i of its pin columns were under it, leaving nowhere to plug the wires. Turned 180° so it hangs over the rail.
- **Buzzer resistor 10 kΩ instead of 100–220 Ω:** nearly silent. 1 kΩ works; the kit had no 100 or 220 Ω, and two or three 1 kΩ side by side would give about 500 or 330 Ω if more volume is needed.
- **Button did nothing:** the ground wire was in column 18 instead of 17 (the diagonal leg). Moved; works.

## For the team

- **William (C2 alert patterns):** beep at about **3.5–4 kHz** (the current bench code uses 1200 Hz, which is quiet on this buzzer), and tell classes apart by **pulse pattern**, not only pitch. The buzzer is passive: `tone()` is right.
- **Loudness:** fine on the desk and for the video, probably too quiet next to a train. Vibration is the main alert in noise. A louder buzzer needs a transistor (S8050, 2N2222 or BC547; **the kit has none**) switching it from 5V. Team decision.
- **Gebi (C1, mounting):** the pin map above is what works on the real board. The breadboard fits the X4 box; the ESP32 needs its own spot in the box (to be fixed with tape, hot glue or a cable tie through its corner holes).

## Not covered yet

The BNO055 (Fri 4 Dec), the team firmware on this wiring (PRs #18/#19/#22, after D3), the HC-SR04 against a reference beyond 30 cm, mounting on the cane, battery power.
