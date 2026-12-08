"""Stage 3 data layer for the SENTRA companion dashboard (Streamlit, app.py).

Built so it works whichever ML model the team picks on Wed 2 Dec. The model
preset only changes the class names:

    MODEL_PRESET=ground   Safe floor / Edge or step down / Obstacle ahead   (HC-SR04 + MPU6050)
    MODEL_PRESET=paving   Plain floor / Line block / Warning block          (ESP32-CAM)

Payloads follow the C3 v5 DRAFT below. It is NOT agreed yet (needs
CONTRACT CHANGE C3 and all four 👍). Everything that reads a payload is in
parse_status() and parse_event(), so a change to C3 only touches those two.

    device/status, every 2 s:
      {"device_id": "unit-01", "uptime_s": 132, "predicted_class": "EDGE",
       "confidence": 0.91, "help": 0, "distance_cm": 42, "tilt_deg": 18}
    device/events, on change:
      {"device_id": "unit-01", "uptime_s": 133, "event": "CLASS_CHANGED",
       "predicted_class": "EDGE", "confidence": 0.91}
    device/online: "1" on connect, "0" as Last Will (retained), as in v4

Any other number in a status message (distance_cm, tilt_deg, ...) is shown as
a sensor reading. -1 means "no reading", as in v4.

What counts as current is judged by the cane's own clock (uptime_s), not only by
when a message reaches us, so a status held up on the way (after a reconnect, or
out of order) is logged but never shown as live data. A help request shows as
soon as HELP_REQUEST arrives, without waiting for the next status (PR #15 review).
"""

import csv
import json
import math
import random
import threading
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

from mqtt_common import DEVICE_ID, T_EVENTS, T_ONLINE, T_STATUS, load_config, make_client

DATA_DIR = Path(__file__).parent / "data"
STALE_AFTER_S = 6          # no status for 3 heartbeats (2 s each) -> no data
STATUS_EVERY_S = 2
LATE_AFTER_S = STALE_AFTER_S   # a status that took longer than this to arrive is old news
SAME_BOOT_S = 1.5          # uptime_s is in whole seconds, so on-time messages disagree by about 1 s

# Severity decides the colour and the word on the dashboard
NORMAL, INFO, WARNING, EMERGENCY = "NORMAL", "INFO", "WARNING", "EMERGENCY"

PRESETS = {
    "ground": {
        "name": "Ground classifier",
        "sensors": "HC-SR04 + MPU6050",
        "what": "What the cane sees ahead",
        "classes": {  # code: (label, severity, sentence for the companion)
            "SAFE_FLOOR": ("Safe floor", NORMAL, "Level ground ahead, nothing in the way."),
            "EDGE": ("Edge or step down", WARNING, "A drop is ahead: stairs, a curb or a platform edge."),
            "OBSTACLE": ("Obstacle ahead", WARNING, "Something is in the path, within about 1 m."),
        },
    },
    "paving": {
        "name": "Guiding-block camera",
        "sensors": "ESP32-CAM",
        "what": "What the camera sees on the floor",
        "classes": {
            "PLAIN_FLOOR": ("Plain floor", NORMAL, "No guiding blocks under the cane."),
            "LINE_BLOCK": ("Line block", INFO, "On a guiding line: the path continues."),
            "WARNING_BLOCK": ("Warning block", WARNING, "Warning blocks: a platform edge, stairs or a gate is close."),
            "TRAIN_CROSSING": ("Train crossing", WARNING, "A crossing over the tracks to another platform is here."),
        },
    },
}

# Known readings: key -> (label, unit, decimals). Unknown keys are still shown.
READINGS = {
    "distance_cm": ("Distance to ground", "cm", 0),
    "tilt_deg": ("Cane tilt", "°", 0),
}

RESERVED = {"device_id", "uptime_s", "predicted_class", "confidence", "help", "event", "source"}
CSV_FIELDS = ["received_at", "topic", "device_id", "uptime_s", "event", "predicted_class", "confidence",
              "help", "source", "readings", "late_by_s"]


def _num(value):
    """Numbers that are not available are sent as -1 (or missing)."""
    if value is None:
        return None
    value = float(value)
    if math.isnan(value) or value < 0:
        return None
    return value


