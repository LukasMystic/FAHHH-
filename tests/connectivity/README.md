# Connectivity test sketch

Owner: Stanley. **Not the team firmware.** A minimal ESP32-only Wokwi project that checks the MQTT path before the real firmware has MQTT:

- Wokwi Wi-Fi → `broker.hivemq.com:8883` over TLS
- the C3 task-based MQTT pattern (network in a FreeRTOS task, `loop()` never waits)
- the dashboard receives C3 v3 payloads (made-up values, `device_id` unit-01)

It prints `[TEST] … loopMaxMs=…` every 5 s: the longest gap between two `loop()` runs. If the network ever blocked the loop, that number would jump to seconds.

## Run it

1. wokwi.com → New Project → ESP32. Paste `sketch.ino` and `diagram.json`.
2. Library Manager → **+** → `PubSubClient` (this creates `libraries.txt`).
3. Start the dashboard (`python dashboard.py`), then press Play in Wokwi.
4. Keep Wokwi and the dashboard in **two windows side by side**; a background tab slows the simulation down.

Set `#define USE_TLS 0` to test plain port 1883 instead.

Do not run it at the same time as the real firmware: both report as unit-01 (different client IDs, so they don't kick each other off, but the dashboard would mix their data).

Results of the first run: `tests/results/2026-10-27_wokwi-connectivity.md`.

## Stage 3: real ESP32 (`stage3_real_esp32/`)

The same check on the **real** board, with C3 v5 **draft** payloads that the Stage 3 dashboard (`dashboard/app.py`) reads. The class is made up (it cycles every 10 s at confidence 0.50, `source` `CONNECTIVITY_TEST`); the readings are real: Wi-Fi signal, free heap and the slowest loop. LED on GPIO 17: slow blink when connected to the broker, fast blink when not.

1. Copy `secrets.example.h` to `secrets.h` in the same folder (git-ignored) and fill in a **2.4 GHz** Wi-Fi with a plain password.
2. Arduino IDE: install **PubSubClient** (Nick O'Leary); board *ESP32 Dev Module*; upload; Serial Monitor at 115200.
3. Run the dashboard: `streamlit run app.py` in `dashboard/`, Live (MQTT), Ground classifier.

**Stop `fake_publisher_v5.py` first.** Both report as `unit-01`; the dashboard would keep showing whichever started first and log the other as late.

Results of the first run: `tests/results/2026-12-02_real-esp32-mqtt/`.
