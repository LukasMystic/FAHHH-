"""LLM companion (F6) for the Stage 3 dashboard: answers questions about the cane in plain language.

The core never depends on it (Stage 3 guideline, section I): if there is no API key, no internet or the
free quota is used up, a rule-based summary answers instead and the rest of the dashboard is unchanged.

How an answer is made
    1. build_facts() turns the dashboard's current snapshot into facts: only values the dashboard really
       has; anything missing is written as "not available". No names, only cane data.
    2. The question, the facts and the rules (SYSTEM_RULES) go to Gemini (free tier, model from .env).
    3. check_numbers(): every number in the answer must appear in the facts (or be the same value as a
       percentage). If not, the answer is not shown and the rule-based summary is shown instead.
    4. Without an LLM, fallback_answer() builds the same kind of summary from the facts, in en or id.

Settings (dashboard/.env, git-ignored; never commit a key):
    GEMINI_API_KEY=...                 free key from Google AI Studio
    GEMINI_MODEL=gemini-3.5-flash (default)
    GEMINI_FALLBACK_MODELS=gemini-3.5-flash-lite,gemini-3.1-flash-lite (default; tried when the first is busy)

Check from the terminal, in dashboard/:
    python companion.py --list-models          # is the key valid, which models can it use
    python companion.py --ask "Apa yang terjadi sekarang?"    # one question, simulated cane, no Streamlit
"""

import argparse
import os
import re
import time
from datetime import datetime, timedelta

from stage3_common import PRESETS, READINGS, WARNING

DEFAULT_MODEL = "gemini-3.5-flash"
DEFAULT_FALLBACK_MODELS = "gemini-3.5-flash-lite,gemini-3.1-flash-lite"   # tried in turn when the first is busy
# (8 Dec 2026, probe: gemini-3.1-flash-lite busy (503), gemini-3.5-flash OK in ~10 s, gemini-2.5-flash-lite gone (404))
TIMEOUT_MS = 25000       # per request; the SDK also sends it to Google as the server deadline
TOTAL_BUDGET_S = 40      # stop trying more models after this, and answer offline
RETRY_WAIT_S = 1.5       # one retry per model after a "busy" (503) answer
MIN_GAP_S = 3            # at most one AI call every 3 s per session (free quota)

LANGS = {"auto": "Auto", "id": "Bahasa Indonesia", "en": "English"}
MODES = {"companion": "Companion (family)", "team": "Team & judges"}

# What the models are, from ml/README.md (PRs #24, #25). Real held-out results only.
MODEL_FACTS = {
    "ground": [
        "Ground classifier (F1): logistic regression on the HC-SR04 distance and the MPU6050 motion readings, "
        "running on the cane's ESP32, one prediction about every 125 ms from the last 1 s of readings.",
        "Tested on recording sessions the model never saw in training (leave-one-session-out, 19 sessions): "
        "macro F1 0.68, safe floor recall 74%, edge recall 69%, obstacle recall 97%, obstacle precision 42%.",
        "It is a prototype for a controlled demo: below the team's target (macro F1 0.85, edge recall 90%). "
        "Main reason: the ultrasonic sensor pointed forward, so it rarely saw the drop at an edge. "
        "Fix planned: record again with the sensor tilted down.",
        "The on-device check on the real cane is still pending.",
    ],
    "paving": [
        "Guiding-block camera (F5): an ESP32-CAM runs an Edge Impulse image model (MobileNetV1 0.25, 96 x 96 "
        "pixels, int8) on about 1 photo per second, and decides on the average of the last 3 photos.",
        "Tested on 249 photos from 5 sessions never used in training: 73.5% accuracy; warning block 87%, "
        "line block 81%, train crossing 86%, plain floor 44% (per single photo: 66.7%).",
        "Classes: plain floor, line block, warning block and train crossing (agreed by the team on 8 Dec).",
        "Weak spot: plain floor. Not yet run on the ESP32-CAM; the camera sends its class to the cane over ESP-NOW.",
    ],
}

