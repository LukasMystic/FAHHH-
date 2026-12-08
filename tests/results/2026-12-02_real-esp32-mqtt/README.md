# Real ESP32 → HiveMQ → dashboard (Stage 3)

| | |
|---|---|
| **Date** | Wed 2 Dec 2026, 12:33–12:46 WIB |
| **Run by** | Stanley on his Mac; Claude read the Serial output, screenshots and dashboard log he shared |
| **Board** | ESP32 dev board (30-pin, DevKit V1 layout), USB from the Mac, nothing attached except the bench LED on GPIO 17 |
| **Sketch** | `tests/connectivity/stage3_real_esp32/` (Stanley's connectivity test, **not the team firmware**) |
| **Network** | Home Wi-Fi, 2.4 GHz (the phone hotspot did not connect) |
| **Broker** | `broker.hivemq.com:8883`, TLS, no login. The sketch does **not** verify the broker's certificate (`setInsecure`) |
| **Dashboard** | `dashboard/app.py` on `main` at `3cb5335`, Live (MQTT), Ground classifier preset |
| **Payloads** | C3 v5 **draft** on `sic8/fahhh/device/*`. The predicted class is **made up** (cycles every 10 s, confidence 0.50, `source` `CONNECTIVITY_TEST`); the three readings are real: Wi-Fi signal %, free heap kB, slowest loop ms |
| **Evidence** | Screenshots `real-01…04`, the dashboard's CSV log `dashboard-live-log.csv` (from 12:40:54, after the fake cane was stopped), Serial lines below |

**This tests the connection, not the model.** Never use the class or confidence from this run as evidence for F1, F2 or T2.

## Results

| Check | Result | Status |
|---|---|---|
| Wi-Fi and broker connection | `[NET] MQTT connected in 1279 ms` over TLS on port 8883 | Pass |
| Messages delivered | `[TEST] uptime=15s mqtt=up published=6 failed=0 dropped=2 connects=1 lastConnectMs=1279 loopMaxMs=11`. The 2 dropped were made before the broker connection and are skipped by design (QoS 0, no queue while offline) | Pass |
| The network never holds up the main loop | Maximum `loopMaxMs` observed in this run: 10–11 ms, in Serial and on the dashboard; the loop's own pause is 10 ms. This is the measured maximum for this setup (home Wi-Fi, no sensors), not a guarantee | Pass |
| Dashboard shows the real board | *Online*, *Connected*, updated 0 s ago, confidence 50%, readings Wi-Fi signal 100%, free heap 160 kB, loop max 10 ms, cane uptime 3 min. Screenshot `real-01` | Pass |
| Unplugged: *No data* | Last status 12:42:51. *No data* on screen at 11 s (screenshot `real-02`); the switch itself happens at 6 s by design and was not timed | Pass |
| Unplugged: Last Will → *Offline* | Broker sent `device/online = 0` at **12:43:36, 45 s** after the last status (keep-alive 30 s × 1.5, as with the fake cane on 30 Nov). Screenshot `real-03` | Pass |
| Plugged back in → *Online* | `device/online = 1` at 12:44:19, first status 12:44:20 with `uptime_s` 10; the dashboard showed it as current at once (a live `1` starts a new session). Screenshot `real-04` | Pass |
| Second unplug at the end | Last status 12:45:30, Last Will 12:46:15: 45 s again | Pass |

Serial (Arduino IDE, 115200), as pasted by Stanley:

```text
[NET] connecting to broker.hivemq.com:8883 (TLS)...
[TEST] uptime=5s mqtt=down published=0 failed=0 dropped=2 connects=0 lastConnectMs=0 loopMaxMs=10
[NET] MQTT connected in 1279 ms
[TEST] uptime=10s mqtt=up published=2 failed=0 dropped=2 connects=1 lastConnectMs=1279 loopMaxMs=10
[TEST] uptime=15s mqtt=up published=6 failed=0 dropped=2 connects=1 lastConnectMs=1279 loopMaxMs=11
```

## Observation: the fake cane was still running

`fake_publisher_v5.py`, started on 30 Nov at about 22:08, was still publishing as `unit-01` when the real board came online (12:33). The dashboard kept showing the fake cane (uptime about 138,700 s) and logged the real board's statuses as late, with `late_by_s` about 138,300: their `uptime_s` was far lower than the newest one it had shown. That is the PR #15 rule working as designed, but the two must never run together.

After the fake cane was stopped (its `device/online = 0` at 12:40:54), the dashboard logged one more real status as late (12:40:55) and accepted the next one (12:40:57) as current: **two on-time statuses in a row with the same boot time count as a restart**, the rule added for a cane whose `"1"` was lost. This is the first real-world run of that rule.

## Not covered

- The team firmware (#18, #19) has no MQTT yet; this sketch stands in for it.
- No sensors, model or SOS button: class, confidence and `help` are not real.
- TLS without certificate verification. The firmware should verify the broker's certificate.
- Home Wi-Fi only; the phone hotspot did not connect from the ESP32 (the ESP32-CAM had the same problem).

## Change after this run (PR #21 review, 3 Dec)

The run above used commit `81161ec`. Afterwards, at William's request, the sketch was changed so that telemetry only starts once `publish()` has accepted the retained `online = 1` after each connect (written to the connection; at QoS 0 the broker sends no confirmation); a failed publish is logged (`[NET] online 1 publish FAILED …`) and retried every second. The results above are from the earlier version. **Re-run with the change, 3 Dec about 22:19 WIB** (same board and home Wi-Fi, dashboard on `main` in Live mode):

| Check | Result | Status |
|---|---|---|
| Compiles (Arduino IDE, ESP32 Dev Module) | Done compiling | Pass |
| Telemetry after the online marker | `[TEST] uptime=100s mqtt=up published=55 failed=0 dropped=3 connects=1 lastConnectMs=2920`; dashboard shows the cane *Online*. Telemetry can only flow after `publish()` has accepted the online `1`, so the announcement went through. The `[NET] online 1 published …` line itself was lost in the boot noise at the start of the Serial log and is not shown here | Pass |
| Main loop | Maximum `loopMaxMs` observed: 10–11 ms (uptime 10–100 s) | Pass |

