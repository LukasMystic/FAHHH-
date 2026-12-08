"""Automated checks for the Stage 3 dashboard's data layer (stage3_common.py).

Run from dashboard/ (no broker needed):
    python -m pytest -q test_stage3_common.py
"""

import json
from datetime import datetime, timedelta

from fake_publisher_v5 import announce_online, invalid_messages
from mqtt_common import T_EVENTS, T_ONLINE, T_STATUS
from stage3_common import PRESETS, STALE_AFTER_S, WARNING, Simulator, Store, parse_event, parse_status, with_gaps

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


def test_fake_cane_sends_help_request_before_any_status_says_help():
    # Like the real button: the event first, help 1 in the status only from the next heartbeat
    sent = []
    store = Store(GROUND)

    def send(suffix, text):
        sent.append((suffix, json.loads(text)))
        store.handle(suffix, text.encode())
    sim = Simulator(send, "ground", seed=1, help_chance=0.0, help_at=0)
    sim._step()
    assert [d["help"] for s, d in sent if s == T_STATUS] == [0]
    assert [d["event"] for s, d in sent if s == T_EVENTS] == ["HELP_REQUEST"]
    assert store.snapshot()["help_active"] is True         # from the event alone
    sim._step()
    assert [d["help"] for s, d in sent if s == T_STATUS] == [0, 1]
    assert store.snapshot()["help_active"] is True


def test_fake_cane_says_online_again_after_every_connect():
    sent = []

    class FakeClient:
        def publish(self, topic, payload, qos=0, retain=False):
            sent.append((topic, payload, retain))
    announce_online(FakeClient(), "sic8/fahhh/")
    assert sent == [("sic8/fahhh/device/online", "1", True)]


# --- Help: shown at once, kept until the cane says it is over (PR #15 review) -------------------

def at(t0, seconds):
    return t0 + timedelta(seconds=seconds)


def help_event(name, uptime):
    return json.dumps({"device_id": "unit-01", "uptime_s": uptime, "event": name}).encode()


def test_help_request_shows_before_the_next_status():
    t0 = datetime.now() - timedelta(seconds=3)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=10, help=0), now=t0)
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 11), now=at(t0, 1))
    snap = store.snapshot()
    assert snap["help_active"] is True and snap["help_since"] == at(t0, 1)


def test_an_older_status_does_not_cancel_a_newer_help_request():
    # Sent in the same second as the request, just before it, but arrives just after it
    t0 = datetime.now() - timedelta(seconds=3)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=10), now=t0)
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 11), now=at(t0, 1))
    store.handle(T_STATUS, status(uptime_s=11, help=0), now=at(t0, 1.1))
    assert store.snapshot()["help_active"] is True
    store.handle(T_STATUS, status(uptime_s=13, help=1), now=at(t0, 3))
    assert store.snapshot()["help_active"] is True


def test_help_ends_with_help_cleared_or_a_newer_status():
    t0 = datetime.now() - timedelta(seconds=10)
    store = Store(GROUND)
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 11), now=at(t0, 1))
    store.handle(T_EVENTS, help_event("HELP_CLEARED", 15), now=at(t0, 5))
    assert store.snapshot()["help_active"] is False
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 17), now=at(t0, 7))
    store.handle(T_STATUS, status(uptime_s=19, help=0), now=at(t0, 9))   # HELP_CLEARED was lost (QoS 0)
    assert store.snapshot()["help_active"] is False


def test_a_late_help_cleared_does_not_cancel_a_newer_request():
    t0 = datetime.now() - timedelta(seconds=10)
    store = Store(GROUND)
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 20), now=at(t0, 1))
    store.handle(T_EVENTS, help_event("HELP_CLEARED", 15), now=at(t0, 2))    # from an earlier request
    assert store.snapshot()["help_active"] is True


def test_emergency_stays_when_the_cane_goes_quiet():
    t0 = datetime.now() - timedelta(seconds=60)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=10), now=t0)
    store.handle(T_EVENTS, help_event("HELP_REQUEST", 11), now=at(t0, 1))
    store.handle(T_ONLINE, b"0", now=at(t0, 45))                             # Last Will
    snap = store.snapshot()
    assert snap["stale"] is True and snap["online"] is False and snap["help_active"] is True


# --- Reconnects: old data is never shown as current (PR #15 review) -----------------------------

def test_regular_heartbeats_are_all_current():
    t0 = datetime.now() - timedelta(seconds=20)
    store = Store(GROUND)
    for i in range(10):
        store.handle(T_STATUS, status(uptime_s=100 + 2 * i), now=at(t0, 2 * i + (0.8 if i % 2 else 0)))  # jitter
    snap = store.snapshot()
    assert snap["late"] == 0 and len(snap["status"]) == 10


