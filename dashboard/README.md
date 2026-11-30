# Dashboard

Owner: Stanley (Role 4). Two companion dashboards live here:

| File | Stage | Built with | Reads |
|---|---|---|---|
| `app.py` | **Stage 3** | Streamlit | C3 v5 **draft** (below) |
| `dashboard.py` | Stage 2 (submitted) | Plotly Dash | C3 v4 |

Both read the HiveMQ public broker by default (`broker.hivemq.com:8883`, TLS, no login). The committee confirmed on 29 Nov that we may use it.

## Stage 3 dashboard (`app.py`)

Shows what the cane's ML model predicts, live:

- the cane's state: *Online*, *No data* (no status for 6 s) or *Offline* (Last Will received)
- the current class, in words for the companion, with the model's confidence; a help request overrides it with *Emergency*
- sensor readings, warning and help counts, and uptime
- a history chart of predictions and confidence, plus a chart per sensor reading
- an events table
- a CSV log of every valid message in `data/` (git-ignored)

It works with either model the team picks (Wed 2 Dec): only the class names change.

| Preset | Classes | Sensors |
|---|---|---|
| `ground` | `SAFE_FLOOR` Safe floor · `EDGE` Edge or step down · `OBSTACLE` Obstacle ahead | HC-SR04 + MPU6050 |
| `paving` | `PLAIN_FLOOR` Plain floor · `LINE_BLOCK` Line block · `WARNING_BLOCK` Warning block | ESP32-CAM |

### Setup

From the repo root:

```bash
python3 -m venv SIC && source SIC/bin/activate    # once; SIC/ is git-ignored
pip install -r dashboard/requirements.txt
cd dashboard
cp .env.example .env                              # optional; set MODEL_PRESET here
```

### Run

```bash
streamlit run app.py                        # live (MQTT); opens http://localhost:8501
streamlit run app.py -- --sim               # simulation mode: built-in fake cane, no MQTT, no Wi-Fi
streamlit run app.py -- --preset paving     # guiding-block camera classes
streamlit run app.py -- --name gebi         # MQTT client id fahhh-dash-gebi-s3-ground
```

The sidebar also switches the data source, the model and the chart window. **If two people run the dashboard at the same time, use different `--name`s:** the broker drops a client whose ID is already connected (C3 rule).

Simulated data is labelled on the page and in the log file name. Never use it as test evidence for the cane.

### Test without the cane

`fake_publisher_v5.py` is a fake cane that sends C3 v5 draft messages over MQTT:

```bash
python fake_publisher_v5.py                    # ground classes, status every 2 s
python fake_publisher_v5.py --preset paving    # camera classes
python fake_publisher_v5.py --help-at 20       # press help 20 s after start
python fake_publisher_v5.py --send-invalid     # send 4 bad messages once, then stop (test T9)
python fake_publisher_v5.py --dry-run          # print the messages, don't connect
```

How to run the dashboard-only tests from `tests/stage3_test_scenarios.md` (dashboard live, fake publisher running):

| Test | Do | Dashboard should show |
|---|---|---|
| T5 | Press **Ctrl+Z** in the publisher's terminal (pauses it, connection stays open); wait; then type **`fg`** | *No data* after 6 s; *Offline* when the broker sends the Last Will (about 45 s); *Online* again after `fg` |
| T5 (b) | Find the publisher's process ID (`pgrep -f fake_publisher_v5`) and run `kill -9 <id>` | *Offline* within a few seconds (Last Will) |
| T8 | Run `streamlit run app.py -- --sim` with no publisher and no network | Live view, prediction, chart and events all working; status says *Simulation* |
| T9 | In a second terminal: `python fake_publisher_v5.py --send-invalid` | Nothing changes on screen except *Ignored … message(s)* in the footer, which goes up by 4 |

Ctrl+C stops the publisher cleanly: it sends `0` itself, so the dashboard shows *Offline* at once (that is not a Last Will test).

### Automated tests

```bash
python -m pytest -q test_stage3_common.py     # no broker needed, under a second
```

They check which messages the dashboard accepts and rejects, the *Online* / *No data* / *Offline* logic, the CSV log, and that the fake cane only sends messages the dashboard accepts.

### Message format: C3 v5 draft

**Not agreed yet.** It becomes C3 v5 only after a `CONTRACT CHANGE C3` post and a 👍 from all four (`AGENTS.md` §5). All the reading of messages is in `parse_status()` and `parse_event()` in `stage3_common.py`, so a change to the format only touches those two.

Topics are the same as v4 (prefix `sic8/fahhh/`):

```text
device/status   every 2 s
{"device_id": "unit-01", "uptime_s": 132, "predicted_class": "EDGE", "confidence": 0.91,
 "help": 0, "distance_cm": 42, "tilt_deg": 18}

device/events   when something changes
{"device_id": "unit-01", "uptime_s": 133, "event": "CLASS_CHANGED", "predicted_class": "EDGE", "confidence": 0.91}
{"device_id": "unit-01", "uptime_s": 140, "event": "HELP_REQUEST", "source": "SOS_BUTTON_3S"}
{"device_id": "unit-01", "uptime_s": 156, "event": "HELP_CLEARED"}

device/online   "1" on connect, "0" as Last Will (retained)
```

- `device_id` must be `unit-01`; anything else is ignored.
- `predicted_class` must be one of the preset's class codes; `confidence` must be between 0 and 1.
- Any other number in a status message is shown as a sensor reading. `-1` means "no reading", as in v4.
- Event names are `UPPER_SNAKE_CASE`.
- Messages carry readings only, never names: the broker is public, so anyone can read them.

### Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit page |
| `stage3_common.py` | Presets, message checks, data store and CSV log, MQTT subscriber, the fake cane |
| `fake_publisher_v5.py` | The fake cane over MQTT, for testing the live path |
| `test_stage3_common.py` | Automated tests |
| `mqtt_common.py` | Broker settings, shared with Stage 2 |
| `data/` | CSV logs (git-ignored; copy the ones used as evidence to `tests/results/`) |

## Stage 2 dashboard (`dashboard.py`)

Unchanged since Stage 2. It reads C3 v4 only.

```bash
python dashboard.py         # http://127.0.0.1:8050
python fake_publisher.py    # C3 v4 fake cane
```
