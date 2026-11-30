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
- the current class, in words for the companion, with the model's confidence
- *Emergency* as soon as a `HELP_REQUEST` event arrives, without waiting for the next status. It stays, even if the cane goes quiet or offline, until the cane says help is over (`HELP_CLEARED`, or a newer status with `help` 0)
- sensor readings, warning and help counts, and uptime. When the cane isn't sending, they are labelled *Last known readings* with the time they are from, never shown as live
- a history chart of predictions and confidence, plus a chart per sensor reading
- an events table
- a CSV log of every valid message in `data/` (git-ignored)

**What counts as current.** The dashboard judges a status by the cane's own clock (`uptime_s`), not only by when it arrives. A status that was held up on the way (for example a burst after a reconnect) or arrives out of order is logged, with `late_by_s` in the CSV, and counted in the footer, but never shown as live and never turns a cane that sent its Last Will back to *Online*. A new session starts when the cane connects again (its `"1"` on `device/online`); the broker's retained copy of that `"1"`, sent when the dashboard itself reconnects, does not count. If the cane restarts and its `"1"` is lost, two on-time statuses in a row are enough to recognise the restart.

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
| Help | Start the publisher with `--help-at 20` | *Emergency* within a second of the publisher printing `HELP_REQUEST`, before the next status; *Help requested* in Events |

Ctrl+C stops the publisher cleanly: it sends `0` itself, so the dashboard shows *Offline* at once (that is not a Last Will test). Like the firmware, the publisher sends `1` (retained) on `device/online` after every connect, including reconnects, so a retained `0` from its Last Will doesn't stay on the broker once it's back. Its help button works like the real one too: `HELP_REQUEST` goes out when help is pressed, and the status says `help` 1 only from the next heartbeat.

### Automated tests

```bash
python -m pytest -q test_stage3_common.py     # no broker needed, under a second
```

They check which messages the dashboard accepts and rejects, the *Online* / *No data* / *Offline* logic, that help shows from the event alone and isn't undone by an older message, that late, out-of-order or held-up statuses are never shown as current (also across a Last Will, a reconnect and a restart), the CSV log, and that the fake cane only sends messages the dashboard accepts.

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

device/online   "1" after every connect, "0" as Last Will (both retained)
```

- `device_id` must be `unit-01`; anything else is ignored.
- `predicted_class` must be one of the preset's class codes; `confidence` must be between 0 and 1.
- Any other number in a status message is shown as a sensor reading. `-1` means "no reading", as in v4.
- Event names are `UPPER_SNAKE_CASE`.
- `uptime_s` must only go up between two connects (it restarts after a reboot): the dashboard uses it to tell current messages from late ones.
- `help` in the status is 1 for as long as a help request is active, as in v4.
- **Still open for C3 v5 (team decision):** what ends help on the cane and whether a companion acknowledges it (`HELP_CLEARED` is the message either way), whether the cane sends a status right away on SOS or waits for the next heartbeat, and whether a `HELP_REQUEST` sent while offline is re-sent. The dashboard handles all of these options. See `STAGE3.md` §11.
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