SYSTEM_RULES = """You are the SENTRA companion, a helper inside a dashboard for a smart white cane used by a blind or
low-vision passenger in Jakarta train stations. You explain what the cane reports.

Rules:
1. Use ONLY the facts given in the message. Never invent or estimate a sensor value, a confidence, a prediction,
   a time or a count. If something is not in the facts or is marked "not available", say that it is not available.
2. Keep numbers exactly as given (you may write 0.91 as 91%). Do not compute new numbers.
3. If the data source is a simulation, say clearly that it is simulated, not the real cane.
4. If the cane is not sending (No data or Offline), say so first, and say the values are old.
5. If help is active, say that first: the passenger asked for help and the companion should contact or go to them.
6. You are not a safety system. The cane's own vibration and buzzer warn the passenger, with or without you.
   Never give walking directions to the passenger.
7. Be brief: at most 4 short sentences, plain words, no markdown tables.
"""

MODE_RULES = {
    "companion": "The person asking is a family member or companion. Use everyday words; mention the model's "
                 "accuracy only if they ask.",
    "team": "The person asking may be a team member or a judge. You may also explain the model facts and how this "
            "companion works (facts in, rules, number check, offline summary), using only the facts given.",
}

UI = {
    "en": {
        "title": "Ask the companion",
        "intro": "Answers come from the dashboard's own data only. Missing data is said to be missing.",
        "now": "What's happening now?",
        "summary": "Summarise the last {w} minutes",
        "why": "Why did it warn?",
        "accuracy": "How accurate is this model?",
        "placeholder": "Ask about the cane…",
        "send": "Ask",
        "facts": "Data sent to the AI",
        "by_ai": "Answer by Gemini ({model}), checked against the data",
        "by_rules": "Offline summary (no AI): {reason}",
        "clear": "Clear chat",
        "still_busy": "Titik is still answering your last question.",
    },
    "id": {
        "title": "Tanya pendamping",
        "intro": "Jawaban hanya dari data dashboard ini. Data yang tidak ada akan disebut tidak tersedia.",
        "now": "Apa yang terjadi sekarang?",
        "summary": "Ringkas {w} menit terakhir",
        "why": "Kenapa ada peringatan?",
        "accuracy": "Seberapa akurat modelnya?",
        "placeholder": "Tanya tentang tongkat…",
        "send": "Tanya",
        "facts": "Data yang dikirim ke AI",
        "by_ai": "Jawaban Gemini ({model}), sudah dicek dengan data",
        "by_rules": "Ringkasan offline (tanpa AI): {reason}",
        "clear": "Hapus percakapan",
        "still_busy": "Titik masih menjawab pertanyaan sebelumnya.",
    },
}

REASONS = {
    "no_key": {"en": "no API key set", "id": "kunci API belum diisi"},
    "no_sdk": {"en": "google-genai is not installed", "id": "google-genai belum terpasang"},
    "error": {"en": "the AI service could not be reached ({detail})", "id": "layanan AI tidak bisa dihubungi ({detail})"},
    "quota": {"en": "the free AI quota is used up for now", "id": "kuota AI gratis sedang habis"},
    "busy": {"en": "the AI is busy right now (Google's servers are overloaded); try again in a moment",
             "id": "AI sedang sibuk (server Google penuh); coba lagi sebentar lagi"},
    "numbers": {"en": "the AI answer had a number that is not in the data, so it was not shown",
                "id": "jawaban AI berisi angka yang tidak ada di data, jadi tidak ditampilkan"},
    "too_fast": {"en": "please wait a few seconds between questions", "id": "tunggu beberapa detik antar pertanyaan"},
    "empty": {"en": "the AI gave no answer", "id": "AI tidak memberi jawaban"},
}

# Class names in Indonesian, for the offline summary (the AI translates the English facts itself)
CLASS_ID = {
    "SAFE_FLOOR": ("Lantai aman", "Lantai rata di depan, tidak ada penghalang."),
    "EDGE": ("Tepi atau turunan", "Ada turunan di depan: tangga, trotoar, atau tepi peron."),
    "OBSTACLE": ("Ada penghalang", "Ada sesuatu di jalur, dalam jarak sekitar 1 m."),
    "PLAIN_FLOOR": ("Lantai biasa", "Tidak ada guiding block di bawah tongkat."),
    "LINE_BLOCK": ("Guiding block garis", "Di jalur pemandu: jalurnya berlanjut."),
    "WARNING_BLOCK": ("Guiding block peringatan", "Blok peringatan: tepi peron, tangga, atau gerbang sudah dekat."),
    "TRAIN_CROSSING": ("Perlintasan", "Perlintasan menuju peron lain."),
}

