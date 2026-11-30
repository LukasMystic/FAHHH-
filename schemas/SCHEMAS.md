# SENTRA Stage 3 — Firmware and data schemas

| Item | Value |
|---|---|
| Author | William (Role 3 — Firmware & On-device Model) |
| Status | **PROPOSED — for review, not an approved contract** |
| Date | 30 November 2026 |
| Baseline | Stage 3 PRD (29 Nov), PR #15 dashboard and PR #16 working brief |
| Reviewers requested | Gebi (hardware/C1), Stanley (dashboard/model/C3), Kezia (PRD alignment) |

## 1. Scope and boundaries

This documentation-only proposal defines interfaces before implementation. Ground classification is the working assumption from the PRD; the model choice remains pending on 2 December. If the team selects the camera as the primary model, revise these schemas before recording data or committing model-specific firmware.

- F1: on-device ground classifier (proposed HC-SR04 and MPU6050).
- F2: local class-driven feedback (motor, buzzer, OLED).
- F3: local SOS button and confirmation.
- F4: report status and events to Stanley's dashboard; dashboard code is out of scope.
- F5: optional camera interface only. F6, RFID, train beacons, and station installation are out of scope.

Local inference and feedback must not wait for MQTT or the dashboard. This is a student bench prototype, not a validated mobility or emergency-response device. Test in controlled stationary conditions with sighted teammates; no trials at actual platform edges, moving trains, or hazardous drops.

This PR does **not** change the published Stage 2 contracts, firmware, dashboard, or role ownership. C1 requires Gebi's agreement, C2 requires team review, and C3 v5 must follow the team's contract-change procedure before integration. The examples in this proposal are illustrative, not experimental evidence.

## 2. Architecture

```mermaid
flowchart TD
    H["HC-SR04 + MPU6050"] --> S["ESP32 sample acquisition"]
    S --> R["Serial recording (CSV)"]
    S --> F["Feature extraction"]
    F --> M["Trained on-device model"]
    M --> P["Prediction stabilization"]
    P --> A["Motor, buzzer, OLED"]
    B["SOS button"] --> A
    P --> N["MQTT reporting task"]
    B --> N
    N --> D["Streamlit dashboard"]
```

Recording mode produces actual sensor readings but does not claim model inference, activate class alerts, or publish live predictions. Inference mode becomes eligible only after model export, hardware checks and parity evaluation.

## 3. C1 — Physical interface proposal

See [pinmap.csv](pinmap.csv) for the proposed GPIO mapping, adapted from Stage 2. ESP32 board variant and module specifications must be confirmed by Gebi before wiring or powering hardware.

| Device | Interface | Proposed detail |
|---|---|---|
| HC-SR04 | TRIG / ECHO | GPIO 26 / 27; verify safe echo level shifting |
| MPU6050 | I2C | SDA 21, SCL 22; address 0x68 assumed |
| SSD1306 OLED | I2C | Shared bus; address 0x3C assumed |
| SOS | Digital input | GPIO 13; active-low, internal pull-up |
| Vibration | Driver input | GPIO 17; verify polarity and driver ratings |
| Buzzer | Driver input | GPIO 14; confirm passive/active module |
| ESP32-CAM | UART | GPIO assignment deferred until F5 decision |

Use the actual schematic and module datasheets for the power, ground, I2C pull-up, voltage-level and current design. Do not connect a 5 V ECHO signal directly to the ESP32 input or drive a motor directly from a GPIO. Hardware owner must approve the level-shifting, driver circuitry and power budget. Sensor placement and orientation must be fixed before dataset recording; document the mounting geometry.

## 4. Dataset interface — recording and training

