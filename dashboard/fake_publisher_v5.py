"""Fake cane for the Stage 3 dashboard: publishes C3 v5 DRAFT payloads over MQTT.

Use it to test the live (MQTT) path of app.py before the real cane exists.
The payloads come from the same Simulator as the dashboard's simulation mode
(stage3_common.py). The Stage 2 fake_publisher.py still sends C3 v4, which the
Stage 3 dashboard ignores. Never use this output as test evidence for the cane.

Usage, from dashboard/:
    python fake_publisher_v5.py                    # ground classes, heartbeat every 2 s
    python fake_publisher_v5.py --preset paving    # guiding-block camera classes
    python fake_publisher_v5.py --help-at 20       # press help 20 s after start
    python fake_publisher_v5.py --send-invalid     # test T9: send 4 bad messages once, then stop
    python fake_publisher_v5.py --dry-run          # print payloads, don't connect
    python fake_publisher_v5.py --name gebi        # client id fahhh-fake-gebi-s3
"""

import argparse
import json
import threading
import time

from mqtt_common import DEVICE_ID, T_ONLINE, T_STATUS, load_config, make_client
from stage3_common import PRESETS, STATUS_EVERY_S, Simulator

CONNECT_TIMEOUT_S = 10


def invalid_messages(preset):
    """Test T9: four status messages the dashboard must ignore (and count as ignored)."""
    good_class = next(iter(PRESETS[preset]["classes"]))
    valid = {"device_id": DEVICE_ID, "uptime_s": 1, "predicted_class": good_class, "confidence": 0.9, "help": 0}
    return [
        ("broken JSON", '{"device_id": "unit-01", "uptime_s": '),
        ("another device", json.dumps({**valid, "device_id": "unit-99"})),
        ("unknown class", json.dumps({**valid, "predicted_class": "FLYING_CARPET"})),
        ("confidence above 1", json.dumps({**valid, "confidence": 1.5})),
    ]


def announce_online(client, prefix):
    """C3: "1" (retained) on device/online after every connect, including reconnects, so a
    retained "0" from the Last Will never stays on the broker while the cane is back."""
    client.publish(prefix + T_ONLINE, "1", qos=0, retain=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--preset", choices=list(PRESETS), default="ground")
    parser.add_argument("--name", default="stanley", help="your name, used in the client id")
    parser.add_argument("--every", type=float, default=STATUS_EVERY_S, help="seconds between status messages")
    parser.add_argument("--help-at", type=float, metavar="SEC", help="press help this many seconds after start")
    parser.add_argument("--no-random-help", action="store_true", help="never press help at random")
    parser.add_argument("--send-invalid", action="store_true",
                        help="test T9: send 4 invalid status messages once, then stop")
    parser.add_argument("--seed", type=int, help="random seed, for a repeatable run")
    parser.add_argument("--dry-run", action="store_true", help="print payloads only")
    args = parser.parse_args()
    help_chance = 0.0 if args.no_random_help else 0.01

    if args.dry_run:
        if args.send_invalid:
            for why, text in invalid_messages(args.preset):
                print(f"{T_STATUS} ({why}): {text}")
            return

        def print_send(suffix, text):
            print(f"{suffix}: {text}")
        Simulator(print_send, args.preset, args.every, args.seed, help_chance, args.help_at).run_forever()
        return

    cfg = load_config()
    prefix = cfg["prefix"]
    # --send-invalid gets its own client id, so it never kicks a running fake cane off the broker
    client_id = f"fahhh-fake-{args.name}-s3" + ("-invalid" if args.send_invalid else "")
    client = make_client(cfg, client_id)
    if not args.send_invalid:
        client.will_set(prefix + T_ONLINE, "0", qos=1, retain=True)   # Last Will, as in C3 v4
    connected = threading.Event()

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"[mqtt] connect failed: {reason_code}")
            return
        print(f"[mqtt] connected to {cfg['host']}:{cfg['port']} as {client_id}")
        if not args.send_invalid:
            announce_online(c, prefix)
            print(f"-> {prefix}{T_ONLINE} 1 (retained)")
        connected.set()

    def on_disconnect(c, userdata, flags, reason_code, properties):
        connected.clear()
        print(f"[mqtt] disconnected: {reason_code}")

    def send(suffix, text):
        retain = suffix == T_ONLINE
        client.publish(prefix + suffix, text, qos=0, retain=retain)   # QoS 0, like PubSubClient
        print(f"-> {prefix}{suffix} {text}")

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.connect_async(cfg["host"], cfg["port"], keepalive=30)
    client.loop_start()
    if not connected.wait(CONNECT_TIMEOUT_S):
        client.loop_stop()
        raise SystemExit(f"[mqtt] could not connect to {cfg['host']}:{cfg['port']} within {CONNECT_TIMEOUT_S} s")

    if args.send_invalid:
        for why, text in invalid_messages(args.preset):
            print(f"({why})")
            client.publish(prefix + T_STATUS, text, qos=1).wait_for_publish(5)
            print(f"-> {prefix}{T_STATUS} {text}")
            time.sleep(0.5)
        print("Sent 4 invalid messages. The dashboard's 'Ignored' count should now be 4 higher.")
        client.disconnect()
        client.loop_stop()
        return

    try:
        # announce=False: on_connect already sent "1", and sends it again after every reconnect
        Simulator(send, args.preset, args.every, args.seed, help_chance, args.help_at).run_forever(announce=False)
    except KeyboardInterrupt:
        print("\nstopping: sending 0 on device/online (Ctrl+C is a clean stop, so no Last Will)")
        client.publish(prefix + T_ONLINE, "0", qos=0, retain=True)
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
