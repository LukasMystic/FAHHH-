"""Automated checks for the Stage 3 dashboard's data layer (stage3_common.py).

Run from dashboard/ (no broker needed):
    python -m pytest -q test_stage3_common.py
"""

import json
from datetime import datetime, timedelta

from fake_publisher_v5 import invalid_messages
from mqtt_common import T_EVENTS, T_ONLINE, T_STATUS
from stage3_common import PRESETS, STALE_AFTER_S, Simulator, Store, parse_event, parse_status, with_gaps

GROUND = PRESETS["ground"]["classes"]
PAVING = PRESETS["paving"]["classes"]


def status(**changes):
    data = {"device_id": "unit-01", "uptime_s": 10, "predicted_class": "EDGE", "confidence": 0.91, "help": 0,
            "distance_cm": 140, "tilt_deg": 18}
    data.update(changes)
    return json.dumps(data).encode()


# --- parse_status -----------------------------------------------------------------

def test_valid_status_is_read():
    row = parse_status(status(), GROUND)
    assert row["predicted_class"] == "EDGE"
    assert row["confidence"] == 0.91
    assert row["help"] is False
    assert row["readings"] == {"distance_cm": 140.0, "tilt_deg": 18.0}


def test_minus_one_means_no_reading():
    row = parse_status(status(tilt_deg=-1), GROUND)
    assert row["readings"]["tilt_deg"] is None


def test_class_names_are_case_insensitive():
    assert parse_status(status(predicted_class="edge"), GROUND)["predicted_class"] == "EDGE"


def test_status_without_readings_is_fine():
    data = {"device_id": "unit-01", "uptime_s": 3, "predicted_class": "WARNING_BLOCK", "confidence": 0.7, "help": 1}
    row = parse_status(json.dumps(data).encode(), PAVING)
    assert row["readings"] == {}
    assert row["help"] is True


def test_bad_status_messages_are_rejected():
    bad = [
        b"not json",
        b"[1, 2, 3]",
        status(device_id="unit-99"),
        status(predicted_class="WARNING_BLOCK"),   # a paving class while the preset is ground
        status(predicted_class=""),
        status(confidence=1.5),
        status(confidence=-0.1),
        json.dumps({"device_id": "unit-01", "uptime_s": 1, "predicted_class": "EDGE"}).encode(),  # no confidence
        json.dumps({"device_id": "unit-01", "predicted_class": "EDGE", "confidence": 0.5}).encode(),  # no uptime
    ]
    for payload in bad:
        assert parse_status(payload, GROUND) is None, payload


def test_fake_publisher_invalid_messages_are_all_rejected():
    for preset in PRESETS:
        for why, text in invalid_messages(preset):
            assert parse_status(text.encode(), PRESETS[preset]["classes"]) is None, why


# --- parse_event --------------------------------------------------------------------

def test_help_event_without_class_is_read():
    row = parse_event(json.dumps({"device_id": "unit-01", "uptime_s": 5, "event": "HELP_REQUEST"}).encode(), GROUND)
    assert row["event"] == "HELP_REQUEST"
    assert row["predicted_class"] == ""


def test_bad_events_are_rejected():
    bad = [
        {"device_id": "unit-01", "uptime_s": 5},                                       # no event name
        {"device_id": "unit-01", "uptime_s": 5, "event": "bad name!"},
        {"device_id": "unit-99", "uptime_s": 5, "event": "HELP_REQUEST"},
        {"device_id": "unit-01", "uptime_s": 5, "event": "CLASS_CHANGED", "predicted_class": "NOPE"},
    ]
    for data in bad:
        assert parse_event(json.dumps(data).encode(), GROUND) is None, data


# --- Store: what the dashboard shows ---------------------------------------------------

def test_fresh_status_means_online():
    store = Store(GROUND)
    store.handle(T_STATUS, status())
    snap = store.snapshot()
    assert snap["online"] is True and snap["stale"] is False and len(snap["status"]) == 1


def test_no_status_for_6_s_means_no_data():
    store = Store(GROUND)
    store.handle(T_STATUS, status())
    store.last_status_at = datetime.now() - timedelta(seconds=7)
    assert store.snapshot()["stale"] is True


def test_last_will_means_offline_until_next_status():
    store = Store(GROUND)
    store.handle(T_STATUS, status())
    store.handle(T_ONLINE, b"0")
    assert store.snapshot()["online"] is False
    store.handle(T_STATUS, status())
    assert store.snapshot()["online"] is True


def test_invalid_messages_are_counted_not_stored():
    store = Store(GROUND)
    store.handle(T_STATUS, b"broken")
    store.handle(T_EVENTS, b"{}")
    store.handle(T_ONLINE, b"maybe")
    snap = store.snapshot()
    assert snap["rejected"] == 3 and snap["status"] == [] and snap["events"] == []


def test_csv_log_has_one_row_per_valid_message(tmp_path):
    log = tmp_path / "log.csv"
    store = Store(GROUND, log_path=log)
    store.handle(T_STATUS, status())
    store.handle(T_STATUS, b"broken")
    lines = log.read_text().strip().splitlines()
    assert len(lines) == 2                     # header + one valid message
    assert '"{""distance_cm"": 140.0, ""tilt_deg"": 18.0}"' in lines[1]


# --- Simulator: the fake cane only sends what the dashboard accepts ---------------------------

def test_simulator_payloads_are_all_valid():
    for preset in PRESETS:
        store = Store(PRESETS[preset]["classes"])
        sim = Simulator(lambda suffix, text: store.handle(suffix, text.encode()), preset, seed=1, help_chance=0.05)
        for _ in range(300):
            sim._step()
        snap = store.snapshot()
        assert snap["rejected"] == 0
        assert len(snap["status"]) == 300


def test_help_shows_in_the_same_heartbeat_as_the_help_event():
    sent = []
    sim = Simulator(lambda suffix, text: sent.append((suffix, json.loads(text))), "ground", seed=1,
                    help_chance=0.0, help_at=0)
    sim._step()
    statuses = [d for s, d in sent if s == T_STATUS]
    events = [d["event"] for s, d in sent if s == T_EVENTS]
    assert statuses[0]["help"] == 1
    assert "HELP_REQUEST" in events


# --- Charts: an outage is a gap, not a line ------------------------------------------------

def test_outage_becomes_a_gap_in_the_chart():
    t0 = datetime(2026, 12, 1, 10, 0, 0)
    points = [{"_t": t0 + timedelta(seconds=s), "confidence": 0.8} for s in (0, 2, 4, 4 + STALE_AFTER_S + 40, 50)]
    xs, ys, rows = with_gaps(points, lambda p: p["confidence"])
    assert ys == [0.8, 0.8, 0.8, None, 0.8, 0.8]
    assert rows[3] is None and len(xs) == 6


def test_no_gap_when_heartbeats_are_regular():
    t0 = datetime(2026, 12, 1, 10, 0, 0)
    points = [{"_t": t0 + timedelta(seconds=2 * i), "confidence": 0.5} for i in range(10)]
    _, ys, _ = with_gaps(points, lambda p: p["confidence"])
    assert None not in ys
