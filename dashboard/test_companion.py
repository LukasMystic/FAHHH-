"""Automated checks for the LLM companion (companion.py). No network and no API key needed:
the AI is replaced by a fake. Run from dashboard/:
    python -m pytest -q test_companion.py
"""

import json
from datetime import datetime, timedelta

import companion as c
from mqtt_common import T_EVENTS, T_ONLINE, T_STATUS
from stage3_common import PRESETS, Store

GROUND = PRESETS["ground"]["classes"]


def status(uptime, cls="SAFE_FLOOR", conf=0.91, help=0, distance=95, tilt=18):
    return json.dumps({"device_id": "unit-01", "uptime_s": uptime, "predicted_class": cls, "confidence": conf,
                       "help": help, "distance_cm": distance, "tilt_deg": tilt}).encode()


def event(uptime, name, cls="", conf=None):
    data = {"device_id": "unit-01", "uptime_s": uptime, "event": name}
    if cls:
        data["predicted_class"] = cls
    if conf is not None:
        data["confidence"] = conf
    return json.dumps(data).encode()


def live_store(now=None):
    """A cane that is online now: safe floor, then an edge warning, then safe floor again."""
    now = now or datetime.now()
    s = Store(GROUND)
    s.handle(T_ONLINE, b"1", now=now - timedelta(seconds=10))
    s.handle(T_STATUS, status(2), now=now - timedelta(seconds=8))
    s.handle(T_STATUS, status(4, "EDGE", 0.84, distance=140), now=now - timedelta(seconds=6))
    s.handle(T_EVENTS, event(4, "CLASS_CHANGED", "EDGE", 0.84), now=now - timedelta(seconds=6))
    s.handle(T_STATUS, status(6, conf=0.93), now=now - timedelta(seconds=4))
    s.handle(T_EVENTS, event(6, "CLASS_CHANGED", "SAFE_FLOOR", 0.93), now=now - timedelta(seconds=4))
    s.handle(T_STATUS, status(8, conf=0.9, tilt=-1), now=now - timedelta(seconds=2))
    return s


class FakeLLM:
    model = "fake-model"

    def __init__(self, reply="", error=None):
        self.reply, self.error, self.calls = reply, error, []

    def ask(self, system, prompt):
        self.calls.append((system, prompt))
        if self.error:
            raise self.error
        return self.reply


# --- facts -------------------------------------------------------------------------------------------

def test_facts_for_a_live_cane():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    assert f["cane_state"] == "Online"
    assert f["data_source"].startswith("live")
    assert "Safe floor" in f["current_prediction"] and "90%" in f["current_prediction"]
    assert f["readings_now"]["Cane tilt"] == "not available"          # -1 from the cane
    assert f["readings_now"]["Distance to ground"] == "95 cm"
    assert f["warnings_in_window"] == "1"
    assert f["help"] == "not active"
    assert len(f["recent_changes"]) == 2


def test_facts_when_the_cane_is_quiet_say_old_and_not_available():
    now = datetime.now()
    s = live_store(now - timedelta(seconds=30))                           # last status 32 s ago
    f = c.build_facts(s.snapshot(), "ground", 5, simulated=False, now=now)
    assert f["cane_state"].startswith("No data")
    assert f["current_prediction"].startswith("not available")
    assert "old, not live" in f["last_known_prediction"]
    assert "readings_now" not in f and "last_known_readings" in f


def test_facts_with_no_data_at_all():
    f = c.build_facts(Store(GROUND).snapshot(), "ground", 5, simulated=False)
    assert f["last_status"].startswith("not available")
    assert f["share_of_time"].startswith("not available")
    assert "last_known_prediction" not in f


def test_offline_and_help_are_in_the_facts():
    now = datetime.now()
    s = live_store(now)
    s.handle(T_EVENTS, event(9, "HELP_REQUEST"), now=now)
    s.handle(T_ONLINE, b"0", now=now)
    f = c.build_facts(s.snapshot(), "ground", 5, simulated=False, now=now)
    assert f["cane_state"].startswith("Offline")
    assert f["help"].startswith("ACTIVE")
    assert f["help_requests_in_window"] == "1"


def test_simulation_is_labelled():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=True)
    assert f["data_source"].startswith("SIMULATION")


def test_model_facts_are_the_real_held_out_numbers():
    text = " ".join(c.MODEL_FACTS["ground"] + c.MODEL_FACTS["paving"])
    for number in ("0.68", "69%", "73.5%", "87%"):
        assert number in text


# --- number check ------------------------------------------------------------------------------------