def _common(data, classes):
    """Checks shared by status and events. The broker is public: ignore anything that doesn't fit."""
    if not isinstance(data, dict) or data.get("device_id") != DEVICE_ID:
        return None
    cls = str(data.get("predicted_class") or "").upper()
    if cls and cls not in classes:
        return None
    conf = data.get("confidence")
    conf = None if conf is None else float(conf)
    if conf is not None and not 0.0 <= conf <= 1.0:
        return None
    return {
        "device_id": data["device_id"],
        "uptime_s": int(data["uptime_s"]),
        "predicted_class": cls,
        "confidence": conf,
        "help": bool(int(data.get("help") or 0)),
        "source": str(data.get("source") or ""),
    }


def parse_status(payload: bytes, classes):
    """C3 v5 draft status. Returns a dict, or None if it doesn't fit."""
    try:
        data = json.loads(payload.decode())
        row = _common(data, classes)
        if row is None or not row["predicted_class"] or row["confidence"] is None:
            return None
        readings = {}
        for key, value in data.items():
            if key in RESERVED or isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            readings[key] = _num(value)
        row["readings"] = readings
        row["event"] = ""
        return row
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None


def parse_event(payload: bytes, classes):
    """C3 v5 draft event. Needs an UPPER_SNAKE_CASE event name."""
    try:
        data = json.loads(payload.decode())
        row = _common(data, classes)
        event = str(data.get("event") or "") if isinstance(data, dict) else ""
        if row is None or not event or not event.replace("_", "").isalnum():
            return None
        row["event"] = event.upper()
        row["readings"] = {}
        return row
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None


