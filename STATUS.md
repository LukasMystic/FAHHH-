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