def test_number_check_accepts_numbers_from_the_facts():
    block = "- confidence: 91%\n- distance: 95 cm\n- macro F1 0.68\n- time 14:03:22"
    assert c.check_numbers("Confidence 91%, the floor is 95 cm away, F1 0.68, at 14:03:22.", block) == []
    assert c.check_numbers("F1 is 68% and confidence 0,91", block) == []       # 0.68 as %, Indonesian comma


def test_number_check_rejects_invented_numbers():
    block = "- confidence: 91%\n- distance: 95 cm"
    assert c.check_numbers("The distance is 42 cm.", block) == [42.0]
    assert c.check_numbers("Battery at 17%.", block) == [17.0]


# --- answers -----------------------------------------------------------------------------------------

def test_without_a_key_the_offline_summary_answers():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("What's happening now?", f, "en", llm=None, llm_reason="no_key")
    assert r["source"] == "rules" and "no API key" in r["reason"]
    assert "online" in r["text"] and "Safe floor" in r["text"]


def test_ai_answer_is_shown_when_its_numbers_are_in_the_facts():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    llm = FakeLLM("The cane is online and sees safe floor, 90% confidence. One warning in the last 5 minutes.")
    r = c.answer("What's happening now?", f, "en", llm=llm)
    assert r["source"] == "ai" and r["text"].startswith("The cane is online")
    system, prompt = llm.calls[0]
    assert "Use ONLY the facts" in system and "Answer in English" in system
    assert "FACTS" in prompt and "What's happening now?" in prompt


def test_ai_answer_with_an_invented_number_is_replaced():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("How far is the floor?", f, "en", llm=FakeLLM("The floor is 37 cm away."))
    assert r["source"] == "rules" and "not in the data" in r["reason"]


def test_ai_errors_fall_back_and_say_why():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("Apa yang terjadi sekarang?", f, "auto", llm=FakeLLM(error=c.CompanionError("quota")))
    assert r["source"] == "rules" and r["lang"] == "id" and "kuota" in r["reason"]
    assert "Tongkat online" in r["text"] and "Lantai aman" in r["text"]
    assert "_current" not in r["facts_block"]


def test_questions_too_close_together_do_not_call_the_ai():
    import time
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    llm = FakeLLM("ok")
    r = c.answer("Now?", f, "en", llm=llm, last_call=time.time())
    assert r["source"] == "rules" and not llm.calls


def test_language_choice():
    assert c.answer_lang("auto", "Apa yang terjadi sekarang?") == "id"
    assert c.answer_lang("auto", "Kenapa ada peringatan?") == "id"
    assert c.answer_lang("auto", "What's happening now?") == "en"
    assert c.answer_lang("id", "What's happening now?") == "id"
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    system, _ = c.build_prompt("x", c.facts_text(f), "id", "companion")
    assert "Answer in Indonesian" in system


def test_offline_summary_in_both_languages_mentions_help_first():
    now = datetime.now()
    s = live_store(now)
    s.handle(T_EVENTS, event(9, "HELP_REQUEST"), now=now)
    f = c.build_facts(s.snapshot(), "ground", 5, simulated=True, now=now)
    en = c.fallback_answer(f, "en")
    idn = c.fallback_answer(f, "id")
    assert en.startswith("Note: this is simulated") and "asked for help" in en
    assert idn.startswith("Catatan: ini data simulasi") and "meminta bantuan" in idn


def test_team_mode_offline_summary_can_give_the_model_facts():
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    assert "0.68" in c.fallback_answer(f, "en", "team", "How accurate is the model?")
    assert "0.68" not in c.fallback_answer(f, "en", "companion", "How accurate is the model?")


def test_ui_text_exists_in_both_languages():
    assert set(c.UI["en"]) == set(c.UI["id"])
    for reason in c.REASONS.values():
        assert set(reason) == {"en", "id"}


# --- Gemini retries (fake client, no network) --------------------------------------------------------

class FakeClient:
    """Answers per model from a script: a string is a reply, an exception is raised."""
    def __init__(self, script):
        self.script, self.calls = {m: list(v) for m, v in script.items()}, []

    def generate(self, model):
        self.calls.append(model)
        step = self.script[model].pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def fake_gemini(script, models):
    llm = c.GeminiLLM.__new__(c.GeminiLLM)
    llm.model, llm.models, llm.last_model = models[0], models, models[0]
    client = FakeClient(script)
    llm._call = lambda model, system, prompt, thinking=True: client.generate(model)
    return llm, client


def test_busy_model_is_retried_then_the_next_model_answers(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: None)
    busy = Exception("503 UNAVAILABLE. This model is currently experiencing high demand.")
    llm, client = fake_gemini({"a": [busy, busy], "b": ["ok from b"]}, ["a", "b"])
    assert llm.ask("s", "p") == "ok from b"
    assert client.calls == ["a", "a", "b"] and llm.last_model == "b"


