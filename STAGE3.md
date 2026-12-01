# STAGE3.md — Team FAHHH? · SIC Batch 8 Stage 3

The working brief for Stage 3, for the four of us **and** for any AI agent working for one of us. Read it after `AGENTS.md`.

> **Status: working draft, updated Mon 30 Nov 2026, 22:30 WIB** (Stanley, with Claude). `AGENTS.md` is still the Stage 2 version; until the team agrees a new one, this file is the Stage 3 brief. Scope, roles, the parts plan and the timeline were **agreed by all four on 30 Nov**. Anything still marked **Proposed** needs all four 👍 (`AGENTS.md` §4); agents: don't treat it as decided.
>
> **§14 is the live working context** (Stanley's rule, 30 Nov): whoever works on SENTRA, human or agent, reads it first and updates it after every step.

---

## 1. Where we are

- Stage 2 was submitted at the end of October, and the team passed to **Stage 3: "AI: Crafting Thoughts for Machines"**.
- Stage 3 means building SENTRA for real, with a **machine-learning model** at its core, a Streamlit dashboard, a `.docx` report and a 3–7 minute `.mp4` video.
- We continue the Stage 2 theme (SENTRA, a smart white cane for blind and low-vision KRL passengers). The guideline allows this.
- **Open until Wed 2 Dec:** which model is the core of Stage 3: the **ground classifier** (HC-SR04 + MPU6050, which we have to buy) or the **guiding-block camera** (ESP32-CAM, already in the kit). Until then we only buy parts that both need (§7) and work on what both need (§9).
- **Done so far (30 Nov):** scope, roles, parts plan and timeline agreed by all four. The buy-now parts were ordered and paid on Shopee (Rp126.502, split four ways; §7). The Streamlit dashboard (F4) is **implemented but not merged**: PR #15 is in review, and it has only been tested with the fake cane, not the real one (§14).
- **Until Wed 2 Dec**, Stanley and William cover Gebi's and Kezia's parts (§9). Kezia writes the report section by section from Tue 1 Dec.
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

## 3. Scope (agreed 30 Nov; to finalise Wed 2 Dec)

All four agreed this scope on 30 Nov (§4). Three things in it are still **pending** until all four agree on Wed 2 Dec: which model is the core (F1 or F5), the priorities that follow from that choice, and the acceptance criteria (§12).

| ID | Feature | Priority |
|---|---|---|
| F1 | Ground classifier: HC-SR04 + MPU6050 → *Safe floor* / *Edge or step down* / *Obstacle ahead*, trained in scikit-learn, running on the ESP32 | Must, **if chosen on Wed 2 Dec** |
| F2 | Alerts driven by the prediction: vibration, buzzer, OLED | Must |
| F3 | SOS button (3 s hold); what is agreed and what is pending: §11 | Must |
| F4 | Streamlit companion dashboard, with simulation mode | Must |
| F5 | Guiding-block checkpoints: ESP32-CAM classifies *plain floor* / *line block* / *warning block* (Edge Impulse), sends the class to the ESP32 over UART | Should; **Must if chosen on Wed 2 Dec** |
| F6 | LLM assistant, on the dashboard only, never on the cane | Could |
| — | RFID station checkpoints | Won't: needs KAI Commuter to install tags, and breaks the carried-by-the-user rule. It was a Wokwi stand-in in Stage 2 |
| — | Train beacon (BLE) | Won't |
| — | Trial inside a real KRL station | Won't |

**Cut-off rule:** F5 and F6 start only once F1–F4 work. If either isn't working reliably by **Tue 8 Dec**, it moves to future work in the report.

**Pending, to decide Wed 2 Dec:** the table above is the ground-classifier version. If the team picks the guiding-block camera instead (kit only, nothing to buy for the model), F5 becomes the Must core and F1 drops or moves to future work. F2–F4 stay the same either way.

## 4. Decisions and confirmations so far

| Date | What | Status |
|---|---|---|
| 29 Nov | The committee confirmed we may use the **HiveMQ public broker** (`broker.hivemq.com:8883`, TLS) | Confirmed by the committee |
| 29 Nov | RFID checkpoints dropped; the guiding-block camera (F5) is the real version of that idea | Agreed 30 Nov |
| 29 Nov | LLM assistant: dashboard only, built only if the core works by Tue 8 Dec | Agreed 30 Nov |
| 29 Nov | No public dataset for the ground model; we record our own (the guideline requires it) | Agreed 30 Nov |
| 29 Nov | The kit has no HC-SR04 and no ESP32-CAM programmer, so both go on the buy list | Fact (see §6) |
| 30 Nov | Scope, roles, parts plan and timeline: 👍 from William, Gebi and Kezia. Gebi and Kezia: Stanley and William take over their parts until Wed 2 Dec. Kezia: the timeline changes so she writes the report section by section, not in the last two days | **Agreed by all four** |
| 30 Nov | Which model is the core (ground classifier or guiding-block camera) | **Open: the team decides Wed 2 Dec** |
| 30 Nov | Buy only what both models need now; the model's own parts after Wed 2 Dec, with Instant or Same Day delivery | Agreed. Buy-now order paid 30 Nov: Rp126.502, split four ways (§7) |
| 30 Nov | Streamlit dashboard (F4) built; T5, T8 and T9 passed with the fake cane | **Implemented, in review (PR #15), not merged.** Not yet tested with the real cane |
| 30 Nov | **Submission deadline is Fri 11 Dec** (the committee). The last two days of the timeline move one day earlier and the Sun 13 Dec buffer is gone (§9) | Deadline: committee. New dates: Stanley to post in the group |
| 30 Nov | William's PR #15 review: merge as the Stage 3 dashboard MVP after four fixes, no major refactoring; C3 v5 stays a draft until the team agrees | Fixes in progress (§14) |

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
- **Dashboard (F4), implemented 30 Nov, in review (PR #15), not merged:** `dashboard/app.py` (how to run it: `dashboard/README.md`). It reads the C3 v5 **draft** (§11) and works with either model: only the class names change (`--preset ground` or `--preset paving`). Tested with the fake cane, not the real one: `tests/results/2026-11-30_dashboard-stage3/`. PR #15; William's review fixes: §14.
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

**After Wed 2 Dec, only the chosen model's parts** (Instant or Same Day delivery):

| If | Part | Price, where |
|---|---|---|
| Ground classifier | HC-SR04 | Rp17.180, Arduin0 (Shopee search, 30 Nov) |
| Ground classifier | MPU6050 (GY-521) | Rp28.800, Tokopedia 29 Nov (Arduin0 asks Rp62.992) |
| Ground classifier | HC-SR04 mounting bracket | Rp4.500, Tokopedia 29 Nov |
| Camera | ESP32-CAM-MB programmer (optional: the ESP32 dev board can flash the camera) | Rp29.129, Arduin0 |
| Camera | ESP32-CAM case, 3D printed to order (takes a few days) | Rp13.000, Tokopedia 29 Nov |

Ground Rp50.480 or camera Rp42.129, plus about Rp50.000 shipping and fees. **Most we spend: about Rp227.000** (paid order + ground parts + shipping), under a quarter of the Rp1.000.000 limit.

**Shopee lessons (30 Nov):** a search result shows the cheapest option's price, so always check the selected option on the product page (a Rp34.141 "cane" was only its tip light; the Rp6.500 "10 m" velcro was the 1 m option). Shopee blocks automated browsing after a few product pages with a verification page: agents stop there and never get around it.

Wiring notes: the HC-SR04 echo pin is 5 V, so use a resistor divider into the ESP32. The ESP32-CAM takes 5 V and ground from the ESP32's 5 V pin, plus two UART wires. The jumper wires are female-female: push a pin snapped off the header strip into one end to get a male end for the breadboard.

## 8. Dataset plan (Proposed)

- **What's needed first:** the "recording rig" only. That's the demo cane, the HC-SR04 on its bracket and the MPU6050, both at their **final** position and angle, plus the ESP32 with a logging sketch and a USB cable to a laptop. Box, alerts, MQTT and dashboard are **not** needed for recording.
- **Rule:** once we record, the HC-SR04 and MPU6050 don't move until the demo. If one moves, we record again.
- **How:** the ESP32 prints one CSV line about 8 times a second (time, distance, ax/ay/az, gx/gy/gz, pitch, roll). A laptop script adds the label and a session ID. The labeller holds `1` safe floor · `2` edge or step down · `3` obstacle ahead · no key = in between (dropped).
- **People per session:** holder (sweeps like a cane user), labeller (laptop), spotter (safety at stairs). Rotate the holder.
- **Class rules:** edge = the tip is within one step of a drop; obstacle = something within about 1 m in the path. The rule matters less than everyone using the same one.
- **Amount, per person per place:** 2 min of safe floor, 10 edge approaches, 10 obstacle approaches (about 12 min). 3 people × 2 places is about 70 min of recording, far above the 150-row minimum.
- **Sessions:** pilot, main session (2–3 h) and top-up (1 h, only for the weakest class), Thu 3 – Sat 5 Dec, after the sensors are mounted on Thu 3 Dec (§9).
- **Evaluation (pending, Wed 2 Dec):** split by session (test on whole sessions the model never saw). Balance classes when training. Keep a session log (ID, date, place, holder, notes) and film a minute of each session.
- **Before the parts arrive:** build the training pipeline on a fake CSV with the real column names. That fake data never goes in the report.
- **Camera (F5):** public guiding-block sets on Roboflow can start the Edge Impulse project, but their labels don't match ours. Add our own photos taken at the camera's mounted angle, and say in the report which images came from where.

## 9. Timeline (agreed 30 Nov; end moved to the Fri 11 Dec deadline)

Same as the PRD (§13), except the end: the committee set the deadline to Fri 11 Dec, so the last two days moved one day earlier and the buffer day is gone. The PRD still needs the same change.

| When | What | Who |
|---|---|---|
| Mon 30 Nov | Scope, roles and parts plan agreed by all four. Buy-now parts ordered on Shopee. Dashboard built (PR #15, in review) | All four; Stanley |
| Mon 30 Nov – Wed 2 Dec | Stanley and William cover Gebi's and Kezia's parts (below) | Stanley, William |
| From Tue 1 Dec | Report written section by section: introduction, background and problem first, methods as the design settles, results after testing | Kezia |
| Wed 2 Dec | Pick the core model and order its parts (Instant or Same Day) | All four |
| Thu 3 Dec | Mount the sensors or the camera on the cane at their final position | Gebi, William |
| Thu 3 – Sat 5 Dec | Record data (pilot, main session, top-up), then train and evaluate | Everyone records; Stanley trains, William deploys |
| Sun 6 – Tue 8 Dec | Model on the ESP32, alerts, MQTT to the dashboard. **Tue 8 Dec: cut-off** for F5 and F6 | William, Gebi, Stanley |
| Wed 9 – Thu 10 Dec | Test runs on video, with Serial logs and dashboard screenshots; results go into the report. **Thu 10 Dec: Mentoring 4**, a last check before submitting | Stanley, Kezia |
| Thu 10 – Fri 11 Dec | Finish the report and the video. Aim to submit Thu 10 Dec at night | Kezia, all four |
| **Fri 11 Dec** | **Deadline: submit the `.docx` and the `.mp4`.** No buffer day after it | Kezia |

### Until Wed 2 Dec: Stanley and William (agreed 30 Nov)

Both of us work remotely, and only Stanley has the kit, so each does what both models need, plus one quick test that gives the team evidence for Wednesday.

**Stanley (has the kit)**
1. **ESP32-CAM test (1–2 h):** flash the CameraWebServer example through the ESP32 dev board (no programmer needed) and take about 20 photos each of plain floor, line blocks and warning blocks at cane height and angle. Clear blocks in normal light: the camera is realistic. Blurry or washed out: a point for the ground classifier.
2. **Real ESP32 → HiveMQ → dashboard (1 h):** Stage 2 only ran this in Wokwi. A small sketch that sends C3 v5 draft messages over TLS; the dashboard should show *Online*.
3. **Breadboard the outputs both models use:** OLED with the class name, buzzer, an LED standing in for the vibration motor, the help button. Photos for the report.
4. **Draft the `CONTRACT CHANGE C3` post** (v5) with both class sets, ready for Wednesday.

**William (no hardware, in Wokwi)**
1. **Port the Stage 2 firmware to Stage 3:** remove the RFID reader, rotary knob and potentiometer; add the OLED and the C3 v5 draft message; keep-alive 30 s. Alerts follow a `predict()` function that returns a class and a confidence. For now it's a placeholder for testing the alerts only, never presented as the model. Later the scikit-learn model or the camera's class (over UART) plugs into the same function.
2. **Alert patterns per class** (buzzer, vibration, OLED).
3. **If the team leans towards the ground classifier:** the logging sketch (CSV over Serial, about 8 lines a second). Wokwi has both sensors.

**Together (one 30-minute call)**
- Agree the `predict()` interface and the alert patterns.
- Draft a new pin map **for Gebi to approve** (C1 is his): drop the RFID reader, rotary knob and potentiometer; OLED on I2C 21/22 with the MPU6050; a pin for the vibration motor; two pins for the camera's UART.
- Routine: William pushes to his branch, Stanley flashes the real board and sends back the Serial log. `secrets.h` stays on each laptop.

**Tuesday, if time:** the training pipeline on a fake CSV with the real column names (split by session, metrics, confusion matrix). The fake data never goes in the report.

## 10. Roles (agreed 30 Nov)

| Person | Stage 3 role | Owns |
|---|---|---|
| Kezia | Report, video and data sessions | `.docx` report, video, problem framing; schedules the recording sessions and keeps the session log; writes the report section by section from 1 Dec, starting with the introduction |
| Gebi | Hardware and mounting | Wiring, box and cane mounting, power, camera mount; wiring photos |
| William | Firmware and on-device model | Sensor reading, logging sketch, model on the ESP32, alert patterns, UART from the camera |
| Stanley | Dashboard, testing and DevOps | MQTT, Streamlit dashboard and simulation mode, test runs and evidence, repo |
| Stanley, William | Model training | Stanley builds the pipeline and metrics; William deploys the result |
| To decide Wed 2 Dec | Camera model (F5) | Edge Impulse project, if F5 goes ahead |

Until Wed 2 Dec, Stanley and William also cover Gebi's and Kezia's parts (§9).

## 11. MQTT contract change needed (C3)

The Stage 3 status message needs `predicted_class` and `confidence`. Stage 2's station fields (`station`, `dest`, `train_near`) go away. That is a change to `contracts/C3_mqtt.md`: it needs a `CONTRACT CHANGE C3` post and a 👍 from all four (`AGENTS.md` §5).

The **v5 draft** is written up in `dashboard/README.md` (the dashboard already reads it). Stanley posts `CONTRACT CHANGE C3` after Wed 2 Dec, once the class names are known.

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

Stanley's proposals go in the reply to William and the `CONTRACT CHANGE C3` post (§14). Until then the dashboard keeps v4's rule for help: the cane's `help` flag and `HELP_REQUEST` / `HELP_CLEARED` decide, and the newest message wins.

## 12. Open questions

- [ ] **Which model is the core (Wed 2 Dec):** ground classifier or guiding-block camera
- [ ] New pin map (C1, Gebi): see the proposal in §9
- [x] Submission deadline: Fri 11 Dec (the committee, 30 Nov)
- [x] Scope agreed by all four on 30 Nov, including F5 replacing RFID
- [x] Roles agreed on 30 Nov, including model training (Stanley: pipeline and metrics; William: deploys)
- [x] Parts: Stanley ordered and paid the buy-now parts on 30 Nov; the cost is split four ways and all shares are paid
- [ ] **Wed 2 Dec agenda** (William, PR #16 review): model selection, feature priorities, role ownership (who trains, who owns F5), acceptance criteria
- [ ] Acceptance criteria (pending): William proposes macro F1 ≥ 0.85 and EDGE recall ≥ 0.90 on sessions the model never saw (`schemas/SCHEMAS.md` §4). The PRD's 300 ms alert target conflicts with 3 matching predictions at 8 Hz (250–375 ms before inference and actuation): choose the sample rate and stabilisation together, then measure the real latency
- [ ] The success targets in the PRD (to match the acceptance criteria)
- [ ] If F6 goes ahead: Gemini free tier or a local model (Ollama)
- [x] Who drafts the C3 change: Stanley, after Wed 2 Dec
- [ ] C3 v5: topic versioning, low-confidence predictions, source of truth for emergencies (William's review, §11)
- [ ] Where we record the dataset, and whether we need permission anywhere

## 13. Links

| What | Where |
|---|---|
| PRD (team) | *PRD SENTRA*, Google Doc: https://docs.google.com/document/d/1YttctNzVZjDppsZ-Pv6Vgb-SqZdWZaCA4q6-UnUetVw/edit |
| Budget and parts (team) | *Budgeting*, Google Sheet, tab *Parts budget*: https://docs.google.com/spreadsheets/d/1-gk9uHfmxoEF9aENViStcW4bftMtUfF5ufin1_2BDsM/edit |
| Dashboard PR | PR #15 from `stanley/feat/streamlit-dashboard`, reviewer William |
| Earlier drafts (29 Nov, replaced by the two above) | Claude doc *SENTRA Stage 3 PRD*: https://claude.ai/artifact/2DY4u1NQzcbTvCvwXXz33N · Claude sheet *SENTRA Stage 3 Parts List* (Tokopedia plan): https://claude.ai/artifact/Q9xSabvydpqM5aPUNQeuji |
| Diagrams | Miro board *SIC 8: FAHHH?*, frames *Feature List*, *IoT we need to buy*, *PRD*, *ERD*, *DFD* |
| Guideline | `../Study Case Guideline Stage 3 - SIC 8 + LLM.pdf` |

The Claude links open only for people Stanley has shared them with.

## 14. Working context (live)

Where the work stands right now, so the next person or agent can pick it up without the chat. **Update this section after every step**; move finished items into the sections above.

**Last updated:** Mon 30 Nov 2026, 22:30 WIB, by Claude for Stanley. PR #15 fixes committed (`6a2dfe5`); this brief updated for William's PR #16 review (below).

### In progress: PR #16 review (William, 30 Nov)

PR #16 is this brief, on `stanley/docs/stage3-context`. William: merge as a working draft once these are fixed; proposed decisions stay pending until all four agree.

| # | William asked | State |
|---|---|---|
| 1 | Show the model choice as pending until Wed 2 Dec | Done in this copy: §1, §3 (F1/F5 *if chosen*, "Pending, to decide Wed 2 Dec"), §4, §10, §12 |
| 2 | Parts list matches the revised buying plan | Done: §7 is the Shopee order of 30 Nov and the after-Wednesday list; no old Tokopedia totals left. The committed version of PR #16 is from 29 Nov and still has them, so the new copy has to be committed |
| 3 | Dashboard implemented but pending review and testing | Done: §1, §4, §5, §9 |
| 4 | PRD, test scenarios and C3 v5 agree, especially on SOS | This brief: SOS table in §11. T7 and the C3 v5 draft in `dashboard/README.md`: one line each points to the pending items (PR #15 branch). **The team PRD (Google Doc) still needs the same changes** |
| — | Wed 2 Dec agenda: model, priorities, roles, acceptance criteria (latency target, dataset evaluation) | Added to §12 |

### Repo and branches

- Repo `LukasMystic/FAHHH-`. On Stanley's Mac: `~/Documents/Samsung Inovation Challenge/FAHHH-`; this file's working copy: `~/Documents/Samsung Inovation Challenge/outputs/STAGE3.md`.
- `stanley/feat/streamlit-dashboard` → **PR #15** (Stage 3 dashboard), reviewer William. Pushed: `2a31ea5` dashboard, `f01a9b1` client-ID and chart-gap fixes with T5/T8 results, `f168447` STATUS.md update. **Checked out now, with the review fixes uncommitted** (below).
- `stanley/docs/stage3-context` → this brief (`f9b8eb7`). The copy in `outputs/` is newer and **not committed yet** (commands below).
- Stanley commits, pushes and opens PRs himself. Agents only write the commit message and the PR text, in the chat.

### In progress: PR #15 review fixes (William, 30 Nov)

| # | William asked | State |
|---|---|---|
| 1 | Complete T9 and attach the evidence | **Done 30 Nov 22:14, pass.** *Ignored 4* from `--send-invalid`; the help check passed in the same run (*Emergency* from `HELP_REQUEST` alone, 2 s before the first `help` 1 status). Results: `tests/results/2026-11-30_dashboard-stage3/README.md` (*PR #15 review fixes*), T9 row in `tests/stage3_test_scenarios.md` |
| 2 | Emergency works when `HELP_REQUEST` arrives before the next status | **Fixed, uncommitted.** Help shows from the event alone and stays when the cane goes quiet or offline, until `HELP_CLEARED` or a newer status with `help` 0. An older message never undoes a newer one. The fake cane now sends the event first and `help` 1 from the next heartbeat, like the real button |
| 3 | A reconnect never shows outdated telemetry as current | **Fixed, uncommitted.** A status is current only if it is the newest and arrived on time by the cane's clock (`uptime_s`). Late or out-of-order ones are logged (`late_by_s` in the CSV) and counted, never shown live, and can't undo a Last Will. A live `"1"` on `device/online` starts a new session; the broker's retained copy doesn't. A restart whose `"1"` was lost is recognised after two on-time statuses. Readings say *Last known* when the cane isn't sending |
| 4 | Fake publisher republishes the retained online flag after a reconnect | **Fixed, uncommitted.** `announce_online()` sends `"1"` (retained) in `on_connect` |

Changed files: `dashboard/stage3_common.py`, `app.py`, `fake_publisher_v5.py`, `test_stage3_common.py`, `README.md`. **30 automated tests pass** (30 Nov, Linux VM; 14 new; re-run 22:05 WIB, still 30 of 30). The page renders in simulation mode (Streamlit AppTest). **Not yet checked live on the broker.**

**Next steps, in order**

1. Live check (Stanley runs the commands; Claude watches the dashboard in the browser pane and records): stop the old Streamlit and fake cane (Ctrl+C), then `streamlit run app.py` and `python fake_publisher_v5.py --help-at 20` → *Emergency* within a second of `HELP_REQUEST`.
2. T9: `python fake_publisher_v5.py --send-invalid` → the footer's *Ignored* count goes up by 4, nothing else changes.
3. Online flag: Ctrl+Z in the fake cane's terminal, wait about 50 s for the Last Will, then `fg` → it prints `device/online 1 (retained)`, the dashboard shows *Online*.
4. Record T9 and the checks in the results README and the scenarios file (real results only).
5. Commit message for Stanley; reply to William on PR #15 with the fixes and proposals for the three C3 v5 topics (§11).
6. Commit this brief on its own branch (after step 5, so the dashboard changes are committed first):
   ```bash
   git switch stanley/docs/stage3-context
   cp ../outputs/STAGE3.md STAGE3.md
   git add STAGE3.md && git commit -m "docs(repo): update Stage 3 brief after the team agreed scope, roles and parts"
   git push && git switch stanley/feat/streamlit-dashboard
   ```

### Other open threads

- Budgeting sheet and PRD show the paid order (Rp126.502, all buy-now rows *Ordered*). After Wed 2 Dec: add the chosen model's order to both. Mark rows *Arrived* when the parts come.
- STATUS.md (Stanley's section) was updated 30 Nov; update it again when PR #15 merges.
- Not decided: update the old Claude *Parts List* sheet, or leave it as an archive (§13).
- Git on the Mac through the agent's VM needs Stanley's OK to delete git's own lock files (granted 30 Nov for this session only).