_ID_WORDS = {"apa", "yang", "sekarang", "kenapa", "mengapa", "berapa", "bagaimana", "tongkat", "tidak", "ada",
             "sudah", "ini", "itu", "dan", "atau", "menit", "terakhir", "peringatan", "seberapa", "akurat", "ringkas",
             "jelaskan", "kondisi", "lantai", "tolong", "dia", "aman", "di", "ke", "saja", "kah"}


def detect_lang(text):
    words = re.findall(r"[a-zA-Z]+", text.lower())
    hits = sum(w in _ID_WORDS or w.endswith("kah") for w in words)
    return "id" if words and hits / len(words) >= 0.2 else "en"


def answer_lang(choice, question):
    return detect_lang(question) if choice == "auto" else choice


# --- facts -------------------------------------------------------------------------------------------

def _reading(key, value):
    label, unit, decimals = READINGS.get(key, (key.replace("_", " ").capitalize(), "", 1))
    if value is None:
        return label, "not available"
    sep = "" if unit in ("°", "%") else " "
    return label, f"{value:.{decimals}f}{sep}{unit}".rstrip()


def build_facts(snap, preset, window_min, simulated, now=None):
    """Facts for the LLM and the offline summary, from store.snapshot(). Only what the dashboard has."""
    now = now or datetime.now()
    classes = PRESETS[preset]["classes"]
    status, events = snap["status"], snap["events"]
    last = status[-1] if status else None
    live = bool(snap["online"]) and not snap["stale"]
    since = now - timedelta(minutes=window_min)
    recent = [s for s in status if s["_t"] >= since]
    recent_events = [e for e in events if e["_t"] >= since]

    if live:
        state = "Online"
    elif snap["online"] is False:
        state = "Offline (the cane's Last Will arrived)"
    else:
        state = "No data (no status in the last 6 s)"

    facts = {
        "time_now": f"{now:%Y-%m-%d %H:%M:%S}",
        "data_source": "SIMULATION: a built-in fake cane, not the real cane" if simulated else "live, real cane over MQTT",
        "model": f"{PRESETS[preset]['name']} ({PRESETS[preset]['sensors']})",
        "cane_state": state,
        "last_status": f"{last['_t']:%H:%M:%S} ({snap['status_age_s']:.0f} s ago)" if last and snap["status_age_s"] is not None
                       else "not available (no status received yet)",
        "help": (f"ACTIVE since {snap['help_since']:%H:%M:%S}: the passenger asked for help"
                 if snap["help_active"] else "not active"),
    }
    if last and live:
        label, sev, sentence = classes[last["predicted_class"]]
        facts["current_prediction"] = f"{label}: {sentence} Model confidence {last['confidence']:.0%}."
        facts["_current"] = (last["predicted_class"], last["confidence"])     # for the offline summary only
        facts["readings_now"] = {k: v for k, v in (_reading(k, x) for k, x in last["readings"].items())} or "none sent"
    else:
        facts["current_prediction"] = "not available (the cane is not sending now)"
        if last:
            facts["last_known_prediction"] = (f"{classes[last['predicted_class']][0]} at {last['_t']:%H:%M:%S}, "
                                              f"confidence {last['confidence']:.0%} (old, not live)")
            facts["last_known_readings"] = {k: v for k, v in (_reading(k, x) for k, x in last["readings"].items())} \
                or "none sent"
    facts["window"] = f"last {window_min} minutes"
    if recent:
        counts = {}
        for s in recent:
            counts[s["predicted_class"]] = counts.get(s["predicted_class"], 0) + 1
        facts["share_of_time"] = {classes[c][0]: f"{n / len(recent):.0%}" for c, n in counts.items()}
        facts["status_messages_in_window"] = str(len(recent))
    else:
        facts["share_of_time"] = "not available (no status in this window)"
    changes = [e for e in recent_events if e["event"] == "CLASS_CHANGED" and e["predicted_class"]]
    facts["warnings_in_window"] = str(sum(1 for e in changes if classes[e["predicted_class"]][1] == WARNING))
    facts["help_requests_in_window"] = str(sum(1 for e in recent_events if e["event"] == "HELP_REQUEST"))
    facts["recent_changes"] = [f"{e['_t']:%H:%M:%S} {classes[e['predicted_class']][0]}"
                               + (f" ({e['confidence']:.0%})" if e["confidence"] is not None else "")
                               for e in changes[-8:]] or "none in this window"
    facts["class_meanings"] = {label: sentence for label, _, sentence in classes.values()}
    facts["model_facts"] = MODEL_FACTS[preset]
    return facts


