"""SENTRA companion dashboard, Stage 3 (Streamlit).

Shows what the cane's ML model predicts, live: the class and its confidence,
the sensor readings, a history chart, help requests and whether the cane is
online. Works with either model preset (see stage3_common.py) and with or
without MQTT:

    Live (MQTT)            reads sic8/fahhh/device/# on the broker in dashboard/.env
    Simulation (no MQTT)   built-in fake cane, for testing and for demos without Wi-Fi

Every message is also logged to dashboard/data/stage3_<source>_<time>.csv.
The Stage 2 Dash dashboard (dashboard.py) is unchanged and still reads C3 v4.

Run from dashboard/:
    pip install -r requirements.txt
    streamlit run app.py                      # live MQTT, preset from .env (MODEL_PRESET)
    streamlit run app.py -- --sim             # start in simulation mode
    streamlit run app.py -- --preset paving   # guiding-block camera classes
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

from stage3_common import (EMERGENCY, INFO, NORMAL, PRESETS, READINGS, WARNING, Store, new_log_path,
                           simulate_into, start_mqtt, with_gaps)

REFRESH_S = 1.0
LIVE, SIM = "Live (MQTT)", "Simulation (no MQTT)"

# Apple system colours, as in the Stage 2 dashboard
COLOURS = {NORMAL: "#34c759", INFO: "#007aff", WARNING: "#ff9500", EMERGENCY: "#ff3b30", "NODATA": "#8e8e93"}
WORDS = {NORMAL: "OK", INFO: "Info", WARNING: "Warning", EMERGENCY: "Emergency"}


def cli_args():
    load_dotenv()
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--sim", action="store_true")
    parser.add_argument("--preset", default=os.getenv("MODEL_PRESET", "ground"))
    parser.add_argument("--name", default=os.getenv("DASH_NAME", "stanley"))
    args, _ = parser.parse_known_args(sys.argv[1:])
    if args.preset not in PRESETS:
        args.preset = "ground"
    return args


@st.cache_resource
def get_store(source: str, preset: str, name: str) -> Store:
    """One store per (source, preset, name), started once per server process."""
    classes = PRESETS[preset]["classes"]
    if source == SIM:
        store = Store(classes, log_path=new_log_path(f"sim_{preset}"))
        simulate_into(store, preset)
    else:
        store = Store(classes, log_path=new_log_path(f"live_{preset}"))
        # One MQTT client per preset; its own client id, or two clients with the same id
        # would keep kicking each other off the broker after switching the model
        start_mqtt(store, client_id=f"fahhh-dash-{name}-s3-{preset}")
    return store


def pill(label, value, colour):
    return (f"<span class='pill'><span class='dot' style='background:{colour}'></span>"
            f"<b>{value}</b> {label}</span>")


def style():
    st.markdown("""
    <style>
      .pill {display:inline-flex; align-items:center; gap:6px; margin-right:18px; font-size:0.95rem;}
      .dot {width:10px; height:10px; border-radius:50%; display:inline-block;}
      .now {border-radius:14px; padding:18px 20px; border:1px solid rgba(128,128,128,0.25);}
      .now .word {font-size:2.2rem; font-weight:700; line-height:1.15;}
      .now .what {font-size:1.05rem; margin-top:6px;}
      .now .when {font-size:0.95rem; opacity:0.7; margin-top:4px;}
      .num {font-variant-numeric: tabular-nums;}
    </style>""", unsafe_allow_html=True)


def now_card(snap, last, live, classes):
    """Big word + sentence. Help first, even when the cane has gone quiet; then the predicted class."""
    if snap["help_active"]:
        word, colour = "Emergency", COLOURS[EMERGENCY]
        what = "The passenger asked for help. Go to them now."
        when = f"Help requested at {snap['help_since']:%H:%M:%S}"
        if not live:
            seen = f"last status at {last['_t']:%H:%M:%S}" if last else "no status yet"
            when += f" · the cane is not sending now ({seen})"
    elif not live:
        word = "Offline" if snap["online"] is False else "No data"
        colour = COLOURS["NODATA"]
        what = "The cane is not sending. Its alerts still work on the cane itself."
        when = f"Last status at {last['_t']:%H:%M:%S}; the values below are from then, not live." if last else ""
    else:
        label, sev, sentence = classes[last["predicted_class"]]
        word, colour, what = label, COLOURS[sev], sentence
        when = f"Model confidence {last['confidence']:.0%}"
    return (f"<div class='now' style='background:{colour}1f'>"
            f"<div class='word' style='color:{colour}'>{word}</div>"
            f"<div class='what'>{what}</div><div class='when num'>{when}</div></div>")


def history_figure(points, classes, window_min):
    codes = list(classes)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.62, 0.38])
    if points:
        # Breaks where the cane sent nothing, so an outage shows as a gap
        xs, labels, rows = with_gaps(points, lambda p: classes[p["predicted_class"]][0])
        colours = [COLOURS[classes[p["predicted_class"]][1]] if p else "rgba(0,0,0,0)" for p in rows]
        fig.add_trace(go.Scatter(x=xs, y=labels, mode="lines+markers", line=dict(shape="hv", color="#8e8e93", width=1),
                                 marker=dict(color=colours, size=9), connectgaps=False,
                                 hovertemplate="%{y}<extra></extra>"), row=1, col=1)
        xs, conf, _ = with_gaps(points, lambda p: p["confidence"])
        fig.add_trace(go.Scatter(x=xs, y=conf, mode="lines", connectgaps=False, line=dict(color=COLOURS[INFO], width=2),
                                 hovertemplate="%{y:.0%}<extra>Confidence</extra>"), row=2, col=1)
    else:
        # Invisible points so the class names still show on an empty chart
        fig.add_trace(go.Scatter(x=[datetime.now()] * len(codes), y=[classes[c][0] for c in codes], mode="markers",
                                 marker=dict(opacity=0), hoverinfo="skip"), row=1, col=1)
        fig.add_annotation(text="Waiting for data", showarrow=False, xref="paper", yref="paper", x=0.5, y=0.75)
    fig.update_yaxes(categoryorder="array", categoryarray=[classes[c][0] for c in codes], row=1, col=1,
                     range=[-0.5, len(codes) - 0.5], title_text="Prediction")
    fig.update_yaxes(range=[0, 1.02], tickformat=".0%", row=2, col=1, title_text="Confidence")
    fig.update_xaxes(tickformat="%H:%M:%S")
    fig.update_layout(height=380, margin=dict(l=8, r=8, t=8, b=8), showlegend=False, hovermode="x unified")
    return fig


def readings_figure(points, key):
    label, unit, _ = READINGS.get(key, (key.replace("_", " ").capitalize(), "", 1))
    xs, ys, _ = with_gaps(points, lambda p: p["readings"].get(key))
    fig = go.Figure(go.Scatter(x=xs, y=ys,
                               mode="lines", connectgaps=False, line=dict(color=COLOURS[INFO], width=2),
                               hovertemplate=f"%{{y:.0f}}{'' if unit in ('°', '%') else ' '}{unit}<extra>{label}</extra>"))
    fig.update_layout(height=220, margin=dict(l=8, r=8, t=30, b=8), title=dict(text=f"{label} ({unit})" if unit else label,
                      font=dict(size=14)), showlegend=False)
    fig.update_xaxes(tickformat="%H:%M:%S")
    return fig


def reading_text(key, value):
    label, unit, decimals = READINGS.get(key, (key.replace("_", " ").capitalize(), "", 1))
    if value is None:
        return label, "No reading"
    sep = "" if unit in ("°", "%") else " "
    return label, f"{value:.{decimals}f}{sep}{unit}".rstrip()


def uptime_text(seconds):
    if seconds < 60:
        return f"{seconds} s"
    if seconds < 3600:
        return f"{seconds // 60} min"
    return f"{seconds // 3600} h {seconds % 3600 // 60} min"


def event_title(e, classes):
    name = e["event"]
    if name == "CLASS_CHANGED" and e["predicted_class"]:
        label, sev, _ = classes[e["predicted_class"]]
        return f"Now: {label}", sev
    if name == "HELP_REQUEST":
        return "Help requested", EMERGENCY
    if name == "HELP_CLEARED":
        return "Help cleared", NORMAL
    return name.replace("_", " ").capitalize(), INFO


def main():
    args = cli_args()
    st.set_page_config(page_title="SENTRA unit-01", layout="wide")
    style()

    with st.sidebar:
        st.header("Settings")
        source = st.radio("Data source", [LIVE, SIM], index=1 if args.sim else 0)
        preset_keys = list(PRESETS)
        preset = st.selectbox("Model", preset_keys, index=preset_keys.index(args.preset),
                              format_func=lambda k: PRESETS[k]["name"])
        window_min = st.slider("Chart window (minutes)", 1, 15, 5)
        st.caption("C3 v5 is a draft until all four 👍. Simulated data is never test evidence.")

    classes = PRESETS[preset]["classes"]
    store = get_store(source, preset, args.name)

    st.title("unit-01")
    st.caption(f"SENTRA companion view for a blind or low-vision passenger · "
               f"{PRESETS[preset]['name']} ({PRESETS[preset]['sensors']})")

    @st.fragment(run_every=REFRESH_S)
    def live_view():
        snap = store.snapshot()
        status, events = snap["status"], snap["events"]
        last = status[-1] if status else None
        since = datetime.now() - timedelta(minutes=window_min)
        recent = [s for s in status if s["_t"] >= since]
        live = bool(snap["online"]) and not snap["stale"]

        # Status line
        if live:
            cane = pill("cane", "Online", COLOURS[NORMAL])
        elif snap["online"] is False:
            cane = pill("cane", "Offline", COLOURS[EMERGENCY])
        else:
            cane = pill("from cane", "No data", COLOURS["NODATA"])
        if source == SIM:
            broker = pill("no broker needed", "Simulation", COLOURS[INFO])
        elif snap["broker_connected"]:
            broker = pill("to broker", "Connected", COLOURS[NORMAL])
        else:
            broker = pill("from broker", "Disconnected", COLOURS[EMERGENCY])
        age = snap["status_age_s"]
        updated = f"<span class='pill num'>Updated {f'{age:.0f} s ago' if age is not None else 'never'}</span>"
        st.markdown(cane + broker + updated, unsafe_allow_html=True)

        left, right = st.columns([3, 2])
        with left:
            st.subheader(PRESETS[preset]["what"])
            st.markdown(now_card(snap, last, live, classes), unsafe_allow_html=True)
        with right:
            # Never show old values as if they were live
            st.subheader("Readings" if live else "Last known readings")
            recent_events = [e for e in events if e["_t"] >= since]
            warnings = sum(1 for e in recent_events if e["event"] == "CLASS_CHANGED" and e["predicted_class"]
                           and classes[e["predicted_class"]][1] == WARNING)
            helps = sum(1 for e in recent_events if e["event"] == "HELP_REQUEST")
            rows = []
            if last:
                for key, value in last["readings"].items():
                    rows.append(reading_text(key, value))
                rows.append(("Confidence", f"{last['confidence']:.0%}"))
            rows += [(f"Warnings, last {window_min} min", str(warnings)),
                     (f"Help requests, last {window_min} min", str(helps)),
                     ("Cane uptime", uptime_text(last["uptime_s"]) if last else "No data")]
            st.dataframe(pd.DataFrame(rows, columns=["Reading", "Value"]), hide_index=True, width="stretch")

        st.subheader(f"Prediction history, last {window_min} minutes")
        st.plotly_chart(history_figure(recent, classes, window_min), width="stretch",
                        config={"displayModeBar": False})
        keys = sorted({k for p in recent for k in p["readings"]})
        if keys:
            cols = st.columns(len(keys))
            for col, key in zip(cols, keys):
                with col:
                    st.plotly_chart(readings_figure(recent, key), width="stretch", config={"displayModeBar": False})

        st.subheader("Events")
        log = []
        for e in reversed(events[-15:]):
            title, sev = event_title(e, classes)
            detail = []
            if e["confidence"] is not None:
                detail.append(f"confidence {e['confidence']:.0%}")
            if e["source"]:
                detail.append(e["source"].replace("_", " ").lower())
            log.append({"Time": e["_t"].strftime("%H:%M:%S"), "Event": title, "Level": WORDS[sev],
                        "Detail": ", ".join(detail)})
        if log:
            st.dataframe(pd.DataFrame(log), hide_index=True, width="stretch")
        else:
            st.caption("No events yet")

        name = store.log_path.name if store.log_path else "none"
        note = " Simulated data: never use it as test evidence." if source == SIM else ""
        late = (f" {snap['late']} status message(s) arrived late or out of order: logged, not shown as current."
                if snap["late"] else "")
        st.caption(f"Every message is saved to data/{name}. Ignored {snap['rejected']} message(s) that were not "
                   f"from unit-01 or not valid.{late}{note}")

    live_view()


main()
