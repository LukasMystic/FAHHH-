# SENTRA Stage 3 — Firmware and data schemas

| Item | Value |
|---|---|
| Author | William (Role 3 — Firmware & On-device Model) |
| Status | **PROPOSED — for review. Published contracts require separate approval.** |
| Updated | 8 December 2026 |
| Baseline | Stage 3 PRD, PR #15 dashboard, PR #16 working brief, PR #23 bench, PR #24 F1 prototype |
| Reviewers | Gebi (hardware/C1), Stanley (dashboard/model/C3), Kezia (PRD alignment) |

## 1. Scope and boundaries

This proposal covers the Stage 3 F1 ground-sensor schema and local feedback interfaces. The F1 model from PR #24 is a candidate for a controlled bench demo. The team tracks the F5 ESP32-CAM guiding-block model in [PR #25](https://github.com/LukasMystic/FAHHH-/pull/25). Camera-to-cane communication and F5 demo inclusion are part of the team's integration plan.

- F1: on-device ground classification using HC-SR04 and MPU6050.
- F2: local class-driven feedback on the motor, buzzer and OLED.
- F3: local SOS button and confirmation.
- F4: best-effort reporting to Stanley's dashboard.
- F5 model integration and camera transport, F6, RFID, train beacons and station installation are outside this proposal.

Local inference and feedback run independently of MQTT. Use this student prototype only for controlled bench testing with sighted teammates. Keep tests away from platform edges, moving trains and hazardous drops. The published Stage 2 contracts remain in effect for Stage 2. Gebi owns C1 approval, and the team reviews the C2 and C3 v5 proposals before integration.

## 2. Architecture

```mermaid
flowchart TD
    H["HC-SR04 + MPU6050"] --> S["ESP32 sample acquisition"]
    S --> R["Serial recording (CSV)"]
    S --> F["Feature extraction"]
    F --> M["On-device model"]
    M --> P["Prediction stabilization"]
    P --> A["Motor, buzzer, OLED"]
    B["SOS button"] --> A
    P --> N["MQTT reporting task"]
    B --> N
    N --> D["Streamlit dashboard"]
```

Recording mode logs sensor readings and leaves class alerts and live prediction publishing inactive. Inference mode requires the reviewed model artifact, hardware checks and parity verification.

## 3. C1 — Physical interface proposal

[pinmap.csv](pinmap.csv) captures the mapping used by the standalone bench sketches in PR #23. Final C1 approval, including electrical checks and cane mounting, belongs to Gebi.

| Device | Interface | Bench baseline |
|---|---|---|
| HC-SR04 | TRIG / ECHO | GPIO 26 / 27. Direct ECHO remains provisional pending measurement on the exact module |
| MPU6050 GY-521 | I2C | SDA 21 / SCL 22. Address `0x68` observed |
| SSD1306 OLED | I2C | Same bus on GPIO 21 / 22. Address `0x3C` observed |
| SOS | Digital input | GPIO 13, active-low, internal pull-up |
| Vibration | Driver input | GPIO 17. Gebi to confirm the exact module, polarity and power requirements |
| Passive buzzer | Signal | GPIO 14. Bench starting tone around 3.5 kHz with distinct pulse patterns per alert per the C2 discussion |

Gebi checks the ECHO-high pulse against the input limits for the actual ESP32 board before approving the final connection. Use the schematic and component datasheets for level shifting, driver circuitry, pull-ups and the power budget. Record sensor placement and orientation per session and use the same mounting for the demo, or record new data and re-evaluate after changes.

## 4. Dataset interface — recording and training

The proposed Serial interface runs at 115200 baud with a nominal sample period of 125 ms (8 Hz). The device emits measurements and two independent flags. The recorder appends the label and session ID.

**Serial header (device output)**

```csv
t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,echo_ok,valid
```

**Dataset header (recorder output)** See [dataset.csv](dataset.csv).

| Field | Type / unit | Meaning |
|---|---|---|
| t_ms | uint32, ms | Boot-relative sample time |
| distance_cm | float, cm | Raw ultrasonic slant range when `echo_ok=1`. Emit `nan` when `echo_ok=0` |
| pitch_deg, roll_deg | float, degrees | Signed accelerometer-derived tilt, matching the legacy capture |
| ax_g, ay_g, az_g | float, g | Scaled acceleration axes |
| gx_dps, gy_dps, gz_dps | float, degrees/s | Scaled angular velocity axes |
| echo_ok | integer 0 or 1 | 1 for a finite echo in the supported range `0 < distance_cm <= 400` |
| valid | integer 0 or 1 | 1 when the MPU6050 read succeeds and all required IMU values are finite |
| label | string or blank | Ground-truth class assigned by the recorder |
| session_id | string | Unique recording session |

