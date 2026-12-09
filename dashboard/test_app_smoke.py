"""Smoke test for the dashboard page itself (app.py), run with Streamlit's own test runner.

It renders the Simulation page for both models, opens Titik and asks one question. Titik runs offline here: an
empty GEMINI_API_KEY stops .env from adding the real key (load_dotenv never overrides a set variable), so the
answer is the offline summary and nothing goes to Gemini or the internet. Needs the Streamlit version in
requirements.txt. A few seconds. Writes a simulation CSV log in data/ (git-ignored), like a normal run.

    python -m pytest -q test_app_smoke.py
"""
import time
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).parent / "app.py")


def open_app(monkeypatch, **params):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    at = AppTest.from_file(APP, default_timeout=30)
    for key, value in {"source": "sim", "titik": "1", **params}.items():
        at.query_params[key] = value
    return at.run()


def state(at, key):
    try:
        return at.session_state[key]
    except KeyError:
        return None


def assert_no_errors(at):
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("model", ["ground", "paving"])
def test_simulation_page_renders(monkeypatch, model):
    at = open_app(monkeypatch, model=model)
    assert_no_errors(at)
    assert at.session_state["set_source"].startswith("Simulation")
    page = " ".join(m.value for m in at.markdown)
    assert "Right now" in page and "Events" in page
    assert at.button(key="titik_toggle")          # Titik is on by default


def test_titik_can_be_switched_off(monkeypatch):
    at = open_app(monkeypatch, titik="0")
    assert_no_errors(at)
    assert "titik_toggle" not in [b.key for b in at.button]


def test_titik_opens_and_answers_offline(monkeypatch):
    at = open_app(monkeypatch)
    at.button(key="titik_toggle").click().run()
    assert_no_errors(at)
    assert state(at, "titik_open")
    box = at.chat_input(key="titik_input")        # the chat box exists only while the panel is open

    box.set_value("What's happening now?").run()
    deadline = time.time() + 15                   # the answer comes from a worker thread
    while state(at, "titik_job") is not None and time.time() < deadline:
        time.sleep(0.3)
        at.run()
    assert_no_errors(at)
    chat = at.session_state["companion_chat"]
    assert [m["role"] for m in chat] == ["user", "assistant"]
    answer = chat[-1]
    assert answer["source"] == "rules" and answer["text"]     # offline summary, no AI
    log = next(m.value for m in at.markdown if "s-chat log" in m.value)
    assert "s-src" in log                         # the answer bubble, with its source line, is on the page


def test_titik_closes(monkeypatch):
    at = open_app(monkeypatch)
    at.button(key="titik_toggle").click().run()
    at.button(key="titik_close").click().run()
    assert_no_errors(at)
    assert not state(at, "titik_open")
    assert not [c for c in at.chat_input if c.key == "titik_input"]