def test_held_up_statuses_after_a_reconnect_are_logged_not_shown(tmp_path):
    log = tmp_path / "log.csv"
    t0 = datetime.now() - timedelta(seconds=32)
    store = Store(GROUND, log_path=log)
    store.handle(T_STATUS, status(uptime_s=100), now=t0)
    store.handle(T_STATUS, status(uptime_s=102), now=at(t0, 2))
    for uptime in (104, 106, 108):      # the link stalls, then three held-up statuses arrive together
        store.handle(T_STATUS, status(uptime_s=uptime, predicted_class="OBSTACLE"), now=at(t0, 30))
    snap = store.snapshot()
    assert snap["late"] == 3
    assert snap["status"][-1]["uptime_s"] == 102      # still the last current status ...
    assert snap["stale"] is True                        # ... which is 30 s old, so the page says No data
    assert ",26.0" in log.read_text()                   # logged with how late it was
    store.handle(T_STATUS, status(uptime_s=132), now=at(t0, 32))     # the next on-time status is current
    snap = store.snapshot()
    assert snap["status"][-1]["uptime_s"] == 132 and snap["stale"] is False


def test_an_out_of_order_status_does_not_replace_a_newer_one():
    t0 = datetime.now() - timedelta(seconds=3)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=100), now=t0)
    store.handle(T_STATUS, status(uptime_s=102, predicted_class="OBSTACLE"), now=at(t0, 2))
    store.handle(T_STATUS, status(uptime_s=101, predicted_class="SAFE_FLOOR"), now=at(t0, 2.1))
    snap = store.snapshot()
    assert snap["status"][-1]["predicted_class"] == "OBSTACLE" and snap["late"] == 1


def test_a_status_held_up_past_the_last_will_does_not_bring_the_cane_back():
    t0 = datetime.now() - timedelta(seconds=50)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=100), now=t0)
    store.handle(T_ONLINE, b"0", now=at(t0, 45))
    store.handle(T_STATUS, status(uptime_s=102), now=at(t0, 46))     # sent at t0 + 2 s, 44 s late
    assert store.snapshot()["online"] is False


def test_the_brokers_stored_online_flag_does_not_make_old_data_current():
    # When the dashboard reconnects, the broker first resends its retained "1": not news from the cane
    t0 = datetime.now() - timedelta(seconds=30)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=100), now=t0)
    store.handle(T_ONLINE, b"1", retained=True, now=at(t0, 30))
    store.handle(T_STATUS, status(uptime_s=104), now=at(t0, 30))     # held up for 26 s
    assert store.snapshot()["late"] == 1


def test_a_quick_reconnect_does_not_show_the_previous_sessions_data_as_live():
    # The cane drops and reconnects within 6 s: its old status is still young, but it is from
    # the previous session, so it is not live until the new session's first status arrives
    t0 = datetime.now() - timedelta(seconds=3)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=100, help=1), now=t0)
    store.handle(T_ONLINE, b"1", now=at(t0, 2))                      # live "1": a new session
    snap = store.snapshot()
    assert snap["stale"] is True                                     # not live, though only 3 s old
    assert len(snap["status"]) == 1 and snap["help_active"] is True  # history and help are kept
    store.handle(T_STATUS, status(uptime_s=2, help=1), now=at(t0, 3))
    snap = store.snapshot()
    assert snap["stale"] is False and len(snap["status"]) == 2 and snap["help_active"] is True


def test_the_brokers_stored_online_flag_keeps_live_data_live():
    # The retained "1" sent when the dashboard (re)subscribes is not a new session
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=100))
    store.handle(T_ONLINE, b"1", retained=True)
    assert store.snapshot()["stale"] is False


def test_after_the_cane_restarts_its_new_uptime_is_current():
    t0 = datetime.now() - timedelta(seconds=20)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=500), now=t0)
    store.handle(T_ONLINE, b"1", now=at(t0, 18))                     # connected again after a reboot
    store.handle(T_STATUS, status(uptime_s=8), now=at(t0, 20))
    snap = store.snapshot()
    assert snap["late"] == 0 and snap["status"][-1]["uptime_s"] == 8 and snap["stale"] is False


def test_a_restart_is_recognised_even_if_its_online_message_is_lost():
    t0 = datetime.now() - timedelta(seconds=22)
    store = Store(GROUND)
    store.handle(T_STATUS, status(uptime_s=500), now=t0)
    store.handle(T_STATUS, status(uptime_s=8), now=at(t0, 20))       # looks old at first
    store.handle(T_STATUS, status(uptime_s=10), now=at(t0, 22))      # same boot time, 2 s later: a restart
    snap = store.snapshot()
    assert snap["late"] == 1 and snap["status"][-1]["uptime_s"] == 10 and snap["stale"] is False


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


def test_train_crossing_is_a_paving_class_and_a_warning():
    """4th camera class, agreed by all four on 8 Dec. Not valid for the ground classifier."""
    raw = json.dumps({"device_id": "unit-01", "uptime_s": 5, "predicted_class": "TRAIN_CROSSING",
                      "confidence": 0.86, "help": 0}).encode()
    assert parse_status(raw, PAVING) is not None
    assert parse_status(raw, GROUND) is None
    assert PAVING["TRAIN_CROSSING"][1] == WARNING