def test_all_models_busy_gives_the_busy_reason(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: None)
    busy = Exception("503 UNAVAILABLE")
    llm, _ = fake_gemini({"a": [busy, busy], "b": [busy, busy]}, ["a", "b"])
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("Now?", f, "en", llm=llm)
    assert r["source"] == "rules" and "busy" in r["reason"]


def test_unknown_or_rate_limited_model_moves_on_without_waiting(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("no wait expected")))
    llm, client = fake_gemini({"a": [Exception("404 NOT_FOUND")], "b": [Exception("429 RESOURCE_EXHAUSTED")],
                               "c": ["fine"]}, ["a", "b", "c"])
    assert llm.ask("s", "p") == "fine" and client.calls == ["a", "b", "c"]


def test_a_bad_key_stops_at_once():
    llm, client = fake_gemini({"a": [Exception("400 API key not valid")], "b": ["x"]}, ["a", "b"])
    try:
        llm.ask("s", "p")
        assert False, "should raise"
    except c.CompanionError as exc:
        assert exc.reason == "error" and client.calls == ["a"]


def test_answer_names_the_model_that_answered(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: None)
    llm, _ = fake_gemini({"a": [Exception("503"), Exception("503")], "b": ["The cane is online."]}, ["a", "b"])
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("Now?", f, "en", llm=llm)
    assert r["source"] == "ai" and r["model"] == "b"


def test_deadline_exceeded_moves_to_the_next_model_without_waiting(monkeypatch):
    monkeypatch.setattr(c.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("no wait expected")))
    late = Exception("504 DEADLINE_EXCEEDED. Deadline expired before operation could complete.")
    llm, client = fake_gemini({"a": [late], "b": ["fine"]}, ["a", "b"])
    assert llm.ask("s", "p") == "fine" and client.calls == ["a", "b"]


def test_all_models_late_gives_the_busy_reason():
    late = Exception("504 DEADLINE_EXCEEDED")
    llm, _ = fake_gemini({"a": [late], "b": [late]}, ["a", "b"])
    f = c.build_facts(live_store().snapshot(), "ground", 5, simulated=False)
    r = c.answer("Now?", f, "en", llm=llm)
    assert r["source"] == "rules" and "busy" in r["reason"]


def test_a_thinking_error_retries_the_same_model_without_thinking():
    llm = c.GeminiLLM.__new__(c.GeminiLLM)
    llm.model, llm.models, llm.last_model = "a", ["a"], "a"
    seen = []

    def call(model, system, prompt, thinking=True):
        seen.append(thinking)
        if thinking:
            raise Exception("400 INVALID_ARGUMENT: thinking_level is not supported for this model")
        return "ok"
    llm._call = call
    assert llm.ask("s", "p") == "ok" and seen == [True, False]


def test_the_total_budget_stops_trying_more_models(monkeypatch):
    clock = iter([0, 0, 50, 50, 50, 50])                     # the first model takes 50 s
    monkeypatch.setattr(c.time, "monotonic", lambda: next(clock))
    late = Exception("504 DEADLINE_EXCEEDED")
    llm, client = fake_gemini({"a": [late], "b": ["never asked"]}, ["a", "b"])
    try:
        llm.ask("s", "p")
        assert False, "should raise"
    except c.CompanionError as exc:
        assert exc.reason == "busy" and client.calls == ["a"]


def test_train_crossing_is_explained_in_both_languages():
    """The camera model's 4th class (agreed 8 Dec) reaches the facts and the offline summary, in EN and ID."""
    now = datetime.now()
    s = Store(PRESETS["paving"]["classes"])
    s.handle(T_ONLINE, b"1", now=now - timedelta(seconds=4))
    s.handle(T_STATUS, json.dumps({"device_id": "unit-01", "uptime_s": 2, "predicted_class": "TRAIN_CROSSING",
                                   "confidence": 0.86, "help": 0}).encode(), now=now - timedelta(seconds=2))
    facts = c.build_facts(s.snapshot(), "paving", 5, simulated=False)
    assert "Train crossing" in facts["current_prediction"] and "86%" in facts["current_prediction"]
    assert "Train crossing" in c.facts_text(facts)
    assert "train crossing" in " ".join(facts["model_facts"]).lower()
    en = c.fallback_answer(facts, "en")
    idn = c.fallback_answer(facts, "id")
    assert "Train crossing" in en and "86%" in en
    assert "Perlintasan" in idn and "86%" in idn
