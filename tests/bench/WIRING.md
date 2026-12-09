# SENTRA bench wiring: handover for Gebi (4 Dec 2026)

This is how the cane electronics are wired **right now**, tested on the real ESP32 on 3 and 4 Dec (`tests/results/2026-12-03_bench-wiring/`, `tests/results/2026-12-04_all-parts-mpu6050/`). Everything works on the breadboard. It's what you'll move into the box and solder.

> **The pin map is William's proposal (PR #17). C1 is yours, Gebi:** if you change a pin, tell William, because the firmware has to match.

## The boards

- **ESP32 DevKit (30 pins)** sits **beside** the breadboard, not on it (it's too wide). Female-female jumpers go onto its pins. Pin names below are the ones **printed on the board** (D21, TX2, 3V3 …).
- **Half-size breadboard (Gebi's)**, rows a–e and f–j, columns 1–30, a power rail along each long side.
- Jumpers are female-female; a header pin pushed into one end makes a male end for the breadboard.

## Power rails

| Rail | + | − | Fed from |
|---|---|---|---|
| a–e side | **3.3 V** | GND | ESP32 **3V3** and **GND** |
| f–j side | **5 V** | GND | ESP32 **VIN** (5 V from USB) and the other **GND** |

> ⚠️ The 5 V wire (from VIN) must be in the **+** row. On 3 Dec it was first in the − row and caught before power-on: 5 V into GND shorts the USB supply.

## Every connection

| Part | Part pin | Goes to | Notes |
|---|---|---|---|
| **OLED** SSD1306 0.96", I2C **0x3C** | VCC | 3.3 V rail + | |
| | GND | − | |
| | SDA | **D21** | white jumper |
| | SCL | **D22** | yellow jumper |
| **MPU6050** GY-521, I2C **0x68** | VCC | 3.3 V rail + | 5 V also OK (it has its own regulator) |
| | GND | − | |
| | SDA | OLED's SDA column → **D21** | shares the I2C wires with the OLED |
| | SCL | OLED's SCL column → **D22** | |
| | XDA, XCL, AD0, INT | **nothing** | AD0 empty = address 0x68 |
| **HC-SR04** (Gebi's, multi-mode board in GPIO mode) | Vcc | **3.3 V** rail + | Echo goes to GPIO 27 with **no voltage divider**: see the note under this table. Don't move Vcc to 5 V without adding a divider on Echo |
| | Gnd | − | |
| | Trig | **D26** | |
| | Echo | **D27** | |
| **Vibration module** (IN / VCC / GND) | IN | **TX2** (= GPIO 17) | |
| | VCC | **5 V** rail + | clearly stronger than on 3.3 V |
| | GND | − | |
| **Passive buzzer** (green board underneath) | + leg | **1 kΩ** resistor → **D14** | 10 kΩ was almost silent. 1 kΩ = brown-black-black-**brown**-brown |
| | − leg | − | |
| **SOS button** (12 mm, 4 legs) | one leg | **D13** | pressed = LOW (internal pull-up) |
| | the **diagonally opposite** leg | − | on 3 Dec the GND wire was one column off and the button did nothing |
| **ESP32-CAM** (camera model) | 5V, GND, 2 × UART | ESP32 5 V, GND, UART pins `[TBD: C1]` | not wired yet; tested on its own (2 and 4 Dec) |

Two I2C devices on one pair of wires is normal: the ESP32 talks to each by its address.

> ⚠️ **HC-SR04 Echo → GPIO 27 direct: provisional, pending Gebi's C1 check.** 3.3 V is the ESP32's nominal logic level. The module runs on the 3.3 V rail, but its Echo-high voltage has **not been measured**. To settle it: measure Echo while it's high (an oscilloscope, or a multimeter with peak hold) with the module on 3.3 V, and check the measured pulse against the input-voltage limits for this exact ESP32 board ([Espressif hardware FAQ](https://docs.espressif.com/projects/esp-faq/en/latest/esp-faq-en-master.pdf#page=268)). If it's outside them, add a divider on Echo before using it again.
>
> Also before the C1 sign-off (Gebi): the vibration module's exact type, input polarity and power needs (it was clearly stronger on 5 V).

> **Buzzer (C2, agreed with William on PR #23):** about **3.5 kHz** as the starting tone, with a distinct pulse pattern per alert.

## Check before power-on

1. 5 V (VIN) wire in the **+** row of the 5 V rail; 3V3 wire in the **+** row of the 3.3 V rail.
2. No bare wire or resistor leg touching another.
3. Plug in the USB: power LED on, nothing gets warm, no smell in the first 10 s.

## Test after any change (2 minutes)

Upload `tests/bench/all_parts_test/` (board *ESP32 Dev Module*, Serial Monitor 115200):

| You do | You should see |
|---|---|
| Power on | Serial: `0x3C(OLED) 0x68(MPU6050?)`, `[OLED] ok`, `[IMU] MPU6050-type at 0x68`; a short buzz and one beep |
| Lay the MPU6050 flat, then tilt it | pitch and roll near 0, then changing up to about ±90 |
| Hand in front of the HC-SR04 | distance follows the hand; under 30 cm: `near=yes`, motor pulses |
| Hold the SOS button | steady vibration + beep, `button DOWN` / `button UP` |

If 0x68 or 0x3C is missing: SDA and SCL swapped, or a loose I2C wire. The sketch rescans every 5 s, so a wire that comes loose shows up as a device disappearing.

## Mounting notes

- **MPU6050:** fixed **flat and rigid** in the box (screw, hot glue or foam tape, not hanging on its wires). Its angle relative to the cane must be the **same for recording (Sat 5 Dec) and the demo**, because the model learns from its readings. Note which way its X arrow points (along the cane or across).
- **HC-SR04:** on its bracket at the final angle before recording; it mustn't move afterwards either.
- **Vibration module:** where the hand feels it, near the grip.
- **Buzzer:** not covered, or it gets even quieter. It's audible on a desk, probably too quiet next to a train; a transistor would make it louder (not in the kit, team decision).
- **SOS button:** where the thumb finds it without looking.
- **ESP32:** USB port reachable for the power bank and for uploading; nothing across a cane joint.
- **Soldering:** keep the I2C sharing (OLED and MPU6050 both on D21/D22) and the 1 kΩ on the buzzer.