class Store:
    """Thread-safe store: the MQTT thread (or the simulator) writes, the dashboard reads.

    Current data: a status is current only if it is the newest the cane has sent and it
    arrived on time, judged by the cane's clock (uptime_s). One that was held up on the way
    (after a reconnect, or out of order) is logged with late_by_s but never shown as live.

    Help: shown as soon as HELP_REQUEST arrives, without waiting for the next status, and
    kept even if the cane goes quiet, until the cane says it is over (HELP_CLEARED, or a
    newer status with help 0). An older message never undoes a newer one."""

    def __init__(self, classes, max_points=900, log_path=None):
        self.classes = classes
        self.lock = threading.Lock()
        self.status = deque(maxlen=max_points)
        self.events = deque(maxlen=300)
        self.online = None               # True / False / None (unknown)
        self.broker_connected = False
        self.last_status_at = None
        self.fresh = False               # a current status has arrived in this session (see _new_session)
        self.rejected = 0
        self.late = 0
        # The cane's clock. A session starts each time the cane connects (its "1" on
        # device/online); uptime_s may restart then, after a reboot.
        self.session = 0
        self.boot_at = None              # our time when this session's uptime_s was 0
        self.last_uptime = None          # uptime_s of the newest status shown as current
        self.maybe_restart = None        # (boot_at, received) of the last late status, see _is_current()
        # Help, as the cane last said it, and which message said it
        self.help_active = False
        self.help_since = None
        self.help_mark = None            # (session, uptime_s)
        self.log_path = log_path
        if log_path:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, "w", newline="") as f:
                csv.DictWriter(f, CSV_FIELDS).writeheader()

    def _log(self, topic, row):
        if not self.log_path:
            return
        out = {k: v for k, v in row.items() if k in CSV_FIELDS}
        out["topic"] = topic
        out["readings"] = json.dumps(row.get("readings") or {})
        with open(self.log_path, "a", newline="") as f:
            csv.DictWriter(f, CSV_FIELDS, extrasaction="ignore").writerow(out)

    def _new_session(self):
        """The cane connected again: its uptime_s may have restarted, and nothing it sent
        before counts as live until a status from this session arrives. History and an
        active help request are kept (PR #15 review, quick reconnect)."""
        self.session += 1
        self.fresh = False
        self.boot_at = None
        self.last_uptime = None
        self.maybe_restart = None

    def _is_current(self, uptime, now):
        """Is this status current, by the cane's clock? Returns (current, seconds late).
        Call with self.lock held."""
        boot = now - timedelta(seconds=uptime)
        if self.boot_at is None or boot < self.boot_at:
            self.boot_at = boot          # first status of the session, or a quicker one: a better estimate
        late = (boot - self.boot_at).total_seconds()
        older = self.last_uptime is not None and uptime < self.last_uptime
        if late <= LATE_AFTER_S and not older:
            self.maybe_restart = None
            return True, 0.0
        # Late or out of order. Or the cane restarted and its "1" was lost: then its statuses
        # keep arriving on time for a new boot time. Two that agree on it, at least a second
        # apart (a burst of held-up messages arrives all at once), start a new session.
        prev = self.maybe_restart
        if prev and abs((boot - prev[0]).total_seconds()) <= SAME_BOOT_S and (now - prev[1]).total_seconds() >= 1:
            self._new_session()
            self.boot_at = min(boot, prev[0])
            return True, 0.0
        self.maybe_restart = (boot, now)
        return False, late

    def _set_help(self, active, row, now, strictly_newer=False):
        """Change the help state, unless an older message (same session) is trying to undo a newer one."""
        if self.help_mark and self.help_mark[0] == self.session:
            last = self.help_mark[1]
            if row["uptime_s"] < last or (strictly_newer and row["uptime_s"] == last):
                return
        if active and not self.help_active:
            self.help_since = now
        self.help_active = active
        self.help_mark = (self.session, row["uptime_s"])

    def handle(self, topic_suffix, payload: bytes, retained=False, now=None):
        """Validate one message and store it. Returns the stored row or None.
        retained: the broker's stored copy, sent when we (re)subscribe; not news from the cane."""
        now = now or datetime.now()
        if topic_suffix == T_ONLINE:
            value = payload.decode(errors="ignore").strip()
            if value not in ("0", "1"):
                with self.lock:
                    self.rejected += 1
                return None
            with self.lock:
                self.online = value == "1"
                if value == "1" and not retained:
                    self._new_session()   # the cane just connected
            row = {"received_at": now.isoformat(timespec="seconds"), "event": "ONLINE" if value == "1" else "OFFLINE"}
            self._log(topic_suffix, row)
            return row
        if topic_suffix == T_STATUS:
            row = parse_status(payload, self.classes)
        elif topic_suffix == T_EVENTS:
            row = parse_event(payload, self.classes)
        else:
            return None
        if row is None:
            with self.lock:
                self.rejected += 1
            return None
        row["received_at"] = now.isoformat(timespec="seconds")
        row["_t"] = now
        with self.lock:
            if topic_suffix == T_STATUS:
                current, late = self._is_current(row["uptime_s"], now)
                if current:
                    self.status.append(row)
                    self.last_status_at = now
                    self.fresh = True
                    self.last_uptime = row["uptime_s"]
                    self.online = True      # a current, valid status proves the cane is alive
                    # help 0 only ends help if it is newer than the message that started it
                    self._set_help(row["help"], row, now, strictly_newer=not row["help"])
                else:
                    row["late_by_s"] = round(late, 1)
                    self.late += 1          # logged below, but not shown as current
            else:
                self.events.append(row)
                if row["event"] == "HELP_REQUEST":
                    self._set_help(True, row, now)    # at once, without waiting for the next status
                elif row["event"] == "HELP_CLEARED":
                    self._set_help(False, row, now)
        self._log(topic_suffix, row)
        return row

    def snapshot(self):
        with self.lock:
            age = (datetime.now() - self.last_status_at).total_seconds() if self.last_status_at else None
            return {
                "status": list(self.status),
                "events": list(self.events),
                "online": self.online,
                "broker_connected": self.broker_connected,
                "status_age_s": age,
                "stale": age is None or age > STALE_AFTER_S or not self.fresh,
                "rejected": self.rejected,
                "late": self.late,
                "help_active": self.help_active,
                "help_since": self.help_since,
            }


def with_gaps(points, value):
    """x and y lists for a chart, with a break (None) wherever the cane sent nothing
    for longer than STALE_AFTER_S, so an outage shows as a gap and not as a line.
    The third list holds the point behind each x (None at a break)."""
    xs, ys, rows = [], [], []
    prev = None
    for p in points:
        if prev is not None and (p["_t"] - prev).total_seconds() > STALE_AFTER_S:
            xs.append(prev + (p["_t"] - prev) / 2)
            ys.append(None)
            rows.append(None)
        xs.append(p["_t"])
        ys.append(value(p))
        rows.append(p)
        prev = p["_t"]
    return xs, ys, rows


def new_log_path(tag):
    return DATA_DIR / f"stage3_{tag}_{datetime.now():%Y%m%d_%H%M%S}.csv"


# --- Live: MQTT -----------------------------------------------------------------

