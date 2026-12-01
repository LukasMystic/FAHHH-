# SENTRA Stage 3 — Sensor acquisition and data logging
**William / Role 3 · Draft, 30 November 2026.**

The default mode remains recording-only (PR 2), based on the proposed schema
from the branch `william/docs/stage3-firmware-schema`. PR 3 adds a disabled-by-default
inference/alert/SOS bench path (see section 5), but no trained model, MQTT or camera. Existing
Stage 2 files are unchanged. Ground classification is still a working assumption
until the team decides; review/merge the schema PR and confirm the physical C1
pin map before using this sketch, and revise if camera becomes primary.

## 1. Firmware
Open `stage3_logging.ino` in Arduino IDE, choose the actual ESP32 board and compile.
Uses Arduino ESP32 core and built-in Wire only; no extra Arduino libraries are
required. Verify component specifications, voltage levels and wiring with Gebi
before connection/power. Do not connect 5 V ECHO directly to the ESP32; use hardware
owner-approved level shifting. Do not attach actuators for the default recording-only phase.
This is an unvalidated student bench prototype: stationary, controlled testing only,
no hazardous drops, platforms or use as a mobility aid.

Nominal sample cadence is 125 ms (8 Hz); elapsed timestamps reflect actual timing,
not guaranteed 8 Hz. Echo and I2C have bounded timeouts, IMU initialization retries,
and invalid readings remain invalid rather than implying a safe class. Boot/reset
starts a new session. Pitch/roll are accelerometer-only estimates; mounting and
motion affect results. Raw slant distance is not measured vertical height.

Serial at 115200, one row per sample:
```text
t_ms,distance_cm,pitch_deg,roll_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps,valid
```
Diagnostics begin with #. Invalid measurements can be nan; valid=0 rows are
retained for QA, not labeled. No synthetic rows are emitted.
**Pending D3:** a no-echo result can be useful ground-classifier input but is
currently treated as invalid. Propose separating echo availability from IMU
validity in the dataset (e.g. an explicit echo_ok field); no schema or valid
semantics change is implemented until PR #17 is agreed. Do not collect training
data under this provisional schema.

