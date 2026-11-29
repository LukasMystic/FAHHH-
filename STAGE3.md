# STAGE3.md — Team FAHHH? · SIC Batch 8 Stage 3

The working brief for Stage 3, for the four of us **and** for any AI agent working for one of us. Read it after `AGENTS.md`.

> **Status: draft, 29 Nov 2026** (Stanley, with Claude). `AGENTS.md` is still the Stage 2 version; until the team agrees a new one, this file is the Stage 3 brief. Anything marked **Proposed** still needs all four 👍 (`AGENTS.md` §4). Agents: don't treat a Proposed item as decided.

---

## 1. Where we are

- Stage 2 was submitted at the end of October, and the team passed to **Stage 3: "AI: Crafting Thoughts for Machines"**.
- Stage 3 means building SENTRA for real, with a **machine-learning model** at its core, a Streamlit dashboard, a `.docx` report and a 3–7 minute `.mp4` video.
- We continue the Stage 2 theme (SENTRA, a smart white cane for blind and low-vision KRL passengers). The guideline allows this.
- **Submission date: still to confirm.** The plan below assumes Sat 12 Dec, with Sun 13 Dec as buffer.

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

## 3. Scope (Proposed)

| ID | Feature | Priority |
|---|---|---|
| F1 | Ground classifier: HC-SR04 + MPU6050 → *Safe floor* / *Edge or step down* / *Obstacle ahead*, trained in scikit-learn, running on the ESP32 | Must |
| F2 | Alerts driven by the prediction: vibration, buzzer, OLED | Must |
| F3 | SOS button (3 s hold) | Must |
| F4 | Streamlit companion dashboard, with simulation mode | Must |
| F5 | Guiding-block checkpoints: ESP32-CAM classifies *plain floor* / *line block* / *warning block* (Edge Impulse), sends the class to the ESP32 over UART | Should |
| F6 | LLM assistant, on the dashboard only, never on the cane | Could |
| — | RFID station checkpoints | Won't: needs KAI Commuter to install tags, and breaks the carried-by-the-user rule. It was a Wokwi stand-in in Stage 2 |
| — | Train beacon (BLE) | Won't |
| — | Trial inside a real KRL station | Won't |

**Cut-off rule:** F5 and F6 start only once F1–F4 work. If either isn't working reliably by **Tue 8 Dec**, it moves to future work in the report.

## 4. Decisions and confirmations so far

| Date | What | Status |
|---|---|---|
| 29 Nov | The committee confirmed we may use the **HiveMQ public broker** (`broker.hivemq.com:8883`, TLS) | Confirmed by the committee |
| 29 Nov | RFID checkpoints dropped; the guiding-block camera (F5) is the real version of that idea | Proposed |
| 29 Nov | LLM assistant: dashboard only, built only if the core works by Tue 8 Dec | Proposed |
| 29 Nov | No public dataset for the ground model; we record our own (the guideline requires it) | Proposed |
| 29 Nov | The kit has no HC-SR04 and no ESP32-CAM programmer, so both go on the buy list | Fact (see §6) |

## 5. How it works

```
Sensors (HC-SR04, MPU6050) ──► ESP32: ground classifier ──► vibration / buzzer / OLED
ESP32-CAM (F5) ──UART──────────►      │  SOS button
                                      ▼
                     MQTT (TLS) ► HiveMQ public broker ► Streamlit dashboard (companion)
                                                         ├─ CSV log, history chart, simulation mode
                                                         └─ LLM assistant (F6, optional)
```

- Every alert is decided **on the cane**; the network only carries copies (same rule as Stage 2).
- **Public broker:** anyone can read or publish on our topics. Messages carry only the device ID and readings, **never names**. The dashboard ignores and counts invalid messages, as in Stage 2.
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

## 7. Parts to buy

All 15 are now sure buys. Prices are from Tokopedia on 29 Nov; some are promos, so check at checkout. **Order by Mon 30 Nov.** Full list with links: the *SENTRA Stage 3 Parts List* sheet (§13).

| # | Part | Qty | Feature | Subtotal |
|---|---|---|---|---|
| 1 | MPU6050 (GY-521) | 1 | F1 | Rp28.800 |
| 2 | Vibration motor module, 5 V (one spare) | 2 | F2 | Rp29.000 |
| 3 | Power bank Robot RT07 5000 mAh (**USB-A output**) | 1 | P | Rp114.400 |
| 4 | Jumper wires 40 cm female-female, pack of 40 | 1 | P, F5 | Rp16.400 |
| 5 | Jumper wires 40 cm male-female, pack of 40 | 1 | P | Rp16.400 |
| 6 | Mini breadboard SYB-170 | 2 | P | Rp9.000 |
| 7 | Folding white cane GEA FS-936L | 1 | P | Rp85.000 |
| 8 | Project box X4 (12.5 × 8.5 × 5 cm) | 1 | P | Rp6.500 |
| 9 | HC-SR04 mounting bracket | 1 | F1 | Rp4.500 |
| 10 | ESP32-CAM case (3D printed, made to order, showed 5 Dec) | 1 | F5 | Rp13.000 |
| 11 | Double-sided foam tape | 1 | P | Rp10.500 |
| 12 | Cable ties 20 cm, pack of 100 | 1 | P | Rp4.000 |
| 13 | Velcro straps 12 × 180 mm | 10 | P, F5 | Rp48.500 |
| 14 | **HC-SR04** ultrasonic sensor (not in the kit) | 1 | F1 | Rp20.100 |
| 15 | **ESP32-CAM-MB programmer** (not in the kit) | 1 | F5 | Rp23.900 |
| | **Total** | | | **Rp430.000** |