def facts_text(facts):
    """The facts as plain text lines, exactly as sent to the LLM and shown on the dashboard."""
    lines = []
    for key, value in facts.items():
        if key.startswith("_"):
            continue                      # internal, not sent
        name = key.replace("_", " ")
        if isinstance(value, dict):
            lines.append(f"- {name}:")
            lines += [f"    - {k}: {v}" for k, v in value.items()]
        elif isinstance(value, list):
            lines.append(f"- {name}:")
            lines += [f"    - {v}" for v in value]
        else:
            lines.append(f"- {name}: {value}")
    return "\n".join(lines)


# --- number check ------------------------------------------------------------------------------------

_NUM = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?")


def _numbers(text):
    out = []
    for m in _NUM.findall(text):
        try:
            out.append(float(m.replace(",", ".")))
        except ValueError:
            pass
    return out


def check_numbers(answer, facts_block):
    """Every number in the answer must be in the facts, allowing 0.91 <-> 91% and rounding to a whole number.
    Returns the list of numbers that are not in the facts (empty = OK)."""
    allowed = set()
    for x in _numbers(facts_block):
        allowed.add(x)
        if x <= 1:
            allowed.add(round(x * 100, 1))          # 0.91 -> 91 (%)
        if x <= 100:
            allowed.add(round(x / 100, 4))          # 91% -> 0.91
        allowed.add(float(round(x)))
    bad = []
    for x in _numbers(answer):
        if x in allowed or any(abs(x - a) <= 0.5 and a >= 2 for a in allowed):
            continue
        bad.append(x)
    return bad


# --- offline summary ---------------------------------------------------------------------------------

def fallback_answer(facts, lang, mode="companion", question=""):
    """Rule-based answer from the facts only, in English or Indonesian."""
    t = []
    sim = facts["data_source"].startswith("SIMULATION")
    help_on = facts["help"].startswith("ACTIVE")
    live = facts["cane_state"] == "Online"
    if lang == "id":
        if sim:
            t.append("Catatan: ini data simulasi, bukan tongkat asli.")
        if help_on:
            t.append(f"Penumpang meminta bantuan ({facts['help'].split(':')[0].replace('ACTIVE since', 'sejak')}). "
                     "Segera hubungi atau datangi dia.")
        if live:
            code, conf = facts["_current"]
            label, sentence = CLASS_ID.get(code, (code, ""))
            t.append(f"Tongkat online. Prediksi sekarang: {label}. {sentence} Keyakinan model {conf:.0%}.")
        else:
            t.append("Tongkat sedang tidak mengirim data, jadi tidak ada prediksi saat ini. "
                     "Peringatan di tongkat tetap bekerja.")
            if "last_known_prediction" in facts:
                t.append(f"Data terakhir (lama): {facts['last_known_prediction']}.")
        t.append(f"Dalam {facts['window'].replace('last', '').replace('minutes', 'menit').strip()} terakhir: "
                 f"{facts['warnings_in_window']} peringatan, {facts['help_requests_in_window']} permintaan bantuan.")
        if mode == "team" and re.search(r"akura|model|akurasi|f1|recall", question.lower()):
            t.append("Fakta model: " + " ".join(facts["model_facts"]))
    else:
        if sim:
            t.append("Note: this is simulated data, not the real cane.")
        if help_on:
            t.append(f"The passenger asked for help ({facts['help'].split(':')[0].replace('ACTIVE since', 'since')}). "
                     "Contact or go to them now.")
        if live:
            t.append(f"The cane is online. Current prediction: {facts['current_prediction']}")
        else:
            t.append("The cane is not sending data, so there is no current prediction. Its own alerts still work.")
            if "last_known_prediction" in facts:
                t.append(f"Last known (old): {facts['last_known_prediction']}.")
        t.append(f"In the {facts['window']}: {facts['warnings_in_window']} warning(s), "
                 f"{facts['help_requests_in_window']} help request(s).")
        if mode == "team" and re.search(r"accura|model|precision|f1|recall", question.lower()):
            t.append("Model facts: " + " ".join(facts["model_facts"]))
    return " ".join(t)