def start_mqtt(store: Store, client_id):
    """Connect in a background thread and feed device/# messages into the store."""
    cfg = load_config()
    prefix = cfg["prefix"]
    client = make_client(cfg, client_id)

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"[mqtt] connect failed: {reason_code}")
            return
        with store.lock:
            store.broker_connected = True
        c.subscribe(prefix + "device/#", qos=1)
        print(f"[mqtt] connected to {cfg['host']}:{cfg['port']}, subscribed to {prefix}device/#")

    def on_disconnect(c, userdata, flags, reason_code, properties):
        with store.lock:
            store.broker_connected = False
        print(f"[mqtt] disconnected: {reason_code} (reconnecting)")

    def on_message(c, userdata, msg):
        if msg.topic.startswith(prefix):
            store.handle(msg.topic[len(prefix):], msg.payload, retained=bool(msg.retain))

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.connect_async(cfg["host"], cfg["port"], keepalive=30)
    client.loop_start()
    return client


# --- Without MQTT: built-in simulation -------------------------------------------

class Simulator:
    """A fake cane that makes C3 v5 draft payloads. send(topic_suffix, text) decides
    where they go: into a Store (simulation mode, through the same checks as live
    data) or onto the broker (fake_publisher_v5.py). Clearly fake: never use its
    output as test evidence for the report."""

    def __init__(self, send, preset: str, every_s=STATUS_EVERY_S, seed=None, help_chance=0.01, help_at=None):
        self.send = send
        self.preset = preset
        self.every_s = every_s
        self.rng = random.Random(seed)
        self.help_chance = help_chance
        self.help_at = help_at   # seconds after start, for a repeatable help test
        self.codes = list(PRESETS[preset]["classes"])
        self.normal = self.codes[0]
        self.start = time.time()
        self.cls = self.normal
        self.hold = 0            # beats left in the current non-normal class
        self.help_beats = 0
        self.distance = 95.0
        self.tilt = 20.0

    def _send(self, suffix, data):
        self.send(suffix, json.dumps(data))

    def run_forever(self, announce=True):
        """announce: send "1" on device/online first (fake_publisher_v5 does it on every connect instead)."""
        if announce:
            self.send(T_ONLINE, "1")
        while True:
            self._step()
            time.sleep(self.every_s)

    def start_thread(self):
        threading.Thread(target=self.run_forever, daemon=True).start()
        return self

    def _step(self):
        uptime = int(time.time() - self.start)
        before = self.cls
        if self.hold > 0:
            self.hold -= 1
            if self.hold == 0:
                self.cls = self.normal
        elif self.rng.random() < 0.12:
            self.cls = self.rng.choice(self.codes[1:])
            self.hold = self.rng.randint(2, 5)
        conf = round(self.rng.uniform(0.55, 0.99), 2)

        # Like the real button: HELP_REQUEST goes out the moment help is pressed (here, just
        # after this heartbeat) and the status says help 1 only from the next heartbeat, so the
        # dashboard has to act on the event alone for up to 2 s (PR #15 review)
        help_event = None
        pressed = False
        due = self.help_at is not None and uptime >= self.help_at
        if self.help_beats == 0 and (due or self.rng.random() < self.help_chance):
            self.help_at = None
            pressed = True
            help_event = {"device_id": DEVICE_ID, "uptime_s": uptime, "event": "HELP_REQUEST",
                          "predicted_class": self.cls, "source": "SOS_BUTTON_3S"}
        elif self.help_beats > 0:
            self.help_beats -= 1
            if self.help_beats == 0:
                help_event = {"device_id": DEVICE_ID, "uptime_s": uptime, "event": "HELP_CLEARED",
                              "predicted_class": self.cls}

        status = {"device_id": DEVICE_ID, "uptime_s": uptime, "predicted_class": self.cls,
                  "confidence": conf, "help": int(self.help_beats > 0)}
        if self.preset == "ground":
            target = {"SAFE_FLOOR": 95, "EDGE": 140, "OBSTACLE": 45}[self.cls]
            self.distance += (target - self.distance) * 0.6 + self.rng.uniform(-3, 3)
            self.tilt = min(70.0, max(5.0, self.tilt + self.rng.uniform(-4, 4)))
            status["distance_cm"] = round(self.distance)
            status["tilt_deg"] = round(self.tilt)
        self._send(T_STATUS, status)

        if self.cls != before:
            self._send(T_EVENTS, {"device_id": DEVICE_ID, "uptime_s": uptime, "event": "CLASS_CHANGED",
                                  "predicted_class": self.cls, "confidence": conf})
        if pressed:
            self.help_beats = 8
        if help_event:
            self._send(T_EVENTS, help_event)


def simulate_into(store: Store, preset: str):
    """Simulation mode for the dashboard: no MQTT, the fake cane writes straight into the store."""
    return Simulator(lambda suffix, text: store.handle(suffix, text.encode()), preset).start_thread()