| Condition | `echo_ok` | `valid` | Treatment |
|---|---|---|---|
| In-range echo and healthy IMU | 1 | 1 | Eligible for labeling and inference |
| Timeout or out-of-range echo and healthy IMU | 0 | 1 | Retain `distance_cm=nan`. Eligible for labeling and inference |
| In-range echo and IMU fault | 1 | 0 | Keep the distance for QA. Leave label blank and reset the model window |
| No usable echo and IMU fault | 0 | 0 | Retain for QA. Leave label blank and reset the model window |

A missing echo can occur on clear floors and near hazards. The flag records echo availability. It cannot independently diagnose an ultrasonic disconnect.

Ground labels are `SAFE_FLOOR`, `EDGE`, and `OBSTACLE`. Leave labels blank during transitions, uncertain observations and IMU faults. **Proposed labeling for new sessions:** use the #18 laptop recorder. Press `1` (safe floor), `2` (edge) or `3` (obstacle), then Enter to set the active class once settled. Press `0` + Enter before moving between targets. The team still needs to reconcile the PRD, working brief and recorder methods. Preserve the earlier Bluetooth logs and their reviewed label corrections as legacy data.

Start a new session on a reboot or timestamp wrap. Keep date, location, holder and mounting notes separately and anonymize them when sharing data. The recorder ignores diagnostics starting with `#` and repeated headers.

**Legacy import.** The old combined `valid` flag can represent no echo or an IMU failure. Reconstruct each flag from its own sensor columns and any available read-status evidence. Missing or nonfinite required IMU values make `valid=0`. Retain these rows for QA and exclude windows that span them. Keep any finite in-range distance as echo evidence. Quarantine ambiguous or malformed measurements and report how many rows and windows are affected before re-exporting the model.

### Feature contract (PR #24 F1 candidate)

Use eight consecutive usable samples, oldest first. At 8 Hz the first and eighth timestamps are 875 ms apart. The candidate feature order is defined in `ml/f1/f1_model.h`:

| Indices | Features |
|---|---|
| 0–2 | `echo_frac`, `dist_min`, `dist_med` |
| 3–6 | Mean and sample standard deviation of `pitch_deg`, followed by those of `roll_deg` |
| 7–12 | Mean and sample standard deviation of each of `ax_g`, `ay_g`, `az_g`, in that order |
| 13–18 | Mean and sample standard deviation of each of `gx_dps`, `gy_dps`, `gz_dps`, in that order |

`echo_frac` is the number of usable echoes divided by eight. Distance minimum and median use only usable echoes. When none are available, the exported candidate uses 400 cm for both features. Sample standard deviation uses denominator `n-1`. Match the artifact's feature order, normalization, sensor axes, units, tilt calculation and class index order (`EDGE`, `OBSTACLE`, `SAFE_FLOOR`).

Proposed D3 window rules: reset on IMU faults, session changes, non-increasing timestamps or gaps above 250 ms. Continue through no-echo rows with a healthy IMU. Wait for eight usable rows after a reset. Share the same segmentation and feature extraction across training, parity fixtures and inference. Version preprocessing with the model and document the V1 label eligibility and obstacle label clean-up used in held-out scoring.

### Evaluation handoff

- Proposed collection target: 200 usable labeled rows per class, 600 total. Kezia and the team still need to reconcile the PRD's 150-per-class and 200-per-class wording. Report raw rows, eligible rows and usable windows separately.
- Split by `session_id` and keep segments of a session together. Preserve held-out sessions during tuning.
- Proposed targets: macro F1 ≥ 0.85 and EDGE recall ≥ 0.90. The earlier PR #24 pipeline reported 0.73 and 0.66 for V1. Rerun the session-based evaluation after legacy cleanup and report per-class results and the confusion matrix.
- Stanley owns the training pipeline and metrics. William deploys the reviewed export in #19. Handoff includes the model, feature spec and Python-to-ESP32 parity fixtures for healthy echo, no-echo, IMU fault and timing gaps. Compare class and confidence when the alert decision uses confidence.

## 5. C2 — Prediction, feedback and SOS (draft)