The proposed serial interface is 115200 baud, with a nominal sample period of 125 ms (8 Hz). The board emits the sample timestamp, measurements and validity flag. The laptop recorder appends the label and session ID as described below. Onboard label buttons versus laptop keys remain a team decision (PRD and PR #16 differ); the stored CSV format is independent of the labeling method.

**Serial header (device output):**

```csv
t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,valid
```

**Dataset header (laptop output):** see [dataset.csv](dataset.csv).

| Field | Type / unit | Meaning |
|---|---|---|
| t_ms | uint32, ms | Boot-relative sample time |
| distance_cm | float, cm | Raw ultrasonic slant range, not vertical height |
| pitch_deg | float, degrees | Signed accelerometer-derived pitch |
| roll_deg | float, degrees | Signed accelerometer-derived roll |
| ax_g, ay_g, az_g | float, g | Scaled acceleration axes |
| gx_dps, gy_dps, gz_dps | float, degrees/s | Scaled angular velocity axes |
| valid | integer 0 or 1 | 1 only when both sensor reads succeed |
| label | string or blank | Ground-truth class assigned by recorder |
| session_id | string | Unique recording session |

Ground labels are SAFE_FLOOR, EDGE, and OBSTACLE. Leave label blank for transitions, uncertain observations and invalid samples. Invalid measurements may contain nan; keep them for QA and exclude from training. Distance out of the valid sensor/PRD range is not a usable training value. Start a new session on device restart or timestamp wrap; do not splice interrupted measurements into one session. Keep session metadata (location, holder identifier, sensor mounting, notes) separately, anonymized when shared. Diagnostic serial lines start with #; the recorder ignores them and repeated CSV headers.

### Feature contract (proposed baseline)

| Index | Feature | Definition |
|---|---|---|
| 0 | distance_cm | Current valid slant range |
| 1 | pitch_deg | Current signed pitch |
| 2 | roll_deg | Current signed roll |
| 3 | delta_cm | Current distance minus the preceding valid distance |

Compute delta only for consecutive usable samples within 250 ms. Reset the feature window on invalid samples, session resets or gaps; do not impute a hazard class from unavailable readings. Exclude label-transition neighborhoods during training. If a different feature set or normalization is chosen, version the feature order, preprocessing and model together. The exact preprocessing must match Python and ESP32.

### Evaluation handoff

- Target real dataset: at least 600 labeled rows, aim at 200 per class; the PRD metric table proposes a minimum of 150 per class. Count valid, usable rows separately from raw recordings.
- Split by session, not randomly by adjacent rows. Each held-out class should be represented; preserve the test partition before tuning.
- Proposed targets: macro F1 ≥ 0.85 and EDGE recall ≥ 0.90. Report confusion matrix and per-class results; no results are claimed here.
- Deliver a trained model artifact, feature specification, held-out parity vectors and measured metrics. William checks on-device equivalence before integration. Training ownership remains proposed pending agreement.

## 5. C2 — Prediction, feedback and SOS (draft)

Prediction interface: class enum plus confidence in [0,1]. UNKNOWN describes unavailable, invalid or not-yet-stable inference, not a fourth training label.

| Stable state | Proposed feedback |
|---|---|
| SAFE_FLOOR | Silent |
| EDGE | Continuous vibration and fast beeps |
| OBSTACLE | Pulsed vibration and slower beeps |
| UNKNOWN | Distinct fault/unavailable cue; never imply a verified safe class |

The PRD proposes switching after three matching predictions. Invalid inference resets the candidate/stable state to UNKNOWN. At 8 Hz, three samples require approximately 250–375 ms depending on sampling phase before inference/actuation overhead. **This conflicts with a guaranteed 300 ms worst-case alert target.** Decide on sampling and stabilization together, then measure actual latency; this draft does not alter the target.

SOS requires a stable three-second hold; a short press must not trigger help. The proposed local latch survives until reset, with local confirmation and warnings given priority so SOS confirmation does not suppress hazard cues. Exact clearance, acknowledgement, reboot behavior and confirmation pattern require team approval. A companion acknowledgement should not be assumed to clear the physical device; no remote command is proposed in this PR.

## 6. C3 v5 — Reporting interface proposal for Stanley

The following is a compatibility proposal based on PR #15, **not** a change to Stanley's owned C3 contract. Select a Stage 3 namespace, separate from Stage 2, together. Use a controlled/authenticated test broker where practical; no personal data or credentials in the repository. Reporting is best effort; no delivery or rescue guarantee. Connectivity loss does not stop local inference or alerts.

| Topic suffix | Payload | Proposed cadence |
|---|---|---|
| device/status | JSON heartbeat | Every 2 s, plus on SOS |
| device/events | JSON event | On class change or SOS |
| device/online | Retained 1/0 | Connect / Last Will |

Example status, illustrative only:

```json
{"device_id":"unit-01","uptime_s":132,"predicted_class":"EDGE","confidence":0.91,"help":0,"distance_cm":42.0,"tilt_deg":18.0}
```

Example SOS event, illustrative only:

```json
{"device_id":"unit-01","uptime_s":140,"event":"HELP_REQUEST","source":"SOS_BUTTON_3S"}
```

Suggested compatibility conventions: predicted_class uses the selected preset, confidence is finite and between 0 and 1, help is 0/1, distance_cm is raw slant distance, tilt_deg is absolute pitch for the existing dashboard parser, and -1 means no reading for a numeric sensor field. Signed pitch/roll remain in the dataset.

Open C3 decisions: UNKNOWN/fault reporting (PR #15 currently rejects UNKNOWN), SOS event versus heartbeat authority, acknowledgement and recovery after reconnect, stale data, namespace/versioning, and handling unavailable confidence. Avoid inventing a valid class during recording or sensor failure. The dashboard must distinguish missing or stale telemetry from current status. After team agreement, Stanley updates the official C3 document and the firmware implements that version.

## 7. Optional camera UART — F5 interface sketch

Only if the ground classifier remains primary and F5 is approved, consider a camera-to-ESP32 newline-delimited message. Proposed 115200 8N1, maximum 128 bytes, format version 1, and sequence number scoped to camera boot. Camera classes: PLAIN_FLOOR, LINE_BLOCK, WARNING_BLOCK.

```json
{"schema_version":1,"seq":12,"predicted_class":"WARNING_BLOCK","confidence":0.87}
```

Pin assignments, power and level compatibility, freshness timeout, boot handling and arbitration with ground alerts are deliberately undecided. Missing camera data never implies verified safe ground. No camera implementation is included in this PR.

## 8. Review checklist / decisions

| ID | Decision | Owner(s) | Status |
|---|---|---|---|
| D1 | Select ground or guiding-block model | All four | Pending 2 Dec |
| D2 | Confirm C1 pins, module variants and electrical design | Gebi + William | Proposed |
| D3 | Approve CSV labels, feature order and session split | Stanley + William | Proposed |
| D4 | Resolve sampling/stabilization vs latency target | William + team | Pending |
| D5 | Agree SOS latch, acknowledgement, fault feedback and low-confidence behavior | William + Stanley + team | Pending |
| D6 | Approve C3 v5 topic/payload and reconnect semantics | Stanley + team | Pending |
| D7 | Align PRD, test matrix and role ownership | Kezia + team | Pending |
| D8 | Decide F5 UART scope and pin map | Gebi + William + team | Deferred |

### Merge / next steps

- Review and merge this proposal as documentation only; this is not approval of any pending contract decision.
- Record team decisions before implementing sensor/logging in the second PR.
- Add ML integration, actuator and SOS logic in the third PR after real-model handoff.
- Keep MQTT and camera code out until their contracts and scope are agreed.

### Validation in this PR

Documentation and CSV format consistency only. No firmware, trained model, real dataset, credentials or physical test results are included.