# --- LLM ---------------------------------------------------------------------------------------------

class CompanionError(Exception):
    def __init__(self, reason, detail=""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


class GeminiLLM:
    """Gemini over the google-genai SDK. Created only when a key is set; imported lazily so the
    dashboard runs without the package."""

    def __init__(self, api_key=None, model=None, fallbacks=None):
        self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL
        extra = fallbacks if fallbacks is not None else os.getenv("GEMINI_FALLBACK_MODELS", DEFAULT_FALLBACK_MODELS)
        self.models = [self.model] + [m.strip() for m in extra.split(",") if m.strip() and m.strip() != self.model]
        self.last_model = self.model
        if not self.api_key:
            raise CompanionError("no_key")
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            raise CompanionError("no_sdk")
        self._types = types
        self._client = genai.Client(api_key=self.api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))

    def _thinking(self, model):
        """Keep "thinking" low: these are short answers from given facts, and thinking makes busy models slower.
        Gemini 2.5 Flash/Flash-Lite: budget 0; Gemini 3.x: level "low". None if the SDK doesn't know the field."""
        try:
            if model.startswith("gemini-2.5") and "pro" not in model:
                return self._types.ThinkingConfig(thinking_budget=0)
            if model.startswith("gemini-3"):
                return self._types.ThinkingConfig(thinking_level="low")
        except (TypeError, ValueError, AttributeError):
            pass
        return None

    def _call(self, model, system, prompt, thinking=True):
        extra = {}
        if thinking and self._thinking(model) is not None:
            extra["thinking_config"] = self._thinking(model)
        resp = self._client.models.generate_content(
            model=model, contents=prompt,
            config=self._types.GenerateContentConfig(system_instruction=system, temperature=0.2,
                                                     max_output_tokens=1024, **extra))
        return (getattr(resp, "text", None) or "").strip()

    def ask(self, system, prompt):
        """Try each model in self.models until one answers or TOTAL_BUDGET_S has passed.
        503/500 (busy): one retry after a short wait, then the next model. 504 (deadline), 429 (quota) and
        404 (unknown model): straight to the next model. A 400 about thinking: same model without it.
        Anything else (e.g. a bad key) stops at once. Raises only CompanionError: the dashboard never breaks."""
        start, last = time.monotonic(), ("error", "")
        for model in self.models:
            thinking, attempt = True, 0
            while attempt < 2 and time.monotonic() - start < TOTAL_BUDGET_S:
                attempt += 1
                try:
                    text = self._call(model, system, prompt, thinking)
                    self.last_model = model
                    return text
                except Exception as exc:  # network, key, quota, model name
                    msg = str(exc)
                    if thinking and ("thinking" in msg.lower()) and ("400" in msg or "INVALID_ARGUMENT" in msg):
                        thinking, attempt = False, attempt - 1          # retry this model without it
                        continue
                    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                        last = ("quota", msg[:120])
                        break
                    if "504" in msg or "DEADLINE_EXCEEDED" in msg or "timed out" in msg.lower():
                        last = ("busy", msg[:120])
                        break
                    if any(code in msg for code in ("503", "UNAVAILABLE", "500", "INTERNAL", "overloaded")):
                        last = ("busy", msg[:120])
                        if attempt == 1:
                            time.sleep(RETRY_WAIT_S)
                            continue
                        break
                    if "404" in msg or "NOT_FOUND" in msg:
                        last = ("error", f"model {model} not found")
                        break
                    raise CompanionError("error", msg[:120])   # e.g. a bad key: other models won't help
            if time.monotonic() - start >= TOTAL_BUDGET_S:
                break
        raise CompanionError(*last)

    def probe(self):
        """One tiny request per model: (model, seconds, 'ok' or the error). For checking from the terminal."""
        out = []
        for model in self.models:
            t = time.monotonic()
            try:
                text = self._call(model, "Reply with the single word OK.", "Say OK.")
                out.append((model, time.monotonic() - t, f"ok: {text[:20]!r}"))
            except Exception as exc:
                out.append((model, time.monotonic() - t, str(exc)[:100]))
        return out

    def list_models(self):
        return sorted(m.name for m in self._client.models.list())


