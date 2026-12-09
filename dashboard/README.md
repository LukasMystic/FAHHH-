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
| `paving` | `PLAIN_FLOOR` Plain floor · `LINE_BLOCK` Line block · `WARNING_BLOCK` Warning block · `TRAIN_CROSSING` Train crossing (4th class, agreed 8 Dec) | ESP32-CAM |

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

**Settings** (top right) also switches the data source, the model and the chart window. **If two people run the dashboard at the same time, use different `--name`s:** the broker drops a client whose ID is already connected (C3 rule).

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

### Design

"Station wayfinding". Spacing follows one 8 px scale: cards have 24 px padding, a heading is 16 px from its
content, and groups are 16 px apart. The page uses the full window width (a slim gutter only) and is grouped by what each part
does (Gestalt: common region and proximity). Each group is its own surface, with clear space between surfaces:

- **Top bar:** the name, one status (*Online* / *No data* / *Offline*, and *Simulation* when it is), and one
  **Settings** pop-over with three groups: *Data* (source, model, chart window), *Display* (Dark mode switch) and
  *Titik* (show Titik, Team mode). On a phone, Settings becomes an icon button on the status line. There is no sidebar and no second menu: Streamlit's own ⋮ menu is hidden
  (`toolbarMode = "minimal"`). Settings are kept in the page address (`?source=sim&model=ground&window=5&titik=1`),
  so a reload or a shared link keeps them.
- **Right now** (full width): the big *Now* panel and the latest readings beside it, in a ruled grid.
- **Last N minutes** (left, two thirds): the prediction and confidence chart, then *Sensor readings*.
- **Events** (right, one third, same height): the newest events, scrolling inside the surface, and the log footer.

**Motion that tells you something changed** (the page refreshes every second; nothing moves on a refresh where
nothing changed):

- the three surfaces rise in once when the page opens;
- the *Now* panel slides in its new state and the paving strip sweeps across when the class changes; the
  confidence bar glides to its new value; during *Emergency* the panel's red border pulses;
- the warnings and help-request counts bump when they change;
- the newest event slides in with a short yellow highlight;
- the *Online* dot breathes while the cane is sending, and stops when it isn't;
- when shown, Titik jumps at each new warning and shakes when help is requested;
- buttons press in when clicked, and the Settings icon turns when its pop-over opens.

**Each class looks different without reading** (shape first, colour second), and the two models don't share looks:

| Model | Class | Pictogram | Strip | Colour |
|---|---|---|---|---|
| Ground classifier (what is ahead) | Safe floor | flat path with an arrow | path with a dashed centre line | green |
| | Edge or step down | step down with a down arrow | step pattern | yellow |
| | Obstacle ahead | block in the path | hazard stripes | orange |
| Guiding-block camera (what is underfoot) | Plain floor | empty tile | plain grey tiles | grey |
| | Line block | yellow tile with bars | bars, like a line block | yellow |
| | Warning block | yellow tile with dots | dots, like a warning block | yellow |
| | Train crossing | a railway track | rails and sleepers | violet |
| Either | Emergency / no data | (!) in a circle / dashed circle | solid red / grey hatching | red / grey |