Prediction reports a class plus confidence in [0,1]. `UNKNOWN` represents warm-up, faults, low confidence or unstable predictions. It is excluded from the training classes.

| Stable state | Proposed feedback |
|---|---|
| SAFE_FLOOR | Silent |
| EDGE | Continuous vibration and fast beeps |
| OBSTACLE | Pulsed vibration and slower beeps |
| UNKNOWN | Distinct fault or unavailable cue |

PR #24's four-sample evaluation stride gives 500 ms between predictions at 8 Hz. For #19, test a one-sample runtime stride after warm-up. The proposed three-matching-predictions rule can still take 250–375 ms depending on sampling phase, before processing and actuation. D4 must resolve runtime cadence and stabilization. Measure cold-start warm-up separately from hazard-transition-to-physical-cue latency against the 300 ms alert target. Any bounded hold of the last hazard cue is a local C2 behavior and carries no fresh prediction or confidence.

SOS requires a stable three-second hold. Short presses leave help inactive. Queue local confirmation behind hazard warnings. The physical clear action, acknowledgement, reboot behavior and confirmation pattern still need team approval. The cane owns its local help state even during a network outage.

## 6. C3 v5 — Reporting interface proposal for Stanley

The proposed Stage 3 prefix from the PR #15 review is `sic8/fahhh/s3/`. Stanley's published C3 contract and the dashboard remain on their documented protocol until the C3 v5 change is approved and implemented together. Reporting is best effort and stays independent of local inference. Keep personal data and credentials out of telemetry and the repository.

| Proposed topic | Payload | Cadence |
|---|---|---|
| `sic8/fahhh/s3/device/status` | JSON heartbeat | Every 2 s. Extra status on SOS pending |
| `sic8/fahhh/s3/device/events` | JSON event | On stable class change or help state change |
| `sic8/fahhh/s3/device/online` | Retained `1` / `0` | `1` after every connect before telemetry. `0` as Last Will |

Illustrative status while no stable prediction is available:

```json
{"device_id":"unit-01","uptime_s":132,"predicted_class":"UNKNOWN","confidence":0.0,"help":0,"distance_cm":-1,"tilt_deg":18.0}
```

Allow `UNKNOWN` in status for warm-up, faults, low confidence and unstable predictions. Use a numeric confidence in [0,1] and select the threshold using validation data. `0.0` for unavailable confidence is proposed for dashboard compatibility. The dashboard displays `UNKNOWN` as unavailable. `-1` marks an unavailable numeric sensor reading. `tilt_deg` is absolute pitch for dashboard compatibility, while the dataset retains signed tilt.

The cane is the source of truth for help. `HELP_REQUEST` and `HELP_CLEARED` events report changes. Each heartbeat carries the current `help` flag (0 or 1), including after reconnect. The dashboard gives precedence to current messages within the session and never clears help on its own. D6 still needs decisions on a boot/session ID or sequence number, immediate status on SOS, and replay of offline events. The dashboard must distinguish stale or missing telemetry from current status.

## 7. Review checklist and sequence

| ID | Decision | Owner(s) | Status |
|---|---|---|---|
| D1 | F1 bench candidate and on-device acceptance | All four | Candidate from #24. ESP32 bench verification pending |
| D2 | Final C1 pins, hardware variants, electrical checks and mounting | Gebi + William | #23 bench baseline. Final approval pending |
| D3 | Serial and CSV flags, legacy import, labeling and window rules | Stanley + William | Proposed in #17. #18 implementation follows |
| D4 | Runtime cadence, stabilization and measured 300 ms alert target | William + team | Pending ESP32 measurements in #19 |
| D5 | SOS clear and acknowledgement, fault and low-confidence cues | William + Stanley + team | Pending |
| D6 | C3 v5 topics, payloads and reconnect semantics | Stanley + team | Proposal only. Contract review pending |
| D7 | PRD, test matrix and role alignment | Kezia + team | Pending PRD reconciliation |

1. Review the #17 schema proposal and get D3 sign-off before updating #18.
2. Validate #18 with healthy echo, no-echo and IMU-fault logging on the #23 hardware after C1 clearance.
3. Integrate the reviewed F1 export from #24 in #19. Run parity, physical cue and latency checks before calling the demo ready.

### Validation in this PR

Schema and CSV consistency checks only. Hardware observations and candidate metrics are attributed to PR #23 and PR #24, respectively.
