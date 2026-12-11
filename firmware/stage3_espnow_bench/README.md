# F5 ESP-NOW connectivity bench

Use these sketches to check the direct link from the ESP32-CAM to the cane's ESP32. The camera board sends one dummy result per second. The receiver reports validated packets and link state to Serial.

For camera inference, see the [F5 E2b setup](PANDUAN-E2B.md). For the receiver on the cane alongside F1, see [combined F1 and F5 bench mode](../stage3_logging/README.md#6-combined-f1-and-f5-bench-mode).

## Arduino IDE setup

1. Install the [Arduino ESP32 board package](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html). Use the board entries for the actual modules. The team's current targets are **ESP32 Dev Module** for the cane and **AI Thinker ESP32-CAM** for the camera.
2. Copy the entire `libraries/SentraF5Bench` folder to the Arduino sketchbook's `libraries` directory. The sketchbook path is in **Arduino IDE → Settings/Preferences**. Restart the IDE if it still reports that the library is missing. Both sketches use the same library and fixed Wi-Fi channel 6.
3. Open `f5_receiver/f5_receiver.ino`. Select the cane ESP32 and its USB port, upload, then open Serial Monitor at **115200 baud**. Reset the board if you missed the boot message. Copy the address on the `F5 RECEIVER STA_MAC=...` line.
4. Open `f5_dummy_sender/f5_dummy_sender.ino`. Fill in `RECEIVER_MAC` with those six bytes. For example, an address printed as `24:6F:28:12:34:56` becomes `{0x24, 0x6F, 0x28, 0x12, 0x34, 0x56}`. Select the ESP32-CAM and its programming port, then upload through its MB programmer. Observe Serial Monitor at **115200 baud** if you need to diagnose the sender.

## Physical bench checks

Start with the two boards powered on the bench and the hotspot off. Keep the receiver running during the power-cycle checks. Use one sender and receiver pair. The receiver follows the first valid sender MAC until the receiver is reset.

| Action | Expected result on the receiver |
| --- | --- |
| Boot receiver with sender off | `F5 LINK=UNKNOWN waiting for sender` and no RX lines |
| Power sender | `F5 LINK=LIVE`, then an `RX` line approximately every second. The classes cycle through `line_block`, `plain_floor`, `train_crossing`, and `warning_block` |
| Let 30 packets arrive | Sequence increments by one and `missed=0` on each packet in an uninterrupted run. Record any gaps and the board/core details |
| Turn sender off for at least 3 s | `F5 LINK=UNKNOWN packet timeout` about 2 s after the last valid packet |
| Turn sender back on | `F5 LINK=LIVE` again with `new_boot=1` and a low sequence number as the sender starts a new session |

A sender line ending in `queued` confirms the send call accepted the packet. Use the receiver's `RX` line as delivery evidence. If nothing arrives, check both boot messages for errors, compare the Wi-Fi channels and verify that the sender uses the receiver's **STA** MAC. For RX evidence save the Serial log from the receiver, including the power cycle.

## Behavior and next test

The 24-byte payload carries a format version, class index, sender boot ID, sequence, camera uptime in milliseconds, and four integer probabilities in thousandths. The probabilities follow the E2b class order shown above. The receiver bases freshness on its own receipt time. The two boards' uptime counters use independent clocks. The Serial timestamps support local cadence checks.

After the dummy link passes, replace the dummy source with the smoothed result from PR #25 and evaluate actual inter-frame gaps and photo-to-output latency. Keep F5 freshness independent of F1 alerts. Test Wi-Fi/MQTT coexistence afterward on the hotspot's actual 2.4 GHz channel. These two sketches exercise a direct link with no Wi-Fi association, no sensors, and no actuators.

## Local checks

From this directory, with a C++11 compiler:

```sh
sentra_test_dir=$(mktemp -d)
c++ -std=c++11 -Wall -Wextra -Werror -pedantic -I libraries/SentraF5Bench/src \
  tests/test_f5_link.cpp -o "$sentra_test_dir/test_f5_link"
"$sentra_test_dir/test_f5_link"
```

For a compile-only check with Arduino CLI and the ESP32 board package installed:

```sh
arduino-cli compile --libraries libraries -b esp32:esp32:esp32 f5_receiver
arduino-cli compile --libraries libraries -b esp32:esp32:esp32cam f5_dummy_sender
```
