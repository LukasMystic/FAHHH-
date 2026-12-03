# SENTRA Stage 3 — BNO055 IMUPLUS bench firmware
**William / Role 3 · Temporary bench variant of PR #18.**

This variant uses a BNO055 while the MPU6050 is unavailable. The MPU6050 remains
the intended team sensor. This sketch is recording-only and based on the proposed schema
from the branch `william/docs/stage3-firmware-schema`. It does not implement
classification, alert/SOS outputs, MQTT, camera, or any trained model. Existing
Stage 2 files are unchanged. Ground classification is still a working assumption
until the team decides; review/merge the schema PR and confirm the physical C1
pin map before using this sketch, and revise if camera becomes primary.

## 1. Firmware
Open `stage3_logging.ino` in Arduino IDE, choose the actual ESP32 board and compile.
Uses Arduino ESP32 core and built-in Wire only; no extra Arduino libraries are
required. The bench sketch configures SDA GPIO 21 and SCL GPIO 22 at 100 kHz.
The sketch defaults to address `0x28`; set `BNO055_ADDRESS` to `0x29` if selected
by the breakout. Confirm the board's power and logic-level requirements and
align the breakout's X/Y/Z axes to the intended cane frame before comparing tilt.
Verify component specifications, voltage levels and wiring with Gebi
before connection/power. Do not connect 5 V ECHO directly to the ESP32; use hardware
owner-approved level shifting. Do not attach actuators for this recording-only phase.
This is an unvalidated student bench prototype: stationary, controlled testing only,
no hazardous drops, platforms or use as a mobility aid.

Nominal sample cadence is 125 ms (8 Hz); elapsed timestamps reflect actual timing,
not guaranteed 8 Hz. Echo and I2C have bounded timeouts, IMU initialization retries,
and invalid readings remain invalid rather than implying a safe class. Boot/reset
starts a new session. The CSV pitch/roll fields use the same accelerometer-only
formula as PR #18. BNO055 axes, mounting, and motion affect the readings.
The sketch also emits `# FUSION t_ms=… bno_pitch_deg=… bno_roll_deg=…` for
timestamp-matched comparison in the Serial Monitor. Those angles are the sensor's
native IMUPLUS output. Verify sign and axis conventions at known poses before
comparing the two estimates. The recorder ignores those diagnostic lines.
Keep BNO055 logs as separate pilot data and record the sensor and mounting
with the session metadata. Raw slant distance is not measured vertical height.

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
of physical sensor measurements. ESP32 compilation and physical bench checks
are pending for this variant. Record the results separately: CSV header, valid reading, sensor disconnect,
timestamp gaps, actual cadence, and labeling session reset. No real data or hardware
results are claimed. No dependency on MQTT, Wi-Fi or trained model.
At the bench, compare stationary level and known pitch/roll poses, then a
controlled hand sweep. Check sign, stability, disconnection/recovery, and
sample gaps with fusion diagnostics enabled.

## 4. Handoff
After schema and hardware approval, William and Stanley confirm the recording
format/labeling workflow and inspect the real CSVs. PR 3 adds inference, alert
logic, and SOS only after model handoff and validation. MQTT/camera are later
integration work, not part of this PR.
