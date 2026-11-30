"""Fake cane for the Stage 3 dashboard: publishes C3 v5 DRAFT payloads over MQTT.

Use it to test the live (MQTT) path of app.py before the real cane exists.
The payloads come from the same Simulator as the dashboard's simulation mode
(stage3_common.py). The Stage 2 fake_publisher.py still sends C3 v4, which the
Stage 3 dashboard ignores. Never use this output as test evidence.

Usage, from dashboard/:
    python fake_publisher_v5.py                    # ground classes, heartbeat every 2 s
    python fake_publisher_v5.py --preset paving    # guiding-block camera classes
    python fake_publisher_v5.py --help-at 20       # press help 20 s after start
    python fake_publisher_v5.py --dry-run          # print payloads, don't connect
    python fake_publisher_v5.py --name gebi        # client id fahhh-fake-gebi-s3
"""

import argparse
import threading

from mqtt_common import T_ONLINE, load_config, make_client
from stage3_common import PRESETS, STATUS_EVERY_S, Simulator

CONNECT_TIMEOUT_S = 10


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--preset", choices=list(PRESETS), default="ground")
    parser.add_argument("--name", default="stanley", help="your name, used in the client id")
    parser.add_argument("--every", type=float, default=STATUS_EVERY_S, help="seconds between status messages")
    parser.add_argument("--help-at", type=float, metavar="SEC", help="press help this many seconds after start")
    parser.add_argument("--no-random-help", action="store_true", help="never press help at random")
    parser.add_argument("--seed", type=int, help="random seed, for a repeatable run")
    parser.add_argument("--dry-run", action="store_true", help="print payloads only")
    args = parser.parse_args()
    help_chance = 0.0 if args.no_random_help else 0.01

    if args.dry_run:
        def send(suffix, text):
            print(f"{suffix}: {text}")
        Simulator(send, args.preset, args.every, args.seed, help_chance, args.help_at).run_forever()
        return

    cfg = load_config()
    prefix = cfg["prefix"]
    client_id = f"fahhh-fake-{args.name}-s3"
    client = make_client(cfg, client_id)
    client.will_set(prefix + T_ONLINE, "0", qos=1, retain=True)   # Last Will, as in C3 v4
    connected = threading.Event()

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"[mqtt] connect failed: {reason_code}")
            return
        print(f"[mqtt] connected to {cfg['host']}:{cfg['port']} as {client_id}")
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
    try:
        Simulator(send, args.preset, args.every, args.seed, help_chance, args.help_at).run_forever()
    except KeyboardInterrupt:
        print("\nstopping (the broker will publish the Last Will only if the connection drops; sending 0 now)")
        client.publish(prefix + T_ONLINE, "0", qos=0, retain=True)
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