With about Rp50.000 for shipping and fees: **about Rp480.000**, under half the Rp1.000.000 limit. (P = physical build.)

Wiring notes: the HC-SR04 echo pin is 5 V, so use a resistor divider into the ESP32. The ESP32-CAM takes 5 V and ground from the ESP32's 5 V pin, plus two UART wires.

## 8. Dataset plan (Proposed)

- **What's needed first:** the "recording rig" only. That's the demo cane, the HC-SR04 on its bracket and the MPU6050, both at their **final** position and angle, plus the ESP32 with a logging sketch and a USB cable to a laptop. Box, alerts, MQTT and dashboard are **not** needed for recording.
- **Rule:** once we record, the HC-SR04 and MPU6050 don't move until the demo. If one moves, we record again.
- **How:** the ESP32 prints one CSV line about 8 times a second (time, distance, ax/ay/az, gx/gy/gz, pitch, roll). A laptop script adds the label and a session ID. The labeller holds `1` safe floor · `2` edge or step down · `3` obstacle ahead · no key = in between (dropped).
- **People per session:** holder (sweeps like a cane user), labeller (laptop), spotter (safety at stairs). Rotate the holder.
- **Class rules:** edge = the tip is within one step of a drop; obstacle = something within about 1 m in the path. The rule matters less than everyone using the same one.
- **Amount, per person per place:** 2 min of safe floor, 10 edge approaches, 10 obstacle approaches (about 12 min). 3 people × 2 places is about 70 min of recording, far above the 150-row minimum.
- **Sessions:** pilot Wed 2 Dec (about 1 h) · main Thu 3 Dec (2–3 h) · top-up Sat 5 Dec (1 h, only for the weakest class).
- **Evaluation:** split by session (test on whole sessions the model never saw). Balance classes when training. Keep a session log (ID, date, place, holder, notes) and film a minute of each session.
- **Before the parts arrive:** build the training pipeline on a fake CSV with the real column names. That fake data never goes in the report.
- **Camera (F5):** public guiding-block sets on Roboflow can start the Edge Impulse project, but their labels don't match ours. Add our own photos taken at the camera's mounted angle, and say in the report which images came from where.

## 9. Timeline (Proposed)

| When | What |
|---|---|
| Sun 29 – Mon 30 Nov | Agree scope and roles; order parts (by Mon) |
| Mon 30 Nov – Wed 2 Dec | Breadboard tests, firmware port and logging sketch; dashboard skeleton with simulation mode; training pipeline on fake data |
| Tue 1 – Wed 2 Dec | Parts arrive; mount the sensors on the cane |
| Wed 2 – Sat 5 Dec | Record data (pilot, main, top-up); train and evaluate |
| Sun 6 – Tue 8 Dec | Model on the ESP32, alerts, MQTT to Streamlit. **Tue 8 Dec cut-off** for F5 and F6 |
| Wed 9 – Thu 10 Dec | Test runs and evidence |
| Fri 11 – Sat 12 Dec | Report and video; submit (date to confirm) |
| Sun 13 Dec | Buffer |

## 10. Roles (Proposed, needs all four)

| Person | Stage 3 role | Owns |
|---|---|---|
| Kezia | Report, video and data sessions | `.docx` report, video, problem framing; schedules the recording sessions and keeps the session log |
| Gebi | Hardware and mounting | Wiring, box and cane mounting, power, camera mount; wiring photos |
| William | Firmware and on-device model | Sensor reading, logging sketch, model on the ESP32, alert patterns, UART from the camera |
| Stanley | Dashboard, testing and DevOps | MQTT, Streamlit dashboard and simulation mode, test runs and evidence, repo |
| To agree | Model training | Proposal: Stanley builds the pipeline and metrics; William deploys the result |
| To agree | Camera model (F5) | Edge Impulse project, if F5 goes ahead |

## 11. MQTT contract change needed (C3)

The Stage 3 status message needs `predicted_class` and `confidence`. Stage 2's station fields (`station`, `dest`, `train_near`) go away. That is a change to `contracts/C3_mqtt.md`: it needs a `CONTRACT CHANGE C3` post and a 👍 from all four (`AGENTS.md` §5).

## 12. Open questions

- [ ] Exact Stage 3 submission date
- [ ] All four agree on the scope, especially F5 replacing RFID
- [ ] All four agree on the roles, including who trains the model
- [ ] Who orders the parts, and how we split the cost
- [ ] The success targets in the PRD
- [ ] If F6 goes ahead: Gemini free tier or a local model (Ollama)
- [ ] Who drafts the C3 change
- [ ] Where we record the dataset, and whether we need permission anywhere

## 13. Links

| What | Where |
|---|---|
| PRD | *SENTRA Stage 3 PRD*, Claude doc: https://claude.ai/artifact/2DY4u1NQzcbTvCvwXXz33N |
| Parts list | *SENTRA Stage 3 Parts List*, Claude sheet: https://claude.ai/artifact/Q9xSabvydpqM5aPUNQeuji |
| Diagrams | Miro board *SIC 8: FAHHH?*, frames *Feature List*, *IoT we need to buy*, *PRD*, *ERD*, *DFD* |
| Guideline | `../Study Case Guideline Stage 3 - SIC 8 + LLM.pdf` |

The two Claude links open only for people Stanley has shared them with.
