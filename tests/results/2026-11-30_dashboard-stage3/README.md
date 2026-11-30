# Dashboard tests (Stage 3): T5, T8, automated checks

| | |
|---|---|
| **Date** | Mon 30 Nov 2026, 19:06–19:36 WIB |
| **Run by** | Claude, on Stanley's Mac at his request (dashboard viewed in the Claude app's browser; fake cane paused and stopped from Activity Monitor) |
| **What** | `dashboard/app.py` (Stage 3, C3 v5 **draft**), with the client-ID and chart-gap fixes from 30 Nov; fake cane `dashboard/fake_publisher_v5.py` (PID 5454, started by Stanley about 15:35) |
| **Broker** | `broker.hivemq.com:8883`, TLS, no login |
| **Data source** | `fake_publisher_v5.py` and simulation mode only. **Tests the dashboard's flow, not the cane** |
| **Evidence** | Screenshots in this folder, dashboard CSV log `dashboard-live-log.csv` |

## Results

| Check | Result | Status |
|---|---|---|
| Automated tests (`python -m pytest -v test_stage3_common.py`) | **17 passed** in 0.05 s (Python 3.10 in the Linux VM on Stanley's Mac, same files) | Pass |
| T8: simulation, no MQTT | Switched *Data source* to *Simulation* in the sidebar (same code path as `--sim`; Wi-Fi stayed on but is not used). Status *Online · Simulation · no broker needed*; prediction card, readings, prediction and sensor charts, and *Events* table all updating; footer says the data is simulated. Screenshots `t8-1…3` | Pass |
| Fix: switching *Data source* back to Live | *Online / Connected* for the next 12 s, no disconnect. Screenshot `fix-1` | Pass |
| Fix: switching *Model* in Live and back | *Guiding-block camera* opened its own connection; ground messages counted as ignored there (expected). Back on *Ground classifier*: *Online / Connected* for the next 25 s, no disconnect | Pass |
| T5 (a): cane paused (SIGSTOP, same effect as Ctrl+Z) | Last status 19:29:58. Dashboard *No data* at 19:30:05 (7 s), **still *Connected* to the broker**. Screenshot `t5a-1` | Pass |
| T5 (a): Last Will | Broker sent `device/online = 0` at 19:30:43, **45 s** after the last status (keep-alive 30 s × 1.5). Dashboard *Offline*, still *Connected*. Screenshot `t5a-2` | Pass |
| T5 (a): cane resumed (SIGCONT, same as `fg`) | Status again at 19:32:05; dashboard *Online*. Screenshot `t5a-3` | Pass |
| Chart during the outage | Prediction, confidence and sensor charts show a **gap** from about 19:30:00 to 19:32:00, not a line across it. Screenshot `t5a-4` | Pass |
| T5 (b): cane killed (SIGKILL, same as `kill -9`) | Last status 19:32:55; Last Will at 19:32:56; dashboard *Offline* within **1 s**. Screenshot `t5b` | Pass |
| T9: invalid messages | **Not run.** Needs `python fake_publisher_v5.py --send-invalid` in a terminal, which Claude can't type into; HiveMQ's web MQTT client timed out connecting from the Claude app's browser | [TBD — run] |

## Observation: the dashboard lost the broker twice before the test

In the CSV log the dashboard received nothing from 19:14:48 to 19:15:46 (58 s) and from 19:20:40 to 19:24:21 (3 min 41 s). Nobody touched the dashboard or the fake cane then. Each time, data came back together with the retained `online = 0`, which is what the dashboard sees when **its own** connection drops and reconnects. It matches the *Disconnected from broker* in Stanley's earlier screenshots (Img 2/3).

What Activity Monitor showed in the dashboard process (PID 98481) at about 19:34:

- **4 connections** to the broker on port 8883.
- Two were stable: the new *ground* and *paving* clients. Their local ports are consecutive (55531, 55532), so they reconnected at the same moment, most likely 19:24:21 when the data came back.
- Two kept being replaced (local ports 55757 → 55761 and 55762 within a minute): the two clients from **before** the fix, created at 15:20 and 15:32 with the same ID `fahhh-dash-stanley-s3`, still knocking each other off. The Streamlit server was never restarted, so they are still running.

Not proven: why the two stable clients dropped. It could be a Wi-Fi drop, or the public broker limiting this address because of the endless reconnects. **Restart the dashboard** (Ctrl+C, then `streamlit run app.py`), which ends the old clients, and check whether the drops stop.

## Observation: the fake cane does not send `online = 1` again after reconnecting

After the Last Will, `device/online` stays `0` (retained) while the resumed fake cane keeps sending status. The dashboard is fine (a fresh status means *Online*), but it differs from C3 v4, where the cane publishes `1` on every connect. Small fix for `fake_publisher_v5.py`: publish `1` (retained) in `on_connect`.
