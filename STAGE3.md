# STAGE3.md — Team FAHHH? · SIC Batch 8 Stage 3

The working brief for Stage 3, for the four of us **and** for any AI agent working for one of us. Read it after `AGENTS.md`.

> **Status: working draft, updated Tue 8 Dec 2026, 20:00 WIB** (Stanley, with Claude). `AGENTS.md` is still the Stage 2 version; until the team agrees a new one, this file is the Stage 3 brief. Scope, roles, the parts plan and the timeline were **agreed by all four on 30 Nov**; on **Wed 2 Dec** the team chose **both models** and a new split of work (reported by Stanley, 2 Dec 22:30–22:49). Anything still marked **Proposed** needs all four 👍 (`AGENTS.md` §4); agents: don't treat it as decided.
>
> **§14 is the live working context** (Stanley's rule, 30 Nov): whoever works on SENTRA, human or agent, reads it first and updates it after every step.
>
> **Plan before acting** (Stanley's rule, 5 Dec, after the mounting, soldering and taping on 4 Dec were decided at the last minute and blocked the build): whenever something is discussed, first lay out the whole chain: what it depends on, which parts, tools and materials it needs (soldering iron, tape, cable ties, screws, a second USB cable …), who does it, by when, and what is blocked if it slips. Settle physical-build questions (mounting, how parts are fixed, buttons through the box, cable routes) **at least a day before** the build is needed, not on the day.

---

## 1. Where we are

- Stage 2 was submitted at the end of October, and the team passed to **Stage 3: "AI: Crafting Thoughts for Machines"**.
- Stage 3 means building SENTRA for real, with a **machine-learning model** at its core, a Streamlit dashboard, a `.docx` report and a 3–7 minute `.mp4` video.
- We continue the Stage 2 theme (SENTRA, a smart white cane for blind and low-vision KRL passengers). The guideline allows this.
- **Decided Wed 2 Dec: both models.** The **ground classifier** (HC-SR04 + IMU, F1) **and** the **guiding-block camera** (ESP32-CAM + Edge Impulse, F5). The HC-SR04 is Gebi's own; the IMU is an **MPU6050 (GY-521, pins pre-soldered), bought Fri 4 Dec**: the borrowed BNO055 arrived soldered into its owner's own board (a XIAO ESP32-C3 build), so it couldn't be used without changing that board.
- **Parts:** buy-now order paid 30 Nov (Rp126.502); second order 3 Dec (HC-SR04 bracket and ESP32-CAM case, Rp36.900); third order 4 Dec (MPU6050, Rp59.400). **Spent so far: Rp222.802** of the Rp1.000.000 limit (§7).
- **Done so far:** Streamlit dashboard (F4) merged (PR #15, 1 Dec); tested with the fake cane and, on 2 Dec, with the **real ESP32 over HiveMQ** (PR from `stanley/test/real-esp32-mqtt`, open). ESP32-CAM works (2 Dec). This brief is on `main` (PR #16). **All bench parts work together on the real ESP32, MPU6050 included (4 Dec)**; wiring handover for Gebi: `tests/bench/WIRING.md`. William's firmware PRs #17–#19 need D3; #22 (BNO055) no longer applies, the IMU reader goes back to the MPU6050 (§14).
- **This week:** Thu 3 Dec Stanley wires everything on the breadboard → Fri 4 Dec Gebi solders and finishes the build → **Sat 5 Dec: data collection and video at 5 stations** (§9).
- **Submission deadline: Fri 11 Dec** (set by the committee, 30 Nov). There is no buffer day after it, so we aim to submit on Thu 10 Dec at night.

## 2. What the Stage 3 guideline requires

Source: `Study Case Guideline Stage 3 - SIC 8 + LLM.pdf` (in the parent folder).

- A theme based on **ML, not plain rules** (if-else alone doesn't count).
- **Real data from our own sensors** (no dummy data): at least **150 rows**, at least **3 classes**, saved as **labelled CSV**.
- Pipeline: collect → clean → label → split → train/test → model → evaluate.
- **scikit-learn** (or **Edge Impulse** for vision/edge), reporting accuracy, precision, recall or F1, and a confusion matrix.
- Outputs (LED, buzzer, relay, OLED) must be **triggered by the prediction**, not by manual if-else.
- Pipeline: sensor → send (MQTT / Serial / HTTP) → predict (Python or on the ESP32/ESP32-CAM) → actuator + dashboard.
- **Streamlit** dashboard with live data, the prediction, at least 1 history chart, and a mode that works **without MQTT** (simulation mode is allowed).
- Tests: sensor input change, model response, actuator response, dashboard, with photo, video or written evidence.
- Extra parts and tools: at most **Rp1.000.000**.
- LLM assistant is **optional**: it must not invent sensor values, and the core must work without it.
- Scoring: structure 10% (idea 5, components 5) · implementation 50% (hardware 20, code/IoT/AI 30) · documentation and teamwork 40% (report 8, clarity 7, contribution 5, video 20).

## 3. Scope (agreed 30 Nov; models decided Wed 2 Dec)

All four agreed this scope on 30 Nov (§4). On Wed 2 Dec the team chose **both models**, so F1 and F5 are both Must. The acceptance criteria are still pending (§12).

| ID | Feature | Priority |
|---|---|---|
| F1 | Ground classifier: HC-SR04 + IMU (MPU6050, from 4 Dec) → *Safe floor* / *Edge or step down* / *Obstacle ahead*, trained in scikit-learn, running on the ESP32 | Must (decided 2 Dec) |
| F2 | Alerts driven by the prediction: vibration, buzzer, OLED | Must |
| F3 | SOS button (3 s hold); what is agreed and what is pending: §11 | Must |
| F4 | Streamlit companion dashboard, with simulation mode | Must (merged 1 Dec) |
| F5 | Guiding-block checkpoints: ESP32-CAM classifies *plain floor* / *line block* / *warning block* / *train crossing* (Edge Impulse; 4th class agreed by all four on 8 Dec) and sends the class to the cane's ESP32 over **ESP-NOW** (agreed by all four on 8 Dec, instead of UART) | Must (decided 2 Dec) |
| F6 | LLM companion, on the dashboard only, never on the cane | Could; William is building it |
| — | RFID station checkpoints | Won't: needs KAI Commuter to install tags, and breaks the carried-by-the-user rule. It was a Wokwi stand-in in Stage 2 |
| — | Station / platform identification | Won't in Stage 3; **Stage 4 idea** (multi-source radio fingerprinting with a phone app, no installation at KAI; §14, 2 Dec evening) |
| — | Train beacon (BLE) | Won't |
| — | Trial inside a real KRL station | Won't. Recording data and filming at stations on Sat 5 Dec is not a trial of the product |

**Cut-off rule:** if either model isn't working reliably by **Tue 8 Dec**, it moves to future work in the report, and F2–F4 must work with the other one. **Still to decide:** which model we keep if only one works. F6 must never block the core.

## 4. Decisions and confirmations so far

| Date | What | Status |
|---|---|---|
| 29 Nov | The committee confirmed we may use the **HiveMQ public broker** (`broker.hivemq.com:8883`, TLS) | Confirmed by the committee |
| 29 Nov | RFID checkpoints dropped; the guiding-block camera (F5) is the real version of that idea | Agreed 30 Nov |
| 29 Nov | LLM assistant: dashboard only, built only if the core works by Tue 8 Dec | Agreed 30 Nov |
| 29 Nov | No public dataset for the ground model; we record our own (the guideline requires it) | Agreed 30 Nov |
| 29 Nov | The kit has no HC-SR04 and no ESP32-CAM programmer, so both go on the buy list | Fact (see §6) |
| 30 Nov | Scope, roles, parts plan and timeline: 👍 from William, Gebi and Kezia. Gebi and Kezia: Stanley and William take over their parts until Wed 2 Dec. Kezia: the timeline changes so she writes the report section by section, not in the last two days | **Agreed by all four** |
| 30 Nov | Which model is the core (ground classifier or guiding-block camera) | **Decided Wed 2 Dec: both** |
| 30 Nov | Buy only what both models need now; the model's own parts after Wed 2 Dec, with Instant or Same Day delivery | Agreed. Buy-now order paid 30 Nov: Rp126.502, split four ways (§7) |
| 30 Nov | Streamlit dashboard (F4) built; T5, T8 and T9 passed with the fake cane | **Merged 1 Dec (PR #15, approved by William).** Not yet tested with the real cane |
| 30 Nov | **Submission deadline is Fri 11 Dec** (the committee). The last two days of the timeline move one day earlier and the Sun 13 Dec buffer is gone (§9) | Deadline: committee. New dates: Stanley to post in the group |
| 8 Dec | F5's 4th class **`train_crossing`** (with plain floor, line block, warning block) | **Agreed by all four** (reported by Stanley, 8 Dec) |
| 8 Dec | Camera link: **ESP-NOW** instead of UART (the ESP32-CAM is soldered to its MB board). One message per photo; the cane treats the camera as UNKNOWN after ~2 s without one | **Agreed by all four** (reported by Stanley, 8 Dec). C1 to note it (Gebi) |
| 30 Nov | William's PR #15 review: merge as the Stage 3 dashboard MVP after four fixes, no major refactoring; C3 v5 stays a draft until the team agrees | All fixes done, plus the quick-reconnect fix; 32 tests pass. Merged 1 Dec |
| 30 Nov | C3 v5 direction (PR #15 thread): a Stage 3 topic prefix, `UNKNOWN` allowed in status, a confidence threshold picked from validation data, the cane as the source of truth for help | **Stanley and William agree; still needs Gebi and Kezia** (not discussed on Wed 2 Dec, §11) |
| 1 Dec | PR #16 (this brief) approved and merged as the Stage 3 working brief. William keeps scope, roles and timeline as agreed; the model-specific decisions stay pending until Wed 2 Dec | Merged 1 Dec |
| 2 Dec | Real ESP32 → HiveMQ → dashboard works, including the unplug test (Last Will after 45 s) | Test PR opened by Stanley (`stanley/test/real-esp32-mqtt`) |
| 2 Dec | **Both models**: ground classifier (F1) and guiding-block camera (F5) | **Decided by the team** |
| 2 Dec | OLED kept: soldered with an iron borrowed from a friend (no new OLED bought) | Decided |
| 2 Dec | **New split of work** (§10): Stanley wiring and training both models; Gebi and Kezia video, copywriting and editing; William firmware and LLM companion; Gebi solders on Fri 4 Dec | Decided by the team |
| 2 Dec | Data and video at **5 stations on Sat 5 Dec** | Decided by the team. Permission: open (§12) |
| 2 Dec | Station / platform identification is a **Stage 4** idea, not Stage 3 | Stanley, 2 Dec 22:22 |
| 2 Dec | HC-SR04: Gebi's own, not bought | Fact |
| 3 Dec | **BNO055 (borrowed) instead of the MPU6050**: the seller of a pre-soldered MPU6050 didn't reply. Firmware must change (I2C 0x28, different registers) | Stanley; William to update the firmware |
| 3 Dec | Second Shopee order: HC-SR04 bracket + ESP32-CAM case, Rp36.900 (§7) | Paid by Stanley |
| 4 Dec | **MPU6050 after all** (GY-521, pins pre-soldered, same-day delivery, Rp59.400, §7): the borrowed BNO055 is soldered into its owner's XIAO ESP32-C3 board and can't be used without soldering on it or reprogramming it. Firmware goes back to the MPU6050 (I2C 0x68, register 0x3B) | Stanley; William to switch the IMU reader back |

## 5. How it works

```
Sensors (HC-SR04, MPU6050) ──► ESP32: ground classifier  ──► vibration / buzzer / OLED
ESP32-CAM (F5) ──UART──────────►      │  SOS button
                                      ▼
                     MQTT (TLS) ► HiveMQ public broker ► Streamlit dashboard (companion)
                                                         ├─ CSV log, history chart, simulation mode
                                                         └─ LLM assistant (F6, optional)
```

- Every alert is decided **on the cane**; the network only carries copies (same rule as Stage 2).
- **Public broker:** anyone can read or publish on our topics. Messages carry only the device ID and readings, **never names**. The dashboard ignores and counts invalid messages, as in Stage 2.
- **Dashboard (F4), merged 1 Dec (PR #15):** `dashboard/app.py` (how to run it: `dashboard/README.md`). It reads the C3 v5 **draft** (§11) and works with either model: only the class names change (`--preset ground` or `--preset paving`). Tested with the fake cane (`tests/results/2026-11-30_dashboard-stage3/`) and, on 2 Dec, with the real ESP32 sending test messages over HiveMQ (`tests/results/2026-12-02_real-esp32-mqtt/`, PR open). Not yet with the real cane's firmware. PR #15; William's review fixes: §14.
- The ERD and the Level 1 DFD are on the Miro board (frames *ERD* and *DFD*).

## 6. Kit inventory

Identified from the kit photos on 29 Nov. IMG_0954 was re-shot as IMG_0962, and IMG_0949 as IMG_0960/0961.

| Photo | Part | Stage 3 use |
|---|---|---|
| IMG_0959 | ESP32 dev board (micro-USB) | Main board |
| IMG_0947 | ESP32-CAM with OV2640 camera | F5 camera |
| IMG_0950 | 0.96" OLED (I2C) | F2, shows the predicted class |
| IMG_0951, IMG_0952 | Small parts: LEDs, RGB LED, resistors, push buttons, potentiometer, buzzer (likely) | SOS and label buttons, buzzer, the HC-SR04 voltage divider, status LED |
| IMG_0957 | MB-102 breadboard (830 holes) | Desk testing |
| IMG_0958 | Jumper wires, about 20 cm | Desk testing |
| IMG_0956 | USB cable (likely micro-USB) | Power from the power bank, flashing |
| IMG_0960, IMG_0961 (was IMG_0949) | **IR obstacle sensor**, MH-Sensor-Series "Flying-Fish" (VCC / GND / OUT, sensitivity screw). **Not an HC-SR04** | Not planned. Idea only, untested: a short-range drop sensor at the cane tip |
| IMG_0962 (was IMG_0954) | **DHT11 temperature and humidity module**. **Not the ESP32-CAM programmer** | Not used |
| IMG_0953 | Relay module (likely) | Not used |
| IMG_0955 | Light (LDR) sensor module (likely) | Not used |
| IMG_0948 | PIR motion sensor, HC-SR501 (likely) | Not used |

## 7. Parts

The team's list, with shop links and order status, is the **Budgeting** Google Sheet (tab *Parts budget*, §13). This is a summary. Kit parts: §6.

**Bought on Shopee, Mon 30 Nov.** Stanley paid **Rp126.502** (after Shopee vouchers, with fees, free shipping); the cost is split four ways and everyone has paid their share. Arriving by Wed 2 Dec.

| Part | Qty | Shop | Cart price |
|---|---|---|---|
| Folding white cane, 124 cm (option A, the only one) | 1 | Mixbee, Jakarta Barat | Rp49.000 |
| Vibration motor module (PWM), one spare | 2 | Arduin0 Official Store, Bekasi | Rp32.418 |
| Jumper wire 40 cm, female-female (male-female was out of stock) | 20 | Arduin0 | Rp12.440 |
| Male pin header 1×40, straight (minimum order 3) | 3 | Arduin0 | Rp2.796 |
| Mini breadboard SBY-170, white | 2 | Arduin0 | Rp10.118 |
| Box Project X4, 125 × 85 × 50 mm, with screws | 1 | Arduin0 | Rp11.856 |
| Velcro strap roll, 10 m, 1.5 cm wide | 1 | twentythree23_, Jakarta Utara | Rp29.000 |
| | | **At list prices** | **Rp147.628** |

Not bought: the power bank (Stanley's own, USB-A), cable ties and double-sided foam tape (buy locally or use what's at home).

**Second order, Thu 3 Dec** (both models chosen on 2 Dec). Stanley paid **Rp36.900** on Shopee (shipping free with VIP; Rp1.900 service fee − Rp500 ShopeePay discount).

| Part | Shop | Price | Arrives |
|---|---|---|---|
| HC-SR04 mounting bracket | Automation All (Star+), Kab. Tangerang | Rp7.000 | 3 Dec (4-hour delivery) |
| ESP32-CAM case, for the camera **with** its MB programmer, tilting stand | CNC Store, Bandung | Rp28.500 | 4–5 Dec |

**Third order, Fri 4 Dec** (Shopee, ShopeePay, ordered about 10:55, delivered to the academy the same morning). Who paid, for the split: `[TBD]`.

| Part | Shop | Price |
|---|---|---|
| MPU6050 GY-521, variant *Soldered Pin* | 3ycell (Star+) | Rp45.000 |
| Shipping | | Rp13.000 |
| Buyer service fee − payment discount | | Rp1.900 − Rp500 |
| | **Order total** | **Rp59.400** |

 The borrowed BNO055 wasn't usable (soldered into its owner's board) and goes back as it came.

**Not bought:** HC-SR04 (Gebi's own); ESP32-CAM-MB programmer (the kit's camera came mounted on one); a new OLED (we solder ours).

**Spent so far: Rp222.802** (Rp126.502 + Rp36.900 + Rp59.400), about **Rp777.000 left** of the Rp1.000.000 limit.

**Shopee lessons (30 Nov):** a search result shows the cheapest option's price, so always check the selected option on the product page (a Rp34.141 "cane" was only its tip light; the Rp6.500 "10 m" velcro was the 1 m option). Shopee blocks automated browsing after a few product pages with a verification page: agents stop there and never get around it.

Wiring notes: the HC-SR04 echo pin is 5 V, so use a resistor divider into the ESP32 (Gebi's board turned out to be the multi-mode 3–5.5 V type in GPIO mode, so we power it from 3.3 V and skip the divider; §14). **Direct Echo → GPIO 27 is provisional, pending Gebi's C1 check:** the Echo-high voltage of this module hasn't been measured (William's review of PR #23, 4 Dec). The MPU6050 shares I2C (SDA 21, SCL 22) with the OLED; it sits at 0x68, the OLED at 0x3C. Full as-built wiring: `tests/bench/WIRING.md`. The ESP32-CAM takes 5 V and ground from the ESP32's 5 V pin, plus two UART wires. The jumper wires are female-female: push a pin snapped off the header strip into one end to get a male end for the breadboard.

## 8. Dataset plan (Proposed)

- **What's needed first:** the "recording rig" only. That's the demo cane, the HC-SR04 on its bracket and the IMU (MPU6050), both at their **final** position and angle, plus the ESP32 with a logging sketch and a USB cable to a laptop. Box, alerts, MQTT and dashboard are **not** needed for recording.
- **Rule:** once we record, the HC-SR04 and the MPU6050 don't move until the demo. If one moves, we record again.
- **How:** the ESP32 prints one CSV line about 8 times a second (time, distance, ax/ay/az, gx/gy/gz, pitch, roll; the MPU6050 has no fusion of its own, so pitch and roll are worked out on the ESP32 from accelerometer + gyro, for example a complementary filter, Proposed). A laptop script adds the label and a session ID. The labeller holds `1` safe floor · `2` edge or step down · `3` obstacle ahead · no key = in between (dropped).
- **People per session:** holder (sweeps like a cane user), labeller (laptop), spotter (safety at stairs). Rotate the holder.
- **Class rules:** edge = the tip is within one step of a drop; obstacle = something within about 1 m in the path. The rule matters less than everyone using the same one.
- **Amount, per person per place:** 2 min of safe floor, 10 edge approaches, 10 obstacle approaches (about 12 min). 3 people × 2 places is about 70 min of recording, far above the 150-row minimum.
- **Sessions (decided 2 Dec):** data collection and filming at **5 stations on Sat 5 Dec**, after Stanley wires the cane on Thu 3 Dec and Gebi solders and finishes it on Fri 4 Dec (§9). A short pilot on Fri 4 Dec, if the build is ready, catches problems before Saturday. Open: permission at the stations, how the ground data is logged (laptop over USB, or MQTT to the dashboard log over a hotspot), how the camera saves photos without the iPhone hotspot (an Android hotspot, or a microSD card on the ESP32-CAM) (§12).
- **Evaluation (pending, Wed 2 Dec):** split by session (test on whole sessions the model never saw). Balance classes when training. Keep a session log (ID, date, place, holder, notes) and film a minute of each session.
- **Before the parts arrive:** build the training pipeline on a fake CSV with the real column names. That fake data never goes in the report.
- **Camera (F5):** Stanley trains it (Edge Impulse). So far only plain-floor photos exist (2 Dec); line-block and warning-block photos are the biggest gap, and Saturday at the stations is the main chance. Phone-camera photos at cane height can be added, plus ESP32-CAM photos so the model sees that camera's quality. Public guiding-block sets on Roboflow can start the Edge Impulse project, but their labels don't match ours. Add our own photos taken at the camera's mounted angle, and say in the report which images came from where.

## 9. Timeline (agreed 30 Nov; updated after the Wed 2 Dec decisions)

The committee set the deadline to Fri 11 Dec, so there is no buffer day. The PRD has the same plan (updated 3 Dec).

| When | What | Who |
|---|---|---|
| Mon 30 Nov | Scope, roles and parts plan agreed by all four. Buy-now parts ordered on Shopee. Dashboard built (PR #15, merged 1 Dec) | All four; Stanley |
| Mon 30 Nov – Wed 2 Dec | Stanley and William covered Gebi's and Kezia's parts: compile and bench test of William's firmware, ESP32-CAM test, real ESP32 → HiveMQ → dashboard test (results in §14) | Stanley, William |
| Wed 2 Dec | **Both models chosen**; new split of work (§10); OLED to be soldered | All four |
| Thu 3 Dec | Second parts order (bracket, camera case; done). Parts arrived. **Wire everything except the BNO055** in the box layout (ESP32 + mini hub): OLED (soldered), HC-SR04, buzzer, vibration module, SOS button; bench test. Firmware for the BNO055 | Stanley (wiring); William (firmware) |
| Fri 4 Dec | IMU: the BNO055 turned out unusable, **MPU6050 bought and tested** with all parts together (done, morning). Wiring handed to Gebi (`tests/bench/WIRING.md`): solder and finish the build on the cane. MPU6050 firmware (William). Short pilot recording if the build is ready | Stanley; Gebi; William |
| **Sat 5 Dec** | **Data collection and video at 5 stations**: ground-classifier data and guiding-block photos | All four (Gebi and Kezia film) |
| Sun 6 – Tue 8 Dec | Train and evaluate both models; model on the ESP32 and camera class over UART; alerts; MQTT to the dashboard; LLM companion. **Tue 8 Dec: cut-off** (§3) | Stanley (training); William (firmware, LLM companion) |
| Wed 9 – Thu 10 Dec | Test runs on video, with Serial logs and dashboard screenshots; results go into the report. **Thu 10 Dec: Mentoring 4**, a last check before submitting | Stanley; Gebi, Kezia |
| Thu 10 – Fri 11 Dec | Finish the report and the video. Aim to submit Thu 10 Dec at night | Gebi, Kezia; all four |
| **Fri 11 Dec** | **Deadline: submit the `.docx` and the `.mp4`.** No buffer day after it | Gebi, Kezia |

## 10. Roles (agreed 30 Nov; new split decided Wed 2 Dec)

| Person | Stage 3 role (from 2 Dec) | Owns |
|---|---|---|
| Stanley | Wiring, model training, connectivity and testing | Receives the parts and wires the cane (Thu 3 Dec); **trains both models** (scikit-learn ground classifier, Edge Impulse camera model): pipeline, metrics, confusion matrices; MQTT, Streamlit dashboard and simulation mode; test runs and evidence; repo |
| William | Firmware and LLM companion | Sensor reading (MPU6050 again from 4 Dec), logging sketch, model on the ESP32, alert patterns, UART from the camera; the LLM companion on the dashboard (F6) |
| Gebi | Soldering and finishing the build; video and writing | Solders on Fri 4 Dec (iron borrowed from a friend) and finishes the build; with Kezia: video, copywriting and editing. Still owns the pin map (C1) |
| Kezia | Video and writing | With Gebi: video, copywriting (report) and editing; the session log for Saturday's recording |

Until 30 Nov the roles were: Kezia report, video and data sessions; Gebi hardware and mounting; William firmware and on-device model; Stanley dashboard, testing and DevOps; Stanley and William model training.

## 11. MQTT contract change needed (C3)

The Stage 3 status message needs `predicted_class` and `confidence`. Stage 2's station fields (`station`, `dest`, `train_near`) go away. That is a change to `contracts/C3_mqtt.md`: it needs a `CONTRACT CHANGE C3` post and a 👍 from all four (`AGENTS.md` §5).

The **v5 draft** is written up in `dashboard/README.md` (the dashboard already reads it). Stanley posts `CONTRACT CHANGE C3` now that both models are chosen. C3 v5 was **not discussed on Wed 2 Dec**. New point from the decision: with **both models**, the status needs room for the ground class **and** the camera class (two `predicted_class` / `confidence` pairs, or one per source); proposal to draft.

**For the C3 v5 discussion** (William, PR #15 review, 30 Nov), agree on:
1. MQTT topic versioning between Stage 2 and Stage 3.
2. How to handle low-confidence predictions.
3. The source of truth for emergency states.

**SOS (F3): agreed so far, and pending.** These sources say the same thing: this section, `dashboard/README.md` (C3 v5 draft), test T7 in `tests/stage3_test_scenarios.md`, and William's `schemas/SCHEMAS.md` (§5–6). The team PRD must match too.

| | SOS behaviour | State |
|---|---|---|
| Trigger | Hold the button 3 s. A shorter press does nothing | Agreed (F3) |
| On the cane | Local confirmation pattern; hazard alerts keep priority over it. Works with no Wi-Fi | Agreed in principle; the pattern is pending (C2) |
| Over MQTT | `HELP_REQUEST` event at once, and `help` 1 in every status while help is active | C3 v5 draft |
| Status at the moment of SOS | Next heartbeat (dashboard README) or an extra status right away (William's schema). The dashboard works either way | Pending (C3 v5) |
| How help ends | `HELP_CLEARED` plus `help` 0. **What ends it on the cane** (a latch until reset, a second hold, or something else), and whether a companion acknowledges it, is not decided. The dashboard never clears help itself | Pending (C2, C3 v5; William's D5) |
| Offline and reconnect | The local SOS works offline. After reconnecting, the status carries `help` 1 if help is still active, so the dashboard catches up within 2 s; whether a `HELP_REQUEST` sent while offline is re-sent is pending | Pending (C3 v5) |

Stanley's proposals (PR #15, 30 Nov) and William's answer: he agrees with all three, a Stage 3 topic prefix (`sic8/fahhh/s3/`), `UNKNOWN` in status with a threshold picked from validation data, and the cane as the source of truth for help. He also proposes a **boot/session ID or sequence number** in each message. All of this goes to Gebi and Kezia on Wed 2 Dec, then into the `CONTRACT CHANGE C3` post. Until then the dashboard keeps v4's rule for help: the cane's `help` flag and `HELP_REQUEST` / `HELP_CLEARED` decide, and the newest message wins.

## 12. Open questions

- [x] Which model is the core: **both** (Wed 2 Dec)
- [x] Roles: new split on Wed 2 Dec (§10)
- [x] IMU: **MPU6050** (bought 4 Dec; the borrowed BNO055 was soldered into its owner's board)
- [x] Submission deadline: Fri 11 Dec (the committee, 30 Nov)
- [x] Scope agreed by all four on 30 Nov, including F5 replacing RFID
- [x] Parts: buy-now order 30 Nov (Rp126.502, split four ways, all paid); second order 3 Dec (Rp36.900); MPU6050 4 Dec (Rp59.400)
- [x] Who drafts the C3 change: Stanley
- [ ] **Which model we keep if only one works by Tue 8 Dec** (§3)
- [ ] **Firmware back on the MPU6050** (William): I2C 0x68, pitch/roll from accel + gyro on the ESP32, before Sat 5 Dec
- [ ] New pin map (C1, Gebi): William's proposal, **as built and tested 3–4 Dec** (`tests/bench/WIRING.md`): OLED and MPU6050 on I2C 21/22, buzzer 14 (1 kΩ), vibration TX2/GPIO 17, SOS 13, HC-SR04 26/27 on 3.3 V; camera link: **ESP-NOW, no UART pins** (agreed 8 Dec)
- [ ] **Sat 5 Dec at 5 stations:** which stations; permission to record and film; how the ground data is logged (laptop over USB, or MQTT over a hotspot); how the camera saves photos (Android hotspot or microSD)
- [ ] Acceptance criteria (pending): William proposes macro F1 ≥ 0.85 and EDGE recall ≥ 0.90 on sessions the model never saw (`schemas/SCHEMAS.md` §4). The PRD's 300 ms alert target conflicts with 3 matching predictions at 8 Hz (250–375 ms before inference and actuation): choose the sample rate and stabilisation together, then measure the real latency
- [ ] The success targets in the PRD (to match the acceptance criteria)
- [x] **F5 scope:** F5 stays in Stage 3 (Must since 2 Dec). William, 8 Dec: "camera-free" in #18 only meant that PR is the ultrasonic + MPU6050 logging for F1; the camera model is #25. Wording fixed on GitHub
- [x] **Camera link: ESP-NOW, agreed by all four on 8 Dec.** The ESP32-CAM is soldered onto its MB board, so its free GPIOs are not reachable without soldering. The camera sends one small message per photo (sequence, class, 4 probabilities, time) over **ESP-NOW** (no wiring, no router, a few ms); the cane treats the camera as UNKNOWN after ~2 s without a message. **William builds it** (sender on the camera, receiver in #19)
- [ ] **ESP-NOW bench test on the two boards** (William): messages arrive with the hotspot on and off (the Wi-Fi channel must match the hotspot when MQTT is on), delay from photo to the cane's output, UNKNOWN when the camera is unplugged; also check drops if Bluetooth is on. C1 to note "camera link: ESP-NOW, no UART pins" (Gebi)
- [ ] **Bench test of both models on the hardware** (Stanley with William, #19): time per prediction, hazard-to-cue delay (300 ms question), F5 time per photo and line-to-warning delay
- [ ] F6 (LLM companion, William): Gemini free tier or a local model (Ollama)
- [ ] C3 v5: topic prefix, `UNKNOWN`, source of truth for help (Stanley and William agree, §11; needs Gebi and Kezia), a boot/session ID or sequence number (William), and room for both models' classes
- [ ] **D3, data and features (Stanley and William, PRs #17–#19):** how no-echo is stored (separate from the `valid` flag, for example `echo_ok`), window features (about 1 s: distance min/max/mean/std and slope, pitch/roll mean, accel variance), the labelling method (button on the cane, hold a laptop key, or `record.py`'s type-and-Enter), window warm-up and stabilisation latency against the 300 ms target. **No training data is recorded until this is decided** (William's README), so it must be settled before Sat 5 Dec
- [ ] SOS rules (§11): what ends help on the cane, acknowledgement, status at the moment of SOS

## 13. Links

| What | Where |
|---|---|
| PRD (team) | *PRD SENTRA*, Google Doc: https://docs.google.com/document/d/1YttctNzVZjDppsZ-Pv6Vgb-SqZdWZaCA4q6-UnUetVw/edit |
| Budget and parts (team) | *Budgeting*, Google Sheet, tab *Parts budget*: https://docs.google.com/spreadsheets/d/1-gk9uHfmxoEF9aENViStcW4bftMtUfF5ufin1_2BDsM/edit |
| Dashboard PR | PR #15 from `stanley/feat/streamlit-dashboard`, reviewer William |
| Earlier drafts (29 Nov, replaced by the two above) | Claude doc *SENTRA Stage 3 PRD*: https://claude.ai/artifact/2DY4u1NQzcbTvCvwXXz33N · Claude sheet *SENTRA Stage 3 Parts List* (Tokopedia plan): https://claude.ai/artifact/Q9xSabvydpqM5aPUNQeuji |
| Diagrams | Miro board *SIC 8: FAHHH?*, frames *Feature List*, *IoT we need to buy*, *PRD*, *ERD*, *DFD* |
| Guideline | `../Study Case Guideline Stage 3 - SIC 8 + LLM.pdf` |
| GitHub usernames | Gebi: `gabriellaawidd` · William: `poupuu` · Stanley, Kezia: `[TBD]`. **Mention only these in PRs and comments, never a guessed `@name`** (a guessed `@gebi` pinged a stranger on PR #23, 4 Dec) |

The Claude links open only for people Stanley has shared them with.

## 14. Working context (live)

Where the work stands right now, so the next person or agent can pick it up without the chat. **Update this section after every step**; move finished items into the sections above.

**Last updated:** Fri 4 Dec 2026, 12:00 WIB, by Claude for Stanley. **All bench parts, MPU6050 included, are wired and work together** (see *Fri 4 Dec* below); the wiring is handed to Gebi in `tests/bench/WIRING.md`. Start with *Current state* just below; the dated logs further down are the history behind it.

### Current state (Fri 4 Dec, 12:00) — read this first

- **IMU = MPU6050 (GY-521, pins pre-soldered)**, bought and delivered Fri 4 Dec morning (Shopee, 3ycell, Rp59.400 incl. shipping; total spent now **Rp222.802**). **Budgeting sheet and PRD still say BNO055 and Rp163.402: update them.** The borrowed BNO055 was soldered into its owner's XIAO ESP32-C3 board, so it goes back unchanged. The MPU6050 is wired (VCC → 3V3 rail, GND → −, SDA/SCL into the OLED's SDA/SCL columns → D21/D22) and tested.
- **All parts together:** `tests/bench/all_parts_test/` runs the OLED, HC-SR04, vibration, buzzer, button and MPU6050 at once; Stanley reports every check passing (11:47). Results: `tests/results/2026-12-04_all-parts-mpu6050/`.
- **For Gebi now:** check the HC-SR04's **Echo-high voltage** (direct to GPIO 27 is provisional until then). `tests/bench/WIRING.md`: every connection, checks before power-on, a 2-minute test, mounting notes (MPU6050 flat and rigid, same angle for recording and demo). C1 approval is still Gebi's.
- **For William now:** he's moving #18/#19 to the MPU6050 (0x68, register 0x3B) and aligning features with D3 (review of #23, 16:49); #22 (BNO055) no longer applies. Pitch/roll from accel + gyro on the ESP32. Pins unchanged. D3 still blocks recording.
- **ESP32-CAM (11:20):** CameraWebServer re-flashed (board *AI Thinker ESP32-CAM*), connected over a phone hotspot; stream was laggy, no brownouts in the Serial log. Suggested: QVGA, quality about 12, camera close to the hotspot, or a 2.4 GHz network without a login page; use *Get Still* for training photos. Result of the fix not reported yet.
- **Branch:** `stanley/test/bench-wiring` (commit `65f8918` with the 3 Dec bench work; the 4 Dec files are uncommitted, Stanley commits).

### Earlier state (Thu 3 Dec, 15:50)

- **Decided:** both models (F1 ground classifier, F5 guiding-block camera); new roles (§10); IMU = **borrowed BNO055** (no MPU6050); OLED kept and **already soldered** (Gebi, 3 Dec); HC-SR04 = Gebi's own; recording + video at **5 stations on Sat 5 Dec**; deadline **Fri 11 Dec**.
- **Parts:** everything from the 30 Nov order has arrived (cane 2 Dec; Arduin0 parts and velcro 3 Dec 11:14–11:16). 3 Dec order paid (Rp36.900): HC-SR04 bracket due today, ESP32-CAM case 4–5 Dec. Spent Rp163.402. Budgeting sheet and PRD are up to date (3 Dec morning).
- **With Stanley now:** ESP32 dev board, ESP32-CAM on its MB programmer, OLED (pins soldered), Gebi's HC-SR04, cane, mini breadboards, X4 box, jumpers, header strips, vibration modules, velcro, kit parts.
- **Not with Stanley yet:** the **BNO055 arrives Fri 4 Dec** (Kezia brings it). So Thursday's wiring is everything except the IMU; the BNO055 and William's BNO055 firmware are tested on Friday.
- **Box layout (decided 3 Dec 11:19):** the big MB-102 breadboard (about 16.5 cm) doesn't fit the X4 box (12.5 cm) and stays for desk tests only. In the box:
  - **ESP32 loose**, with female-female jumpers plugged straight onto its pins (take it out of the big breadboard by lifting each end in turn).
  - **Mini Board A = hub.** Rows counted 1–17 from a marker dot at the top-left; "L"/"R" = the 5 connected holes left/right of the centre gap; rows are not connected to each other. 5-pin header pieces in: **Row 2 L = 3V3**, **Row 5 L + Row 5 R = GND** (joined with a short wire), **Row 8 L = SDA (D21)**, **Row 11 L = SCL (D22)**, **Row 14 L = 5V (VIN)**. One pin per row goes to the ESP32, the rest to the parts.
  - **Mini Board B:** SOS button, and the buzzer and resistors if they need a breadboard.
- **Planned connections (William's pins, C1 not yet approved by Gebi):**

  | Part | Connections |
  |---|---|
  | OLED (I2C, 0x3C) | VCC → 3V3 hub, GND → GND hub, SDA → Row 8 L, SCL → Row 11 L. **Check the order of the 4 labels on its front before powering** (most are GND VCC SCL SDA; some swap GND and VCC) |
  | BNO055 (I2C, 0x28), Fri | VIN → 3V3 hub, GND → GND hub, SDA → Row 8 L, SCL → Row 11 L (pin labels to check from a photo) |
  | HC-SR04 (Gebi's) | Vcc → **3V3** hub, Gnd → GND hub, Trig → **D26**, Echo → **D27**, 40 cm jumpers straight onto the ESP32. It's the multi-mode type (M1/M2 pads, R2/R3 empty = GPIO mode, usually 3–5.5 V), powered from 3.3 V with **no voltage divider** on the bench (provisional: Echo-high not measured, Gebi's C1 check); if readings are missing or short-ranged, move Vcc to 5V and add the divider on Echo |
  | Vibration module | IN → **D17**; power and GND to the hub (labels to check from a photo) |
  | Buzzer | **D14** (type to check: 2-leg cylinder or 3-pin board; `tone()` needs a passive one) |
  | SOS button | **D13** to GND (internal pull-up), on Board B |

- **Wiring progress (20:30):** layout changed: Gebi's half-size breadboard (rails on both sides) is the hub, replacing mini Boards A/B; the ESP32 stays off it, connected with female-female jumpers (header pins as landing points). a–e-side rail = **3V3** (+, brown from ESP32 3V3) / GND (−, black); j-side rail = **5V** (+, red from VIN) / GND (−, orange). Power-on check passed (power LED on, nothing warm). **OLED wired and tested:** pins in row j (hanging over the 5V rail, screen up), VCC → 3V3 rail, GND → −, SDA (white) → D21, SCL (yellow) → D22; `tests/bench/oled_i2c_test/` found **0x3C** and showed "SENTRA OK" (20:28). Buzzer: the kit has a sealed **active** one and a **passive** one (green board underneath); using the passive one (`tone()`), with a 100–220 Ω series resistor. **HC-SR04 wired and working on 3V3, no divider (20:43):** Vcc (orange) → 3V3 rail, Gnd (grey) → −, Trig (white) → D26, Echo (purple) → D27, 40 cm female-female jumpers; `tests/bench/hcsr04_test/` read 56.8, 61.9, 119.5, 56.9 cm and `no echo` (hand and room, not measured against a ruler yet). **Vibration module wired and working (21:00):** IN (brown) → TX2 = GPIO 17, VCC (white) → **5V rail** (clearly stronger than on 3V3), GND (yellow) → −. **Passive buzzer wired and working (21:32):** + leg in column 26, other leg column 29 → − rail (a29), D14 (red) → column 24, resistor between columns 24 and 26. The first resistor was **10 kΩ** (brown-black-black-red-brown): barely audible; replaced with **1 kΩ** (brown-black-black-brown-brown): clearly audible. Sweep in `tests/bench/outputs_test/` (600–4000 Hz): **3500 and 4000 Hz are the clearest**. **For William (C2 alert patterns):** use about 3.5–4 kHz instead of 1200 Hz, and tell classes apart by pulse pattern, not only pitch. Loudness is fine for the desk and video, likely too quiet next to a train: vibration is the main channel in noise; louder option = transistor (S8050/2N2222/BC547, if the kit has one) driving the buzzer, or the active buzzer, from 5V. **SOS button wired and working (21:59):** 12 mm push button across the centre gap, legs in e15, e17, h15, h17; column 15 (a–e side) → D13 (internal pull-up), column 17 (f–j side, green) → − rail. `outputs_test` shows `button DOWN`/`button UP`, with vibration and beep while held. (First try failed: the green wire was in column 18.)

  **As-built bench wiring, 3 Dec 22:00 (all tested; William's pins, still for Gebi to approve as C1):**

  | Part | Pin(s) | ESP32 / rail |
  |---|---|---|
  | Power | 3V3 rail (a–e side) + brown / − black; 5V rail (f–j side) + red from VIN / − orange | ESP32 3V3, VIN, both GND |
  | OLED SSD1306 (0x3C) | VCC, GND, SDA, SCL | 3V3 rail, −, D21, D22 |
  | HC-SR04 | Vcc, Gnd, Trig, Echo | 3V3 rail (no divider, **provisional**: Echo voltage not measured), −, D26, D27 |
  | Vibration module | IN, VCC, GND | TX2 = GPIO 17, 5V rail, − |
  | Passive buzzer | +, − | D14 through 1 kΩ, − |
  | SOS button | diagonal legs | D13, − |
  | ~~BNO055~~ **MPU6050 GY-521 (4 Dec, 0x68)** | VCC, GND, SDA, SCL | 3V3 rail, −, D21, D22 (into the OLED's SDA/SCL columns; shared I2C bus) |

  Test sketches (bench only, not team firmware): `tests/bench/oled_i2c_test/`, `tests/bench/hcsr04_test/`, `tests/bench/outputs_test/`. Wiring photos IMG_1015–IMG_1059 are on Stanley's phone (for the report).
- **Wiring progress (15:50):** no wires placed yet in the box layout. Waiting for Stanley: header pieces into Board A, the ESP32 out of the big breadboard, the **OLED's front labels**, the **buzzer type**, a **vibration module close-up**, and later a BNO055 photo (both sides).
- **First test once wired (today):** William's #19 branch (`william/feat/stage3-ml-alerts`) in bench mode (`ENABLE_BENCH_INFERENCE 1`, local edit only, never committed): OLED should show *SENTRA BENCH ONLY / NO TRAINED MODEL*; with the HC-SR04 connected, the CSV distance column should show real values instead of `nan`; `# MPU initialization failed` is expected until the BNO055 firmware exists. Then re-run the `# TIMING` line with the OLED attached.
- **Waiting on others:** William: BNO055 firmware (I2C 0x28, IMU-only mode) before Sat (Claude drafted the message for Stanley on 3 Dec 09:21; whether it was sent isn't recorded). Gebi: C1 pin map approval. All four: D3 (labelling method, features), logging and camera-photo method at the stations, station permission, C3 v5.
- **PRs (16:30):** **#21** (Stanley, real ESP32 test): William reviewed, two changes before he approves: check the return value of `mqtt.publish(T_ONLINE, "1", true)` before setting `mqttReady` (log and retry, so telemetry never resumes without the online marker), and label the 10–11 ms loop figure as *the maximum observed in this run*. **#22** (William, draft, into #18's branch): temporary BNO055 IMUPLUS recording variant (chip and mode check, retries; same CSV columns with accel-only pitch/roll; fused pitch/roll only as `# FUSION` diagnostic lines the recorder drops); no reviewer yet; ESP32 compile and bench check pending (Stanley, Fri with the BNO055). Note for William: its description still calls the MPU6050 the intended hardware for #18/#19, but the team chose the borrowed BNO055 on 3 Dec, and fused pitch/roll were proposed as extra features, not diagnostics only. #17–#19 unchanged since 2 Dec (waiting for D3).
- **Repo:** Stanley's Mac on `stanley/test/real-esp32-mqtt` (pushed `81161ec`, PR open). The repo's `STAGE3.md` on `main` is still the 1 Dec version; this file (`outputs/STAGE3.md`) is the current one until Stanley commits it (commands in *Next steps*).

### Repo and branches

- Repo `LukasMystic/FAHHH-`. On Stanley's Mac: `~/Documents/Samsung Inovation Challenge/FAHHH-`; this file's working copy: `~/Documents/Samsung Inovation Challenge/outputs/STAGE3.md`.
- `main` is at `3cb5335` (1 Dec, 11:10): PR #15 (dashboard, `52da6ac`) and PR #16 (this brief, `3cb5335`) are squash-merged. *15:15:* Stanley's Mac is still checked out on `stanley/feat/streamlit-dashboard` (merged, nothing uncommitted), and its local `main` is 2 commits behind `origin/main`: `git switch main && git pull` before any new branch.
- This copy is newer than the `STAGE3.md` on `main` (cut-off rule, 1 Dec status, D3 agenda). It goes in a new PR from a fresh branch off `main`, after Wednesday's decisions (commands below).
- **Agents only read and switch branches.** Stanley commits, pushes, opens and merges PRs himself (his rule, 30 Nov). Agents give the commit message and PR text in the chat.
- GitHub `main` is protected by the ruleset *protect-main*: squash merge only, 1 approval, approvals dismissed by new commits, conversations must be resolved, no force pushes or deletions, nobody can bypass. Head branches are not deleted automatically.

### Open PRs (1 Dec)

| PR | Author | State | Waiting for |
|---|---|---|---|
| #17 `docs(contracts)`: Stage 3 firmware and data schemas | William | Approved by Stanley | **Don't merge yet.** Its C3 v5 section predates the agreement in §11, and D3 (§12) will change it; the pin map needs Gebi. After Wed 2 Dec: William updates it, Stanley re-approves, William merges |
| #18 `feat(firmware)`: sensor logging and recorder (stack #20, 1 of 2) | William | Review required (Stanley: *Comment*) | 1) ESP32 compile: William has no Arduino toolchain, so **Stanley compiles it in Arduino IDE** and posts the output; 2) D3: no-echo vs `valid`, labelling method. New on 1 Dec: `ad7b97d` prints the active label every ~5 s; README says not to record training data under this schema yet. Stanley (11:16): the reminder can print in the middle of what the labeller is typing at the `input()` prompt; fine for now, watch it at the pilot session |
| #19 `feat(firmware)`: on-device inference, alerts, SOS (stack #20, 2 of 2, targets #18's branch) | William | Draft, changes requested by Stanley | D3 (no-echo input, window features, latency budget). `4cf2c52` (30 Nov) fixed the SOS confirmation queue, a 375 ms hazard hold with a stronger fault cue, and a `# TIMING` line. Stanley posts the first TIMING numbers from the ESP32 |

Merge order: #17 → #18 → #19. When #18 is squash-merged, GitHub retargets #19 to `main`; check its *Files changed* and have William rebase onto `main` if #18's files show up again.

### Today (Tue 1 Dec): Stanley, desk wiring with the kit

Not the cane: it and the buy-now parts arrive Wed 2 Dec, and the sensors are ordered after Wednesday's decision.

1. **ESP32-CAM photo test** (evidence for Wednesday): flash `CameraWebServer` through the ESP32 dev board; about 20 photos each of plain floor, line blocks and warning blocks at cane height and angle. Timebox flashing to about 30 min; if it fails, that is evidence too.
2. **Breadboard the shared outputs and flash #19 in bench mode** (`ENABLE_BENCH_INFERENCE 1` in `config.h`): gives the ESP32 compile for #18/#19, the first `# TIMING` numbers with the OLED, and wiring photos. William's proposed pins, **not approved by Gebi (C1 is his)**; breadboard only, no soldering:

   | Part | ESP32 pin |
   |---|---|
   | OLED (I2C) | SDA 21, SCL 22, VCC 3.3 V |
   | Buzzer | GPIO 14 (check active or passive: `tone()` needs passive) |
   | LED for the vibration motor | GPIO 17, through 220–330 Ω |
   | SOS button | GPIO 13 to GND (internal pull-up) |

   Expected without sensors or a model: OLED shows *NO TRAINED MODEL*, the fault pattern pulses, a 3 s hold shows *SOS LATCHED*.
3. **Real ESP32 → HiveMQ → dashboard** over a phone hotspot. Needs a small sketch that sends C3 v5 draft messages (not written yet; William's firmware has no MQTT). **First stop the fake cane and the dashboard from 30 Nov** (Ctrl+C in both terminals): *15:15:* they are still running (fake cane uptime about 17 h, a status every 2 s on the public broker, about 3,600 rows in `dashboard/data/stage3_live_ground_20261130_220821.csv`). Both send as `unit-01`, so the real board's messages would mix with the fake ones.

Don't: wire or mount anything on the cane, record data, solder.

*15:15:* no results from today's steps in the project folder yet (no photos, compile output or TIMING numbers). Record them here when they exist.

*19:20, wiring session started.* Checked against #19's code (`4cf2c52`, branch `william/feat/stage3-ml-alerts`, which includes #18):
- Order: stop last night's fake cane and dashboard → switch to William's branch (Stanley runs it) → **Verify with nothing changed = the #18 compile output** → bench wiring and upload with `ENABLE_BENCH_INFERENCE 1` (**local edit only, never committed**; `git restore firmware/stage3_logging/config.h` after) → ESP32-CAM photos → MQTT sketch.
- Libraries: ESP32 core (Espressif) and, for bench mode only, *Adafruit SSD1306* + *Adafruit GFX*. OLED is SSD1306 at `0x3C` on the same I2C bus as the MPU6050 (SDA 21, SCL 22).
- Expected with no sensors and no model: OLED *SENTRA BENCH ONLY / NO TRAINED MODEL / UNKNOWN*; LED (GPIO 17) **and buzzer** (GPIO 14, `tone()` 1200 Hz) pulse 500 ms on/off (the UNKNOWN fault cue), so it beeps the whole time; Serial: CSV rows with `valid` 0, `# MPU initialization failed` about once a second, `# TIMING` every ~5 s; 3 s hold on GPIO 13 → `# HELP_REQUEST local latch` and *SOS LATCHED* (only a reboot clears it).
- ESP32-CAM is flashed through the dev board: dev board EN→GND, 5V→5V, GND→GND, TX0→U0T, RX0→U0R (TX to TX is right: the dev board's own chip is held in reset), CAM IO0→GND while uploading; board *AI Thinker ESP32-CAM*, example *CameraWebServer* with `CAMERA_MODEL_AI_THINKER`. Photos tonight are under street light: note the lighting; a daylight batch Wed morning if possible.
- Keep as evidence: wiring photo, OLED photo, Serial log with a few `# TIMING` lines, the compile output, camera photos. Real results only.

**Results so far (1 Dec)**

| Time | What | Result |
|---|---|---|
| ~20:00 | Arduino IDE Verify, *ESP32 Dev Module*, branch `william/feat/stage3-ml-alerts` at `4cf2c52` (#19), `ENABLE_BENCH_INFERENCE 0` (recording only), nothing else changed | Compiled. Sketch 297,340 bytes (22% of 1,310,720); global variables 23,540 bytes (7% of 327,680), 304,140 left. This is #19's code in recording-only mode, **not #18's exact code** (#19 adds the `# TIMING` line and the bench path); for #18, Verify on `william/feat/stage3-sensor-logging` too |
| ~20:07 | Same, on #18's branch `william/feat/stage3-sensor-logging` at `ad7b97d` (unchanged checkout) | Compiled. Sketch 297,016 bytes (22% of 1,310,720); global variables 23,508 bytes (7% of 327,680), 304,172 left. **This is the ESP32 compile #18 was waiting for**: comment drafted for Stanley to post |
| ~23:20 | ESP32 dev board (30-pin, DOIT DevKit V1 layout) on the MB-102 breadboard, USB to the left: top pins (VIN … EN) in row A, columns 1–15; bottom pins (3V3 … D23) in row I, columns 1–15. Pressed about halfway in, held firmly. Only row J is free, so only the bottom pins can be reached: J1 3V3, J2 GND, J7 TX2 = GPIO 17, J9 GPIO 18, J10 GPIO 19, J11 GPIO 21, J14 GPIO 22. The breadboard's rails are split in the middle (around column 30) | Plan for tonight, bench only: SOS on GPIO 19 and buzzer on GPIO 18 instead of 13 and 14 (local `config.h` edit, never committed). Tomorrow, with a mini breadboard beside the big one, William's pins can be used as proposed. The kit has male-male and female-female ribbon jumpers |
| ~23:35 | Wire 1: J2 (ESP32 GND) → bottom blue (−) rail, left half | Done |
| ~23:40 | OLED (0.96", labelled GND VCC SCL SDA) has **no header pins**, only 4 holes | Can't go on the breadboard without soldering a 4-pin header (4 pins from the 1×40 header arriving Wed; needs a soldering iron). Skipped tonight; the bench sketch runs without it (`oledReady` false). Next: LED on GPIO 17 |
| ~23:50 | LED on GPIO 17: wire J7 (TX2) → J18, resistor H18 → H22/23, green LED, short leg to the blue rail. First attempt had the wire under RX2; moved to TX2 | Wired |
| ~23:58 | Uploaded #19 (`4cf2c52`) with `ENABLE_BENCH_INFERENCE 1` (local edit by Claude, **not committed**; `git restore firmware/stage3_logging/config.h` afterwards). Pins unchanged (nothing on 13/14 yet), no OLED, no sensors | **LED blinks** (UNKNOWN fault cue, as expected). Serial Monitor was on 9600 baud and showed garbage; set to 115200 to read the CSV rows and `# TIMING` lines for #19 |
| ~00:00 (2 Dec) | Serial at 115200, bench mode, no sensors, no OLED: `# TIMING window_ms=5000 samples=40 rate_hz=8.000 gap_max_ms=125 read_max_us=25271 oled_max_us=1558 loop_max_us=29998` (same values in an earlier line, `read_max_us=25273`). CSV rows every 125 ms, all `nan` with `valid` 0; `# MPU initialization failed` about once a second | Cadence holds at 8.000 Hz with no gaps. `read_max_us` ≈ the 25 ms echo timeout (no HC-SR04, so every read waits the full timeout); `loop_max_us` ≈ 30 ms. `oled_max_us` was measured with **no OLED attached** (I2C writes to nothing), so it is not a real OLED figure. Comment for #19 drafted for Stanley to post |
| ~00:05 | `config.h` set back to the committed version (`ENABLE_BENCH_INFERENCE 0`); working tree clean, nothing committed | Done |

**Soldering (2 Dec, 00:05):** Stanley has no soldering iron. The OLED has no header pins, and the GY-521 (MPU6050) is often sold without them too. For the Wed order: pick listings with pins already soldered ("sudah disolder"), or ask Gebi or the campus lab for an iron. Whether the OLED is needed at all (alerts can be vibration and buzzer only; the OLED mainly helps the video) goes on the Wed agenda.
| ~00:05 | `config.h` set back to `ENABLE_BENCH_INFERENCE 0` (by hand: `git restore` can't delete files from the agent's VM); working tree clean | Done |
| Open | OLED has no header pins: solder 4 pins (needs a soldering iron; ask Gebi) **or** order an OLED with pins already soldered in Wednesday's order. Without the OLED, the buzzer and vibration motor still cover "outputs follow the prediction" | To decide Wed 2 Dec |

### Wed 2 Dec (decision day), as of 11:05

- Posted 1 Dec night: #18 compile comment, #19 bench-run comment. William (2 Dec, 10:44–10:46): #18's compile check accepted; he will update #17 and #18 together after D3 and re-request review. #19 stays draft until D3; after the sensors and OLED are on, re-run TIMING and **measure detection-to-alert latency separately** against the 300 ms target.
- Before the meeting: parts arrive (mark *Arrived* in the Budgeting sheet); ESP32-CAM daylight photo test if there's time (the dev board has to come out of the breadboard: its VIN pin, needed to power the camera, is under the board in row A; the kit's female-female wires connect pin to pin).
- At the meeting: the agenda given in chat on 1 Dec 20:00 (model, priorities, owners, pin map, acceptance criteria, D3, C3 v5, SOS) plus soldering: the OLED has no pins and nobody has a soldering iron yet.
- After the meeting: order the chosen model's parts (Instant or Same Day; GY-521 "sudah disolder"); update the Budgeting sheet, PRD and this brief; Stanley drafts `CONTRACT CHANGE C3`; with the mini breadboards, re-seat the ESP32 across two breadboards to reach both pin rows, then buzzer, button and the vibration module instead of the LED.

- **11:20 find:** the kit's ESP32-CAM sits on an **ESP32-CAM-MB programmer** (USB port, IO0 and RST buttons). So the programmer is not on the buy list (Budgeting sheet row set to *Not buying*; camera option now about Rp13.000 for the case only), and the camera is flashed by plugging the MB board into the Mac: no wires, no dev board. (The dev board was taken out of the breadboard before this was found; LED wires left in place, J2 and J7 ends pulled out.)

- **11:52, ESP32-CAM works:** CameraWebServer (Arduino ESP32 core example) flashed through the MB programmer, board *AI Thinker ESP32-CAM*. Lessons: only `CAMERA_MODEL_AI_THINKER` may be active in `board_config.h` (with `CAMERA_MODEL_ESP_EYE` also on, init failed with `0x106 Detected camera not supported`); the iPhone hotspot didn't connect even with Maximize Compatibility, home Wi-Fi (2.4 GHz) did. Camera Ready at `http://192.168.0.115` on home Wi-Fi. Next: photos (plain floor, line blocks, warning blocks), saved to `outputs/2026-12-02_esp32cam-photos/`.

- **12:00, first camera stills** (home Wi-Fi, indoor light) in `outputs/2026-12-02_esp32cam-photos/`: test-01 (640×480, dark and hazy, likely the lens film still on), test-02 (320×240, desk, clear), plain-floor-01 (320×240, glossy white tile: almost blank, with a glare spot from the ceiling light). Finding for the meeting: **the camera works and gives usable images in good light; reflections on glossy floors are a real risk** (platforms often have shiny tiles). The resolution setting resets to 320×240 on restart; set VGA each time. **Not done yet:** guiding-block photos (line, warning) outside; the iPhone hotspot didn't connect (try renaming the phone to `SENTRA`), else phone-camera photos at cane height. Stanley paused here (12:00); later today.

- **12:00:** the cane (Mixbee, 124 cm) arrived; Budgeting sheet row set to *Arrived*. The rest of the order hasn't arrived yet.
- **12:10, cane checked:** folds into **4 sections** joined by an elastic cord; the joints lock firmly when unfolded. Black foam grip at the top (about a fifth of the length, by eye), white shaft with one red band, rubber tip. Photos: `outputs/2026-12-02_cane/`. **Mounting note for Thu:** nothing (box, velcro, wires) may cross a joint, or the cane won't fold; the X4 box (12.5 cm) has to fit on the bare part of the top section below the grip. Measured by Stanley (12:19–12:22, rough): **top section about 35 cm** from the cord end to the first joint; **shaft about 1.7 cm across** at the top section (thinner further down); **black grip about 16 cm** long (the earlier "6 cm" was a typo), so the **bare white part below the grip is about 19 cm**. The 12.5 cm X4 box **fits** there, with about 6 cm to spare, without crossing the first joint.
- **12:09, power bank check (PRD risk):** ESP32 in bench mode (LED cue only, no Wi-Fi) on Stanley's power bank, plugged in about 12:00, LED **still blinking after 10 minutes** (Stanley, 12:10): **pass** for the light-load case. Power bank model not recorded yet. Re-check later with the full load (Wi-Fi on, vibration motor), since a light load is what makes power banks switch off.

- **12:30, real ESP32 → HiveMQ test prepared:** sketch `outputs/stage3_real_esp32_mqtt/` (Stanley's test, not the firmware; written by Claude, not yet compiled). C3 v5 draft payloads on `sic8/fahhh/device/*`, client id `fahhh-esp32-real-test-stanley`, Last Will `0` and `1` on connect (retained), keep-alive 30 s, network in its own task. The class is **made up** (cycles every 10 s, confidence 0.50, `source` `CONNECTIVITY_TEST`); the readings are real (Wi-Fi signal %, free heap kB, slowest loop ms). TLS without checking the broker's certificate (`setInsecure`), a known follow-up for the real firmware. Wi-Fi details in `secrets.h` next to it (outside the repo; never commit). The dashboard has to run from `main` (William's branch has no Stage 3 dashboard). No dashboard CSV written today before this test, so last night's fake cane isn't running.

- **12:38, real ESP32 reached HiveMQ:** sketch compiled and uploaded (after one Arduino IDE crash), home Wi-Fi. Serial: `MQTT connected in 1279 ms` (TLS, port 8883); `[TEST] uptime=15s mqtt=up published=6 failed=0 dropped=2 connects=1 lastConnectMs=1279 loopMaxMs=11` (the 2 dropped were queued before the broker connection, as designed; loopMaxMs ≈ the loop's own 10 ms delay, so the network never held up the loop). Next: confirm the dashboard shows *Online* from the real board, then unplug for No data → Offline (Last Will) and plug back in.

- **12:39, caught:** the dashboard's *Online* screen was **not** the real board. It showed distance 94 cm, tilt 41°, confidence 57% and cane uptime 38 h 30 min: that is `fake_publisher_v5.py`, started 30 Nov about 22:08 and **still running** on Stanley's Mac (both send as `unit-01`). The real board's statuses had a much lower `uptime_s`, so the dashboard treated them as out of order and didn't show them (the PR #15 rule working as designed, but the two must never run together). Fix: stop the fake cane (Ctrl+C in its terminal, or `pkill -f fake_publisher_v5`), then re-check that the dashboard shows the real board (confidence 50%, readings Wi-Fi signal, free heap, loop max). That screenshot is not test evidence.

- **12:42, real board on the dashboard (pass):** fake cane stopped; the dashboard shows the real ESP32: *Online*, *Connected*, updated 0 s ago, confidence 50%, cane uptime 3 min, readings Wi-Fi signal 100%, free heap 160 kB, loop max 10 ms. (Warnings 29 and help requests 1 in the last 5 min still include the fake cane's messages from before it was stopped.) Screenshot `outputs/2026-12-02_real-esp32-mqtt/real-01_online_real-board.png`; the earlier fake-cane screenshot is kept there as `not-evidence_…`. Next: unplug test (No data → Offline → Online).

- **12:42–12:44, unplug test with the real board (pass):** times from the dashboard's CSV log (copied to `outputs/2026-12-02_real-esp32-mqtt/dashboard-live-log_20261202_122922.csv`; its rows before about 12:41 include the fake cane). Last status 12:42:51 → *No data* (screenshot at 11 s; threshold 6 s) → Last Will `device/online = 0` at **12:43:36, 45 s** after the last status (keep-alive 30 s × 1.5, as in T5 with the fake cane) → *Offline* → plugged back in: `device/online = 1` at 12:44:19, first status 12:44:20 with uptime 10 s → *Online* at once (the board's live `1` started a new session, so the restart's low uptime counted as current). Screenshots `real-02…04` in the same folder. This is the first real-hardware run of the T5 path; it goes in the results once moved into the repo.

- **12:55, real-board test prepared for a PR:** branch `stanley/test/real-esp32-mqtt` (from `main` at `3cb5335`), **uncommitted**: `tests/connectivity/stage3_real_esp32/` (sketch, `secrets.example.h`; the real `secrets.h` is there too but git-ignored, checked with `git check-ignore`), `.gitignore` line, `tests/connectivity/README.md` section, `tests/results/2026-12-02_real-esp32-mqtt/` (README, 4 screenshots, dashboard log from 12:40:54 only, so no fake-cane rows), T5 row in `tests/stage3_test_scenarios.md`. Extra finding from the log: after the fake cane stopped, the dashboard accepted the real board on its second on-time status (12:40:57), the "lost `1`" restart rule working on real hardware. Stanley commits, pushes and opens the PR (commit message and PR text in chat). Stale git lock files moved to `.git/stale-*` (deleting isn't allowed in this session); safe to delete.

### Wed 2 Dec, evening: questions after the test session (not meeting decisions)

- **IMU:** a friend's BNO055 can't be borrowed (it's soldered into his project), so if the ground classifier is chosen we **buy an MPU6050** (pick a listing with pins already soldered). *Superseded 3 Dec: no MPU6050 seller worked out, so we borrow a BNO055 after all.*
- **Platform/station identification:** kept **out of Stage 3**. Hardware-only options inside stations need tags or beacons, and KAI is strict about installing anything.
- **Next stage (no installation at KAI), proposed, not agreed:** a phone app next to the cane that **combines several sources** instead of trusting one:
  - *Which station*: phone GPS, plus counting train stops with the phone's motion sensor on a known route, plus the in-train "next station" announcement.
  - *Which platform*: reading the existing "Jalur N" signs (on-device text recognition on the phone, limited to that station's platform numbers), plus listening to platform announcements, plus the usual platform for the chosen train from the schedule, plus the barometer for which floor.
  - Agreeing sources raise confidence; disagreement gives "unsure" (the same rule as the cane's UNKNOWN).
  - Later, if needed: a Wi-Fi fingerprinting pilot at the user's 2–3 regular stations. Avoid: sign reading on the ESP32-CAM, step tracking alone, surveying all stations.
  - Check first: KAI's rules on cameras and data collection inside stations, and whether usable schedule/platform data exists.
  - Effort/reward ratings for these are estimates, not tested.

- **All station/platform identification ideas below are for Stage 4** (Stanley, 2 Dec 22:22). Stage 3 continues without them.
- **Wi-Fi fingerprinting is the team's preferred next-stage direction** (Stanley, 2 Dec 22:16; Android/Samsung, not iOS). Proposed supporting sources (not agreed):
  - **The cane's own ESP32 can scan Wi-Fi** (no throttling, unlike Android's 4 scans per 2 min in the foreground), so the cane and the phone can both collect fingerprints.
  - Step and turn tracking (PDR) fills the gaps between scans; a magnetometer (magnetic-field fingerprint) separates spots with similar Wi-Fi; barometer = floor; GPS/cell = which station's map to load; sign reading and announcements = known-position checkpoints that also add fresh labelled samples.
  - Locating a fingerprint is an ML classification task (RSSI vector → zone), e.g. kNN or random forest in scikit-learn: fits the SIC ML theme.
  - Risks to test: too few fixed networks on platforms; passengers' moving phone hotspots (keep only networks seen on several visits); rush-hour crowds weakening signals; networks changing over time; phone vs ESP32 signal differences.
  - First check (proposed): on a commute, scan each platform with WiFiAnalyzer (Android) and count the fixed networks.

- **Widening the fingerprint (Stanley's idea, 2 Dec 22:20), proposed:** one combined "radio + sensor" fingerprint instead of Wi-Fi alone, so no single network decides. In order of effort: Wi-Fi 2.4 + 5 GHz (every access point counted separately), Bluetooth LE from fixed devices, the phone's serving and neighbouring cell towers with their strengths, magnetic field, barometer; later and optional: FM radio strength, a cheap USB SDR for raw spectrum power. All of it goes into one feature vector for one classifier ("not seen" = a floor value such as −100 dBm), and a short sequence of fingerprints while walking is used instead of one snapshot.
  - Wording for the report: "multi-source RF fingerprinting" / "signals of opportunity", **not "SIGINT"** (SIGINT means intercepting communications).
  - Rule: read only signal strength and the public broadcast IDs; never capture packet contents (interception is illegal in Indonesia under the ITE law).

### Wed 2 Dec meeting: decisions (reported by Stanley at 22:30)

- **Core model: both.** Ground classifier (HC-SR04 + IMU; MPU6050 at the time, BNO055 from 3 Dec) **and** guiding-block camera (ESP32-CAM + Edge Impulse). Still open: which one we keep if time runs short. The camera model's owner: Stanley (he trains both).
- **OLED:** a friend lent a soldering iron, so we solder the OLED we have (no new OLED to buy). The MPU6050 can also come without pins, but a pre-soldered one is still simpler.
- **C3 v5:** not discussed yet; it still needs Gebi and Kezia.
- **PR for the real ESP32 test:** branch `stanley/test/real-esp32-mqtt` pushed (81161ec), PR opened by Stanley.
- **Budgeting sheet (updated 22:30):** both Wed orders counted, rows marked "To order". Most we spend = 126,502 paid + 50,480 ground + 13,000 camera + about 50,000 shipping ≈ Rp240k, about Rp760k left.
- Not yet reported: pin map (C1), acceptance criteria and latency rule, D3 data/feature choices, SOS rules, mounting/recording plan for Thu 3 – Sat 5.

- **Team split agreed (Stanley, 2 Dec 22:49):**
  - **Stanley:** receives the parts and does the wiring; **trains both AI models** (ground classifier and camera); connectivity and dashboard as before.
  - **Gebi and Kezia:** video, copywriting and editing.
  - **William:** firmware and the LLM companion in the dashboard.
  - **Gebi:** soldering (iron borrowed from a friend; she's a beginner) on **Fri 4 Dec**.
  - **Plan:** Thu 3 Dec Stanley wires everything → Fri 4 Gebi solders and finishes → **Sat 5 Dec: video and data collection at 5 stations.**
- **HC-SR04: Gebi has her own** (pins already soldered; board marked "Trig/Rx/SCL, Echo/Tx/SDA", so likely the newer multi-mode version, to check). Not buying one; sheet updated.
- Still to order (as of 2 Dec night): MPU6050, HC-SR04 bracket, ESP32-CAM case. *3 Dec: bracket and case ordered; BNO055 borrowed instead of the MPU6050.*

- **Shopee search for Thu delivery (2 Dec 23:10), shortlist given to Stanley; he buys:**
  - MPU6050, **pins soldered**: shop 3ycell, Tangerang Selatan, Rp45.000 (variant "Pin tersolder"), Instant (~48 min), 14 in stock. https://shopee.co.id/(pilih-varian)-MPU-6050-GY-521-Sensor-i.218363559.55951510801
  - Alternative bundle, one shipment, **arrives tomorrow if ordered before Thu 09:00**: Automation All (Star+, Kab. Tangerang) MPU6050 Rp37.000 **unsoldered** https://shopee.co.id/GY-521-MPU6050-MPU-6050-3-Axis-Accelerometer-Gyroscope-Gyro-Arduino-i.3614320.33174967 + bracket Rp7.000 https://shopee.co.id/Dudukan-Ultrasonic-sensor-holder-hc-sr04-mounting-bracket-i.3614320.1775598647
  - ESP32-CAM case: nothing arrives by Sat; best fit "CASE ESP32 CAM DAN SHIELD PROGRAMER" (Bandung, 2–3 days, about Rp22–29k, 1RB+ sold) https://shopee.co.id/CASE-ESP32-CAM-DAN-SHIELD-PROGRAMER-BOX-HOUSING-MOUNTING-CASING-ESP-CAM-i.62956347.19592195882
  - Sheet prices to update once he has paid.

- **Tokopedia alternatives (2 Dec 23:15; Stanley prefers not to use the Shopee sellers):** none offer pre-soldered pins. Same Day (estimate shown for a Jakarta Pusat address, "besok, maks. 22:00"): electronic link, Jakarta Utara, list Rp29.000, shop 4.9 (788) https://www.tokopedia.com/electroniclink/mpu6050-sensor-accelerometer-gyroscope ; DA Electronics, Kab. Bekasi, list Rp32.000, shop 4.7 (7.2k), 100+ sold https://www.tokopedia.com/daelectronics/gy-521-mpu-6050-3-axis-accelerometer-gyroscope-sensor-gy521-mpu6050 . Nearer but no Same Day: Bintang Esok Tech, Kab. Tangerang, Rp34.000, COD, Standard "besok – 5 Dec". Logged-out prices showed Rp25.000 off every listing (likely a promo for new accounts); check at checkout.

### Thu 3 Dec

- **IMU: borrowing the friend's BNO055** (pins already soldered). The Shopee seller of a soldered MPU6050 didn't reply, so no MPU6050 is bought (sheet updated 09:30).
- **Firmware impact (for William, today):** his Stage 3 logging firmware (`william/feat/stage3-sensor-logging`, also `stage3-ml-alerts`) reads the MPU6050 directly at I2C 0x68 (register 0x3B). The BNO055 sits at **0x28** (0x29 if ADR is high) with different registers, so the IMU reader must be swapped before Saturday's recording. Pins stay the same (SDA 21, SCL 22, shared with the OLED at 0x3C), so C1 doesn't change.
- **Proposed BNO055 settings:** IMU-only fusion mode (IMUPLUS: accelerometer + gyro, magnetometer off), so the steel and motors in stations and trains don't disturb it and no figure-8 calibration is needed. Log raw accel + gyro (same features as planned for the MPU6050) plus pitch/roll from the fusion as extra features.
- **The model will be trained on BNO055 data, so the final cane needs the BNO055 too:** borrow it until after the 11 Dec submission (video included), or retrain if it's swapped.
- **Ordered on Shopee, 3 Dec 09:33, Rp36.900 total:** HC-SR04 bracket Rp7.000 (Automation All, 4-hour delivery, so expected today) + ESP32-CAM case Rp28.500 (CNC Store Bandung, for camera + MB programmer, tilting stand, arrives 4–5 Dec). Shipping free with VIP; Rp1.900 service − Rp500 ShopeePay. Sheet updated: spent so far Rp126.502 + Rp36.900 = **Rp163.402**, about Rp836k left.

- **11:14, Arduin0 order arrived** (vibration modules ×2, female-female jumpers ×20, pin headers ×3, mini breadboards ×2, X4 box with screws); Budgeting sheet rows set to *Arrived*. 11:16: velcro (twentythree23_) arrived too, so the whole 30 Nov order is in. Still to come: HC-SR04 bracket (Automation All, due today), camera case (4–5 Dec).

- **12:33:** the **OLED now has 4 header pins soldered** (done by Gebi). The **BNO055 arrives Fri 4 Dec** (Kezia brings it), so today's wiring is everything except the IMU; the BNO055 and its firmware get tested on Friday, the day before recording.
- **Box layout (decided 11:19):** the MB-102 breadboard (about 16.5 cm) doesn't fit the X4 box (12.5 cm); it stays for desk tests. In the box: the ESP32 loose, with female-female jumpers straight onto its pins; **mini Board A = hub** (5-pin header pieces: Row 2 L 3V3, Row 5 L + 5 R GND joined, Row 8 L SDA/D21, Row 11 L SCL/D22, Row 14 L 5V/VIN; rows counted 1–17 from the marker dot, "L"/"R" = the 5 holes left/right of the gap); **Board B** for the SOS button, buzzer and resistors.

- **12:42, Gebi's HC-SR04 is with Stanley.** Back of the board: mode pads M1/M2 with a table (GPIO / IIC / UART / 1-WIRE); the R2 (M1) and R3 (M2) resistor spots are **empty**, so it's in **GPIO mode** = normal Trig/Echo, as the firmware expects. This "multi-mode" HC-SR04 type usually runs on 3–5.5 V (not checked against a datasheet), so the plan is to **power it from 3.3 V** (hub Row 2 L) with **no voltage divider**. (Later, 4 Dec: this stays provisional, because the Echo-high voltage wasn't measured; Gebi's C1 check.) If readings are missing or short-ranged at 3.3 V, switch to 5 V (VIN) plus a divider on Echo. Wiring: Vcc → 3V3 hub, Gnd → GND hub, Trig → GPIO 26, Echo → GPIO 27 (William's config), 40 cm female-female jumpers straight onto the ESP32 pins.

### Fri 4 Dec

- **10:26–10:44, BNO055:** Kezia brought the borrowed IMU. It's a BNO055 module (BOOT, PS1, PS2, BL-IND, RST / VCC, GND, SCL, SDA, INT; 3.3 V regulator and level shifters on board), but **soldered onto a perfboard with its owner's Seeed XIAO ESP32-C3**, battery switch and antenna. Options looked at: solder tap wires and keep the XIAO in download mode, or reprogram the XIAO to send pitch/roll over ESP-NOW; both need changes to someone else's board. Chosen: **buy an MPU6050 with pins soldered, same-day delivery**.
- **10:55:** `tests/bench/all_parts_test/` written (all parts in one sketch, finds an MPU6050 at 0x68/0x69 or a BNO055 at 0x28/0x29 by itself). Syntax-checked only by Claude; compiled and run by Stanley.
- **11:09–11:24, ESP32-CAM:** see *Current state*.
- **11:36–11:47, MPU6050:** GY-521 arrived (header pins soldered). Wired with 4 jumpers: VCC → 3V3 rail, GND → −, SCL → OLED's SCL column (yellow → D22), SDA → OLED's SDA column (white → D21); XDA, XCL, AD0, INT empty. `all_parts_test`: `imu=MPU6050`, pitch/roll follow the module; Stanley reports distance, near-alert pulses, button, buzzer and vibration all working together. Excerpt and details: `tests/results/2026-12-04_all-parts-mpu6050/`.
- **Handover doc for Gebi:** `tests/bench/WIRING.md`.
- **16:49, William's review of PR #23:** before merging, either record the measured Echo-high voltage of this HC-SR04, or mark Echo → GPIO 27 (no divider) as **provisional pending Gebi's C1 check**. The hardware is with Gebi, so it's marked provisional (WIRING.md, both results READMEs, §7). Also: PR title and summary to include the MPU6050 run. **C2:** William agrees on about **3.5 kHz** for this buzzer with a distinct pulse pattern per alert. William continues the MPU6050 work in #18/#19 and aligns training and inference features with D3 before recording.

### Sat 5 Dec: recording plan (Proposed, revised 03:20; needs the team's OK this morning)

Classes (Stanley, 5 Dec 03:03): **F1** ground classifier (HC-SR04 + MPU6050): *safe floor* / *edge* (stairs; the platform gap is **not** recorded) / *obstacle ahead* (pillar, bench, a teammate standing in). **F5** guiding blocks (camera): *plain floor* / *line block* / *warning block* / **train crossing** (4th class, **agreed by all four on 8 Dec**).

**Changed at 03:10 (Stanley):** no laptop on a USB cable in a crowded station (trip and safety hazard), and no saving camera stills one by one from the web page. Instead:

- **F1 logging over Bluetooth to an Android phone (Oppo Reno 12):** the logging firmware also sends its CSV rows over classic Bluetooth; the app *Serial Bluetooth Terminal* (Kai Morich) saves them to a file, and three of its macro buttons send `1`/`2`/`3` (and `0` = no label) to the cane, which writes the label into each row. Firmware change is William's (or a draft for him to review); if *Sketch too big*, choose partition *Huge APP*. **Gate:** works in a 2-minute test at home (labels appear in the rows, file copies to the laptop) before leaving; otherwise F1 is recorded on the USB cable at a quiet place (academy or campus stairs), not at stations.
- **F5 camera:** (a) if we have a microSD card: a capture sketch on the ESP32-CAM saves one photo per second to the card, a new folder at each power-on, powered by the power bank; one folder = one class, written in the session log; tested at home before leaving. (b) Always: **phone video at cane height and angle**, 20–30 s per class, frames extracted later. Train mostly on phone frames; keep the real ESP32-CAM photos for the test set; the report says which images came from where. No microSD: a few ESP32-CAM web-page stills for the test set only, or buy a card on the way.
- **Safety (not negotiable):** never record *edge* near the platform edge or the train gap; edges = stair tops (stop one step before), kerbs, ramp ends. Train crossing: only while it's open to people, a spotter watching for trains, staff instructions first, never standing on the rails. Holder stays sighted; spotter within arm's reach; labeller (phone) right beside the holder. Ask station staff before filming; no strangers' faces.
- **Per station, about 60 min:** 0–10 staff OK, session log line, establishing shot · 10–30 F1 over Bluetooth (if the gate passed): safe floor 2 min, 10 obstacle approaches, 10 stair-top edge approaches · 30–45 F5: one ESP32-CAM folder + one phone clip per class present · 45–60 video B-roll, check the phone log has rows and labels, pack up. Rotate the holder each station.
- **Files:** Oppo log `S05-<station>-<nn>.txt`, one per session (new file after any reset); ESP32-CAM folders numbered per power-on; session log: ID, time, station, class or activity, holder, labeller, light/crowd. Copy everything to the laptop and Drive in the evening.
- **Bring:** cane (positions marked and photographed), charged power bank (2 ports: cane + ESP32-CAM) and cables, Oppo charged, ESP32-CAM + MB board + microSD, laptop (for the evening, not the platform), tape, cable ties, scissors.
- **Fallbacks:** Bluetooth fails → F1 on the cable at a quiet place (afternoon or Sun 6 Dec); camera sketch fails → phone video only; filming refused → next station.

### Sat 5 Dec: what came back from the stations (evening)

- **Camera (F5):** 25 ESP32-CAM folders (`Dataset/Photos_from_ESP32CAM/s005`–`s029`), **1,777 photos** (one 0-byte file, s029/img_0111). Automatic scan (`outputs/f5_tools/scan_photos.py`): 177 flagged blurry (bottom 10% sharpness), 132 near-duplicates, 1 broken. Review page for labelling: `Dataset/f5_review.html` (exports `f5_labels.csv`). Gaps: warning blocks look scarce; a few folders mix classes (s012, s013, s025, s026); some photos show strangers' faces (drop them).
- **Ground classifier (F1), Bluetooth logs:** 23 sessions in `Dataset/SerielMonitor_Log/` (a duplicate was deleted). **Each file holds only the last ~15 s of its session** (the app's Save writes the screen buffer, not the whole session): 2,559 rows in total (SAFE 1,127, EDGE 602, OBSTACLE 263, none 567). About 80% of rows have no echo (empty station, nothing within 4 m; sensor pointing forward), and OBSTACLE was often tapped before the obstacle was within 1 m. Label fixes: `Dataset/SerielMonitor_Log/label_corrections.csv` (07:49 session → SAFE; 08:14:54–08:14:59 → no label).
- **Decided (Stanley, 22:02):** finish the PRD MVP first (F1 + F5 + alerts + dashboard). Camera-based obstacle/edge detection (object detection, or a pre-trained person detector) only afterwards, if time allows; otherwise Stage 4. The camera stays on guiding blocks; the report explains how the warning block and the ground classifier back each other up.
- **Next:** (1) label F5 photos on the review page (folder notes from Stanley), split train/test **by folder**; (2) William: D3, keep no-echo rows as `echo_ok = 0`; (3) re-record F1 with the app's **Log** on (test: 2 min ≈ 1,000 rows), the HC-SR04 **tilted down** at the floor ~1 m ahead (Gebi), and the labelling rule (OBSTACLE within 1 m, EDGE within one step), at a quiet place.

### Sun 6 Dec: F5 labels final

- **Labels:** `Dataset/f5_labels_final.csv` (Stanley, 23:21), checked on review page v2 (unlabelled photos pre-filled from neighbours, isolated labels flagged). 1,366 photos kept: line block 607, plain floor 364, warning block 244, train crossing 151; 411 dropped (blurry, near-duplicates, broken, faces, no floor visible).
- **Labelling rules:** label what is physically on the floor (Cilejit: a line block laid where a warning block belongs is labelled line block, noted for the report); mixed photos: warning block if dots are clearly visible in the lower half, otherwise the main pattern in the lower half.
- **Split by folder** (near-identical frames never in both): test = s007, s010, s017, s022, s027 (plain 66, line 81, warning 60, crossing 42; 13–28% per class); everything else train. Sorted copies: `Dataset/F5_sorted/{train,test}/<class>/`, with `manifest.csv` (source of every photo). Tools: `outputs/f5_tools/`.
- **Next:** upload to Edge Impulse (train/test kept as they are, no automatic split), train, check the confusion matrix.

### Mon 7 – Tue 8 Dec: models trained and handed off

- **F5 (camera), PR #25:** Edge Impulse version 5 "E2b" (MobileNetV1 0.25, 96×96 Squash, int8; ESP32 estimate 0.96 s per photo, 126 KB RAM). On 249 photos from 5 sessions never used in training: per photo 57.0% (warning 60%); **average of the last 3 photos 73.5%, warning 87%**. William reproduced it (8 Dec). Not yet run on the ESP32-CAM.
- **F1 (ground), PR #24, approved by William 8 Dec:** v2 = separate `echo_ok` / `imu_ok`, one feature path, prediction every row (stride 1), UNKNOWN on a rejected window. Leave-one-session-out: macro F1 0.68, edge recall 0.69 (a random split would show 0.86, misleading). Below the proposed bar; the guideline sets no minimum score. William integrated v2 into #19 (8 Dec).
- **Checks:** F5 blind label check 87% agreement; F1 nested test of 10 models: none reliably better than logistic regression. Details: `tests/results/2026-12-07_*` (in #24/#25).
- **F1 fix for Stage 4:** new recording with the HC-SR04 tilted down, longer mixed sessions (the forward-pointing sensor gave an echo on only 9% of edge rows).
- **Decided 8 Dec (all four):** `train_crossing` as F5's 4th class; F5 stays in Stage 3; the camera talks to the cane over **ESP-NOW** instead of UART (William builds it; bench test on the two boards still to do).

### Next steps after today

1. **Thu 3 Dec, Stanley (with Claude, step by step):** header pieces into Board A → ESP32 out of the big breadboard → OLED (after checking its labels) → HC-SR04 → vibration module → buzzer → SOS button → bench test on #19 (see *Current state*). Mark the bracket *Arrived* in the Budgeting sheet when it comes.
2. **Thu 3 Dec, William:** BNO055 firmware (I2C 0x28, IMU-only mode); Stanley flashes and tests it Friday once the BNO055 arrives.
3. **Fri 4 Dec:** BNO055 wired (4 wires to the hub) and tested; Gebi solders anything left and finishes the build on the cane (box below the grip, nothing across a joint); short pilot recording if ready.
4. **Before Sat 5 Dec:** settle D3 (§12; no training data before it), how data is logged at the stations (laptop over USB or MQTT over a hotspot), how the camera saves photos (Android hotspot or microSD), which 5 stations, and permission.
5. **Stanley:** post `CONTRACT CHANGE C3` (v5 + room for both models' classes) for Gebi and Kezia.
6. **Commit this brief** so agents working from the repo see it (Stanley runs it; commit message below):
   ```bash
   git switch main && git pull
   git switch -c stanley/docs/stage3-after-wed
   cp ../outputs/STAGE3.md STAGE3.md
   git add STAGE3.md && git commit -m "docs(repo): update Stage 3 brief after Wed 2 Dec decisions"
   git push -u origin stanley/docs/stage3-after-wed
   ```

### Other open threads

- **PRD (Google Doc):** updated 3 Dec 09:55 to match this brief: both models (F5 now Must), BNO055, the 3 Dec order and Rp163.402 total, the new roles, the timeline to the Fri 11 Dec deadline (Thu wiring → Fri soldering → Sat 5 stations), Stage 4 note on station/platform identification, risks and open questions. Still for a person to do in the doc: tick the two answered open questions (model, deadline; the checkboxes can't be ticked through the API) and update the architecture image if it still shows the MPU6050. Its test numbering (T4–T9) still differs from `tests/stage3_test_scenarios.md`.
- Budgeting sheet: updated 3 Dec 09:40, matching §7 (spent Rp163.402). Mark rows *Arrived* when parts come (only the cane is marked so far).
- `STATUS.md` (Stanley's section): update now that PR #15 is merged.
- Not decided: update the old Claude *Parts List* sheet, or leave it as an archive (§13).
- Git through the agent's VM: a `git fetch` there leaves `.git/objects/maintenance.lock` behind when deleting isn't allowed in that session. On 1 Dec it was moved to `.git/stale-maintenance-lock-20261201` (not tracked); Stanley can delete it.