The same pictograms mark each line of *Events*, and the history chart uses the same colours. The pictograms are
original drawings in `app.py` (`pictogram`). One typeface, Atkinson Hyperlegible Next (made for low-vision readers; falls back to
the system font offline). **Light or dark:** Settings → Display → *Dark mode*. Streamlit can't switch theme from Python, so the
app stores the choice where Streamlit keeps it (the browser's local storage) and reloads the page once; the page
mixes its neutral colours from the theme. Theme and toolbar settings: `.streamlit/config.toml`
(start Streamlit from `dashboard/`). On a phone (≤ 640 px) the surfaces stack and Titik's panel fills the width. Everything that moves stops for
people who set *reduce motion*.

### Ask Titik, the companion (F6, LLM, optional)

Titik (Indonesian for "dot", after the domes on a warning block) is the companion's mascot: original artwork drawn
in `app.py` (`titik_svg`).

Titik is **on by default**; switch it off in Settings → *Show Titik* (or open the page with `?titik=0`). It sits at
the bottom right; tap it to open the chat. Ask in **Bahasa Indonesia or English** and Titik answers in the same
language (the greeting and suggestions follow the browser's language). Before the first question it offers three
suggestions: *What's happening now?*, *Why did it warn?*, *Summarise the last N minutes*. **Team mode** (Settings,
for the team and judges) adds *How accurate is this model?* and shows *Data sent to the AI* under each answer.

The chat has three parts, 16 px apart on one left edge: a **header** (Titik's yellow tile, its name, what it does,
and a round close button), the **conversation** (Titik's messages in grey on the left, yours in blue on the right;
suggestions are outlined chips, not messages), and the **chat box**. On a phone it opens as a bottom sheet across the width and
Titik's button steps aside until it is closed.

Titik's animations: it pops in and waves its cane once when it appears, blinks while idle, hops on hover, three dots
bounce while it thinks, and a new message pops in. When help is requested a red ring pulses around it and a red dot
appears. All of this stops for people who set *reduce motion*.

Gemini is asked on a worker thread, so the live view, the charts and the *Emergency* alert keep updating while
Titik thinks (up to 40 s). A second question while one is being answered is refused with a short notice.

How it answers (`companion.py`, Stage 3 guideline section I):

1. **Facts, not guesses.** `build_facts()` turns what the dashboard already has into a short facts list: data
   source (live or simulation), cane state, current prediction and confidence, readings (`-1` → *not available*),
   warnings and help requests in the chart window, recent class changes, what each class means, and the model's
   held-out results from `ml/README.md`. Nothing is estimated; missing data is written as *not available*. No names.
2. **Gemini** (free tier, `GEMINI_MODEL`, default `gemini-3.5-flash`) gets the question, the facts and the
   rules: use only the facts, say when something is missing, say *simulation* when it is, help first, no walking
   directions, not a safety system, at most 4 sentences, in the chosen language. It is called only when someone
   asks (at most once every 3 s), never on the 1 s refresh. If the model is busy (503), it retries once, then
   tries `GEMINI_FALLBACK_MODELS` in turn (default `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`); a
   deadline (504), quota (429) or unknown model (404) moves straight to the next. After 40 s in total it answers offline.
   On 8 Dec `gemini-3.1-flash-lite` was busy (503), `gemini-3.5-flash` answered in about 10 s and
   `gemini-2.5-flash-lite` was gone (404): check with `python companion.py --probe`.
3. **Number check.** Every number in the answer must appear in the facts (0.91 ↔ 91% and rounding allowed). If not,
   the answer is not shown and the offline summary appears instead, with the reason. This catches numbers that
   appear nowhere in the facts; it cannot tell if a number from the facts is used in the wrong place.
4. **Offline summary.** Without a key, without internet, or when the free quota is used up, a rule-based summary
   (English or Indonesian) answers from the same facts. The rest of the dashboard never depends on the AI.

Every answer says whether it came from Gemini or the offline summary, and *Data sent to the AI* shows the exact facts.

Setup (optional): get a free key in Google AI Studio, put it in `dashboard/.env` as `GEMINI_API_KEY` (git-ignored;
never commit it), `pip install -r requirements.txt`, then check it without Streamlit:

```bash
python companion.py --list-models                         # is the key valid; is GEMINI_MODEL in the list
python companion.py --probe                               # one tiny request per model, with time and result
python companion.py --ask "Apa yang terjadi sekarang?"    # one question about a simulated cane
python companion.py --ask "How accurate is this model?" --mode team
```

Free-tier note: Google may use free-tier prompts to improve its products. The facts hold only cane readings and
predictions (the same data the public MQTT broker carries), never names.

### Automated tests

```bash
python -m pytest -q test_stage3_common.py     # no broker needed, under a second
python -m pytest -q test_companion.py         # the LLM companion, with a fake AI: no key, no network
python -m pytest -q test_app_smoke.py         # the page itself: Simulation renders (both models), Titik opens,
                                              # answers offline and closes; no key, no network, a few seconds
```

The page needs **Streamlit 1.67 or newer** (`requirements.txt`); it was built and tested on 1.67.0. On an older
version it stops with one line saying so, instead of failing inside the page.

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
| `companion.py` | LLM companion (F6): facts, Gemini call, number check, offline summary, terminal check |
| `test_stage3_common.py` | Automated tests |
| `test_companion.py` | Automated tests for the companion (fake AI, no network) |
| `mqtt_common.py` | Broker settings, shared with Stage 2 |
| `data/` | CSV logs (git-ignored; copy the ones used as evidence to `tests/results/`) |

## Stage 2 dashboard (`dashboard.py`)

Unchanged since Stage 2. It reads C3 v4 only.

```bash
python dashboard.py         # http://127.0.0.1:8050
python fake_publisher.py    # C3 v4 fake cane
```
