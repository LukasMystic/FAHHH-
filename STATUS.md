# Status

Update your own section daily by 10:00 (see `AGENTS.md` §8). Newest entry on top within your section.

## [Role 1] Kezia — Lead, Problem & Report

```
Pain:
Progress:
Plan:
Contract:
```

## [Role 2] Gebi — Hardware & Wiring

```
Pain:
Progress:
Plan:
Contract:
```

## [Role 3] William — Firmware & Logic

```
Pain:     Full wired Wokwi journey and dashboard evidence for PR #12 still pending.
Progress: Added a distinct local rejection cue for wrong or unregistered RFID tags; unknown UIDs now emit CHECKPOINT_REJECTED.
Plan:     Test rejection and safety-alert priority in Wokwi, then capture full journey and MQTT subscriber evidence.
Contract: No contract file changed in this fix.
```

## [Role 4] Stanley — Connectivity, Dashboard & Testing

### 4 Dec 2026 (Stage 3)

```
Pain:     The borrowed BNO055 came soldered into its owner's board, so it couldn't be used; bought an MPU6050 instead. William's #22 (BNO055) no longer applies. D3 still open, so no data recording yet. ESP32-CAM stream is laggy over a phone hotspot.
Progress: MPU6050 (GY-521, pins soldered) wired and working at 0x68. All parts run together in tests/bench/all_parts_test/ (OLED, HC-SR04, vibration, buzzer, button, MPU6050). Wiring handover for Gebi: tests/bench/WIRING.md. Results: tests/results/2026-12-04_all-parts-mpu6050/.
Plan:     Gebi solders and mounts from WIRING.md. William switches the IMU reader back to the MPU6050. Settle D3, then recording on Sat 5 Dec.
Contract: C1 as built follows William's proposal (PR #17), Gebi's approval pending. C3 v5 still needs Gebi and Kezia.
```

### 3 Dec 2026 (Stage 3)

```
Pain:     Buzzer is clear on the desk but probably too quiet in a station; a louder one needs a transistor the kit doesn't have (team decision). BNO055 arrives Fri 4 Dec. D3 still open, so no data recording yet.
Progress: Real ESP32 → HiveMQ → dashboard tested, PR #21 review fixes pushed and re-run (dashboard shows Online). All parts except the BNO055 wired on Gebi's breadboard and tested one by one: OLED 0x3C, HC-SR04 on 3V3 without a divider, vibration on 5V, buzzer with 1 kΩ (clearest at 3.5–4 kHz), SOS button. Sketches in tests/bench/, results and photos in tests/results/2026-12-03_bench-wiring/. Reviewed #17–#22.
Plan:     Fri 4 Dec: wire the BNO055 (3V3, GND, D21, D22), I2C scan for 0x28/0x29, compile and run #22 on it; hand the wiring to Gebi for mounting. Settle D3 before recording on Sat 5 Dec.
Contract: C3 v5 direction agreed with William; needs Gebi and Kezia before the CONTRACT CHANGE post. Pin map follows William's C1 proposal (PR #17), Gebi's approval pending.
```

### 30 Nov 2026 (Stage 3)

```
Pain:     Model choice waits for Wed 2 Dec, so the sensor or camera parts aren't ordered yet. T9 still needs a terminal run.
Progress: Stage 3 Streamlit dashboard done (live view, prediction, history charts, simulation mode, CSV log; works with both models). T5, T8 and 17 automated tests passed with the fake cane: tests/results/2026-11-30_dashboard-stage3/. PR from stanley/feat/streamlit-dashboard. STAGE3.md updated: buy-now vs after-Wednesday parts, plan until Wed (PR from stanley/docs/stage3-context).
Plan:     Run T9. With the kit: ESP32-CAM photo test, real ESP32 → HiveMQ → dashboard. Call with William: predict() interface, alert patterns, pin map proposal for Gebi. Draft CONTRACT CHANGE C3 (v5).
Contract: C3 v5 is a draft in dashboard/README.md; CONTRACT CHANGE C3 goes out after Wed 2 Dec
```

### End of October (Stage 2)

```
Pain:     none
Progress: C3 v4 published (#13, all four 👍); dashboard and fake publisher on v4; T1–T11 run in Wokwi, all passed, results + 26 screenshots merged (#14); report sections 9–12 written in the Google Doc
Plan:     Help Kezia finish the report (sections 14, 16); dashboard footage for the demo video
Contract: C3 v4 PUBLISHED
```