def make_llm():
    """GeminiLLM, or None with the reason (no key / no package)."""
    try:
        return GeminiLLM(), None
    except CompanionError as exc:
        return None, exc.reason


def build_prompt(question, facts_block, lang, mode):
    language = {"id": "Answer in Indonesian (Bahasa Indonesia).", "en": "Answer in English."}[lang]
    system = SYSTEM_RULES + "\n" + MODE_RULES[mode] + "\n" + language
    prompt = f"FACTS (the only data you may use):\n{facts_block}\n\nQUESTION:\n{question}"
    return system, prompt


def answer(question, facts, lang_choice="auto", mode="companion", llm=None, llm_reason="no_key", last_call=None):
    """Answer one question. Returns dict(text, source 'ai'|'rules', reason, lang, facts_block, model).
    llm: an object with ask(system, prompt) (GeminiLLM, or a fake in tests); None -> offline summary."""
    lang = answer_lang(lang_choice, question)
    block = facts_text(facts)
    out = {"lang": lang, "facts_block": block, "model": getattr(llm, "model", "")}

    def rules(reason, detail=""):
        why = REASONS[reason][lang].format(detail=detail)
        return dict(out, text=fallback_answer(facts, lang, mode, question), source="rules", reason=why)

    if llm is None:
        return rules(llm_reason)
    if last_call is not None and time.time() - last_call < MIN_GAP_S:
        return rules("too_fast")
    system, prompt = build_prompt(question, block, lang, mode)
    try:
        text = llm.ask(system, prompt)
    except CompanionError as exc:
        return rules(exc.reason, exc.detail)
    if not text:
        return rules("empty")
    out["model"] = getattr(llm, "last_model", out["model"])     # the model that actually answered
    if check_numbers(text, block):
        return rules("numbers")
    return dict(out, text=text, source="ai", reason="")


# --- terminal check ----------------------------------------------------------------------------------

def _cli():
    from dotenv import load_dotenv
    load_dotenv()
    p = argparse.ArgumentParser(description="Check the companion without Streamlit.")
    p.add_argument("--list-models", action="store_true", help="check the key and list the models it can use")
    p.add_argument("--probe", action="store_true", help="send one tiny request to each model and time it")
    p.add_argument("--ask", help="ask one question about a simulated cane")
    p.add_argument("--preset", default=os.getenv("MODEL_PRESET", "ground"), choices=list(PRESETS))
    p.add_argument("--lang", default="auto", choices=list(LANGS))
    p.add_argument("--mode", default="companion", choices=list(MODES))
    a = p.parse_args()
    llm, reason = make_llm()
    if a.list_models:
        if not llm:
            raise SystemExit(f"No AI: {REASONS[reason]['en']}")
        names = llm.list_models()
        print("\n".join(names))
        for i, m in enumerate(llm.models):
            found = "found" if any(n.endswith("/" + m) or n == m for n in names) else "NOT in this list"
            print(f"{'Model in use' if i == 0 else 'Fallback'}: {m} ({found})")
        return
    if a.probe:
        if not llm:
            raise SystemExit(f"No AI: {REASONS[reason]['en']}")
        for model, secs, result in llm.probe():
            print(f"{model:28} {secs:5.1f} s  {result}")
        return
    if a.ask:
        from stage3_common import Store, simulate_into
        store = Store(PRESETS[a.preset]["classes"])
        simulate_into(store, a.preset)
        time.sleep(7)                     # a few simulated heartbeats
        facts = build_facts(store.snapshot(), a.preset, 5, simulated=True)
        res = answer(a.ask, facts, a.lang, a.mode, llm, reason)
        print(facts_text(facts), "\n")
        print(f"[{res['source']}{': ' + res['reason'] if res['reason'] else ''}]\n{res['text']}")


if __name__ == "__main__":
    _cli()