## 2. Record a session
From repository root:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r firmware/stage3_logging/tools/requirements.txt
python firmware/stage3_logging/tools/record.py /dev/cu.usbserial-XXX session01 /tmp/sentra-session01.csv
```

Close Serial Monitor before recording; replace the port with the confirmed device.
The output must be a new file. Recorder appends label and session_id, matching the
proposed schema. Use 1/2/3 then Enter to label SAFE_FLOOR/EDGE/OBSTACLE; 0 clears
label. This is a proposed laptop labeling workflow, not the final team decision.
Use 0 before moving between controlled observations; label only once settled.
The terminal repeats the active label and a clear-before-moving reminder every
40 saved rows (about 5 s at nominal 8 Hz). Labels still remain active until
changed; this reminder is not hold-to-label and cannot prevent all operator
errors. Decide the final labeling method with the team at D3.
There is a brief unlabeled period after changes; operator labeling is still
approximate (USB/terminal buffering), so review transition neighborhoods and gaps
offline; do not treat adjacent rows as independent. Ctrl+C stops and preserves CSV.
Use a new unique session/file on any reset or timestamp wrap. Collect only after
mounting approval, with stationary mock setups and a sighted spotter; save real data
and session metadata in the agreed team location, not in this PR.

## 3. Validation
Run from repository root:
```bash
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/test_sensor_math.cpp -o /tmp/sentra_sensor_math && /tmp/sentra_sensor_math
python3 -m unittest discover -s firmware/stage3_logging/tests -v
```

Native unit vectors are artificial and only test math and parsing, not evidence
of physical sensor measurements. The Arduino ESP32 toolchain and actual device
were not available when preparing this draft. Hardware compile/flash and bench
checks must be recorded separately: CSV header, valid reading, sensor disconnect,
timestamp gaps, actual cadence, and labeling session reset. No real data or hardware
results are claimed. No dependency on MQTT, Wi-Fi or trained model.

## 4. Handoff
After schema and hardware approval, William and Stanley confirm the recording
format/labeling workflow and inspect the real CSVs. PR 3 prepares inference, alert
logic, and SOS for model handoff and validation. MQTT/camera are later
integration work, not part of this PR.

## 5. PR 3 — optional on-device inference and local bench feedback (draft)
The recording-only mode is still the default (`ENABLE_BENCH_INFERENCE=0`).
The new branch depends on the sensor acquisition PR. Do not merge or activate
the experimental path before PR #17 decisions, C1 hardware and C2 behavior
are agreed; model selection is pending. No model is trained or included.

- `inference_core.h`: exact four-feature ordering, invalid/gap reset, proposed
  three-consecutive prediction stabilization, SOS 40 ms debounce + 3 s hold,
  local latch until reboot, queued confirmation, and provisional cue priority.
- `model_generated.h`: placeholder returns UNKNOWN, never SAFE_FLOOR. Stanley
  provides the reviewed actual model (true readiness flag, feature order,
  class mapping, metrics and held-out vectors).
- `bench_libraries.txt`: additional OLED libraries only for bench mode.
- `tests/test_inference_core.cpp`: native unit checks, not sensor/hardware results.
- `tests/model_parity.cpp`: checks exported candidate against held-out Python
  feature vectors (class + confidence, tolerance 0.0001). Without a real model,
  deliberately returns "No trained model; parity not evaluated."

Feature preprocessing must match PR #17: distance_cm, signed pitch_deg,
signed roll_deg, delta_cm (float32 subtraction of consecutive recorded-precision
distances; reset on invalid sample, timestamp repeat/reset/wrap or gap >250 ms).
Training excludes unlabeled or transition samples and must use held-out sessions.
Sample precision is formatted to four decimal places before features. No
confidence threshold or labels beyond the proposal have been finalized.

**Bench-only:** install the listed OLED libraries, confirm driver/wiring and
pin approval with Gebi, then enable the bench flag for a stationary mock setup.
The placeholder produces only UNKNOWN; the bench path can exercise SOS/fault
feedback but does not demonstrate genuine classification. Hazard cues take
priority over SOS confirmation; confirmation waits until a hazard cue ends,
and restarts if interrupted. The OLED and Serial show the local SOS latch.
There is **no explicit SOS clear/reset action yet**; reboot clears the volatile
latch. Do not demonstrate the acknowledgement/clear lifecycle as finished.
A missing/invalid sample still produces UNKNOWN, not a fabricated class.
For bench testing only, the last hazard cue is retained up to 375 ms while
prediction validity is lost; then a distinct persistent fault pattern replaces it
(500 ms on/off). The OLED distinguishes the held hazard cue from the unavailable
prediction. Both durations and patterns are provisional C2 choices and need team
approval and physical verification; they do not establish safe operation.
No remote acknowledgement, MQTT, camera or emergency delivery capability.
Three samples at 8 Hz have a 250–375 ms sampling phase before inference and
actuation, so the PRD's 300 ms target is unresolved. Echo, I2C and OLED calls
may delay loop timing; measure actual cadence and latency before claims.
Do not use with blind/low-vision users or in hazardous environments.

Native checks (run from repository root):
```bash
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/test_inference_core.cpp -o /tmp/sentra_inference && /tmp/sentra_inference
c++ -std=c++11 -Wall -Wextra -pedantic firmware/stage3_logging/tests/model_parity.cpp -o /tmp/sentra_parity
# After reviewed model export, use real held-out vectors:
# /tmp/sentra_parity /path/to/parity_vectors.csv
```
Expected vector header:
```csv
distance_cm,pitch_deg,roll_deg,delta_cm,expected_class,confidence
```
Native parity is necessary but not sufficient: run the same vectors through the
actual ESP32 build and compare outputs, then measure class transitions, fault
recovery, SOS latch and cue/latency behavior in supervised bench testing.


## 6. PR #19 review follow-up (proposed)
- No-echo representation and the approximately 1 s window feature vector
  (distance statistics/slope, pitch/roll mean, acceleration variance) are **D3
  decisions pending team alignment**. The existing four-feature contract and
  CSV header are intentionally unchanged pending PR #18/schema review.
  No echo is not equivalent to a confirmed edge; a sensor fault must remain
  distinguishable from a real ground class. Agree the data representation,
  missing-value policy, units, feature order, warm-up and latency budget with
  Stanley before training and deployment.
- Timing instrumentation emits a diagnostic `# TIMING` line every ~5 s:
  observed sample rate, max sample gap, max sensor-read time, max OLED transfer
  time and max loop duration. The recorder ignores these lines, and the
  dataset schema stays unchanged. Compare recording-only and OLED bench modes
  on the actual ESP32; no measured timings are claimed yet.
