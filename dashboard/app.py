"""SENTRA companion dashboard, Stage 3 (Streamlit).

Shows what the cane's ML model predicts, live: the class and its confidence,
the sensor readings, a history chart, help requests and whether the cane is
online. Works with either model preset (see stage3_common.py) and with or
without MQTT:

    Live (MQTT)            reads sic8/fahhh/device/# on the broker in dashboard/.env
    Simulation (no MQTT)   built-in fake cane, for testing and for demos without Wi-Fi

Every message is also logged to dashboard/data/stage3_<source>_<time>.csv.
The Stage 2 Dash dashboard (dashboard.py) is unchanged and still reads C3 v4.

Run from dashboard/ (the theme is in dashboard/.streamlit/config.toml):
    pip install -r requirements.txt
    streamlit run app.py                      # live MQTT, preset from .env (MODEL_PRESET)
    streamlit run app.py -- --sim             # start in simulation mode
    streamlit run app.py -- --preset paving   # guiding-block camera classes

The companion, Titik (F6, optional), answers questions with Gemini when GEMINI_API_KEY is set in .env,
and with a rule-based summary otherwise (companion.py). The rest of the page never depends on it.

Design: "station wayfinding". The Now panel wears the tactile paving that matches its meaning
(bars = the path is fine, dots = warning, red = help, grey hatching = no data). Light and dark
follow Streamlit's theme (menu at the top right).
"""

import argparse
import html
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from plotly.subplots import make_subplots

import companion as cmp
from stage3_common import (EMERGENCY, INFO, NORMAL, PRESETS, READINGS, WARNING, Store, new_log_path,
                           simulate_into, start_mqtt, with_gaps)

REFRESH_S = 1.0
LIVE, SIM = "Live (MQTT)", "Simulation (no MQTT)"
WORDS = {NORMAL: "OK", INFO: "Info", WARNING: "Warning", EMERGENCY: "Emergency"}

# Design tokens. Neutrals (text, panels, rules) are mixed from the theme's own text colour (currentColor), so the
# page follows Streamlit's light or dark theme at once, without a rerun. Signal colours are mid-tones that read on both.
T = {"ink": "currentColor",
     "steel": "color-mix(in srgb, currentColor 64%, transparent)",
     "rule": "color-mix(in srgb, currentColor 16%, transparent)",
     "panel": "color-mix(in srgb, currentColor 5%, transparent)",
     "yellow": "#F2B705", "yellow_deep": "#B88800", "green": "#23905F", "red": "#E0303F", "blue": "#3D85D8",
     "orange": "#E8772E", "violet": "#8F6BD6", "grey": "#8A96A3"}
SEVERITY = {NORMAL: "green", INFO: "blue", WARNING: "yellow", EMERGENCY: "red", "NODATA": "grey"}

# Every class looks different without reading: its own pictogram, strip pattern and colour.
# Ground classifier (what is ahead): terrain pictograms. Guiding-block camera (what is underfoot): the real tiles.
LOOK = {  # code: (strip pattern, colour token, pictogram)
    "SAFE_FLOOR": ("flat", "green", "path"),
    "EDGE": ("steps", "yellow", "step"),
    "OBSTACLE": ("hazard", "orange", "block"),
    "PLAIN_FLOOR": ("tiles", "grey", "tile"),
    "LINE_BLOCK": ("bars", "yellow", "tile_bars"),
    "WARNING_BLOCK": ("dots", "yellow", "tile_dots"),
    "TRAIN_CROSSING": ("rails", "violet", "track"),
}
LOOK_BY_SEVERITY = {NORMAL: ("flat", "green", "path"), INFO: ("tiles", "blue", "tile"), WARNING: ("dots", "yellow", "tile_dots")}


def look(code, classes):
    return LOOK.get(code) or LOOK_BY_SEVERITY.get(classes[code][1], ("tiles", "grey", "tile"))


def pictogram(t, kind, colour_key, size=84):
    """Simple, original pictograms (48 x 48 grid), recognisable by shape alone."""
    c = t[colour_key]
    ink = "#1B2430"
    line = f"fill='none' stroke='{c}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'"
    body = {
        "path": f"<path d='M4 37 H44' {line}/><path d='M9 24 H35 M28 17 L35 24 L28 31' {line}/>",
        "step": f"<path d='M4 15 H22 V37 H44' {line}/><path d='M33 6 V25 M27 19 L33 25 L39 19' {line}/>",
        "block": (f"<path d='M4 40 H44' {line}/><rect x='28' y='13' width='13' height='27' rx='2' fill='{c}'/>"
                  f"<path d='M6 27 H20 M15 22 L20 27 L15 32' {line}/>"),
        "tile": f"<rect x='7' y='7' width='34' height='34' rx='4' {line}/>",
        "track": (f"<path d='M4 17 H44 M4 31 H44' {line}/>"
                  + "".join(f"<path d='M{x} 12 V36' {line}/>" for x in (10, 19, 28, 37))),
        "tile_bars": (f"<rect x='6' y='6' width='36' height='36' rx='4' fill='{t['yellow']}'/>"
                      + "".join(f"<rect x='{x}' y='11' width='4' height='26' rx='2' fill='{ink}' opacity='.6'/>"
                                for x in (12, 19, 26, 33))),
        "tile_dots": (f"<rect x='6' y='6' width='36' height='36' rx='4' fill='{t['yellow']}'/>"
                      + "".join(f"<circle cx='{x}' cy='{y}' r='3' fill='{ink}' opacity='.6'/>"
                                for x in (15, 24, 33) for y in (15, 24, 33))),
        "help": (f"<circle cx='24' cy='24' r='18' {line}/><path d='M24 14 V27' {line}/>"
                 f"<circle cx='24' cy='33.5' r='2.6' fill='{c}'/>"),
        "quiet": f"<circle cx='24' cy='24' r='18' {line} stroke-dasharray='5 5'/><path d='M16 24 H32' {line}/>",
        "ok": f"<circle cx='24' cy='24' r='18' {line}/><path d='M16 24 L22 30 L33 18' {line}/>",
        "info": f"<circle cx='24' cy='24' r='7' fill='{c}'/>",
    }[kind]
    return f"<svg viewBox='0 0 48 48' width='{size}' height='{size}' aria-hidden='true'>{body}</svg>"


MIN_STREAMLIT = (1, 67)   # the version this page was built and tested on (requirements.txt says the same)


def streamlit_too_old():
    """'1.50.0' -> True. Older versions crash deep in the page (width="content", wrap=False, ...), so say it plainly."""
    parts = []
    for piece in st.__version__.split(".")[:2]:
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits or 0))
    return tuple(parts) < MIN_STREAMLIT


def browser_theme():
    """'light' or 'dark' from the browser, or None when Streamlit doesn't know yet (or in tests)."""
    try:
        return st.context.theme.type
    except Exception:
        return None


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


@st.cache_resource
def get_llm():
    """Gemini client once per server process, or (None, reason) if there is no key or no package."""
    return cmp.make_llm()


@st.cache_resource
def get_pool():
    """Titik asks Gemini on a worker thread, so the live view keeps updating while it thinks (up to 40 s)."""
    return ThreadPoolExecutor(max_workers=2, thread_name_prefix="titik")


def colour(t, severity):
    return t[SEVERITY.get(severity, "grey")]


# --- style -------------------------------------------------------------------------------------------


def style(t):
    """Layout follows Gestalt grouping: tight spacing inside a cluster (proximity), a region and a heading per
    cluster (common region), wide gaps and a rule between clusters, the same colour for the same state everywhere
    (similarity), Titik on its own floating layer (figure-ground), and the Now panel as the one focal point."""
    st.markdown(f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;600;700;800&display=swap');
      :root {{ --s-font: 'Atkinson Hyperlegible Next', 'Atkinson Hyperlegible', system-ui, -apple-system, sans-serif; }}
      .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp h1, .stApp h2,
      .stApp h3, .stApp li, .s-root, .s-root * {{ font-family: var(--s-font); }}
      [data-testid="stHeader"] {{ background: transparent; }}
      /* Streamlit's header strip spans the full width and would swallow clicks on our top bar (Settings);
         let clicks through, except on its own menu and run-status controls */
      [data-testid="stHeader"], [data-testid="stToolbar"] {{ pointer-events:none; }}
      [data-testid="stMainMenu"], [data-testid="stToolbarActions"] *, [data-testid="stStatusWidget"] {{ pointer-events:auto; }}
      [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebar"] {{ display:none; }}
      .block-container {{ padding: 1.2rem 2rem 7rem; max-width: 1720px; }}   /* use the width; a slim gutter only */
      :focus-visible {{ outline: 3px solid {t['yellow']} !important; outline-offset: 2px; }}
      .num {{ font-variant-numeric: tabular-nums; }}

      /* Top bar: brand left, one status, settings. Nothing else. */
      .st-key-topbar {{ padding: 8px 0 24px; }}
      .st-key-topbar [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
      .s-brand {{ font-size:1.6rem; font-weight:800; letter-spacing:-0.02em; line-height:1.1; }}
      .s-brand small {{ display:block; font-size:0.92rem; font-weight:400; color:{t['steel']}; letter-spacing:0; margin-top:3px; }}
      .s-status {{ display:flex; justify-content:flex-end; align-items:center; gap:10px; flex-wrap:wrap; }}
      .s-chip {{ display:inline-flex; align-items:center; gap:8px; padding:6px 12px; border-radius:999px;
                 background:{t['panel']}; border:1px solid {t['rule']}; font-weight:600; }}
      .s-chip i {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
      .s-chip i.live {{ animation: s-breathe 2.2s ease-out infinite; }}
      .s-chip {{ transition: background .3s ease; }}
      .s-chip small {{ font-weight:400; color:{t['steel']}; }}
      .s-tag {{ font-size:0.85rem; padding:3px 9px; border-radius:6px; background:color-mix(in srgb, {t['blue']} 18%, transparent); }}

      /* Clusters: each feature is its own surface (common region), with clear space between surfaces
         and a heading that says what the group is; content inside sits close together (proximity). */
      [class*="st-key-sec_"] {{ background: light-dark(#F7F8F9, #1E2A37); border:1px solid {t['rule']};
          border-radius:16px; padding: 24px; box-shadow: 0 1px 0 {t['rule']};
          animation: s-card-in .55s cubic-bezier(.2,.8,.2,1) both; }}
      .st-key-sec_now {{ animation-delay: .02s; }} .st-key-sec_history {{ animation-delay: .10s; }}
      .st-key-sec_events {{ animation-delay: .18s; }}
      .st-key-main {{ gap: 26px; }}
      .st-key-row2 [data-testid="stHorizontalBlock"] {{ align-items: stretch; gap: 26px; }}
      .st-key-row2 [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{ height: 100%; }}
      .st-key-row2 [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] {{ flex: 1 1 auto; }}
      .st-key-row2 .st-key-sec_history, .st-key-row2 .st-key-sec_events {{ height: 100%; }}
      /* Spacing: one 8 px scale everywhere. Cards: 24 px padding; heading to content 16 px; groups 16 px apart. */
      [class*="st-key-sec_"] > [data-testid="stVerticalBlock"], [class*="st-key-sec_"] {{ gap: 16px; }}
      [data-testid="stMarkdownContainer"]:has(> .s-root) {{ margin-bottom: 0 !important; }}
      .s-section h2 {{ font-size:1.3rem; font-weight:800; margin:0; padding:0; line-height:1.25; letter-spacing:-0.01em; }}
      .s-section p {{ color:{t['steel']}; margin:4px 0 0; font-size:0.95rem; line-height:1.4; }}
      .s-sub {{ font-weight:700; font-size:1rem; margin: 18px 0 0; padding-top: 16px; border-top:1px solid {t['rule']}; }}

      .s-now {{ background:{t['panel']}; border-radius:12px; overflow:hidden; border:1px solid {t['rule']};
                transition: border-color .4s ease, box-shadow .4s ease; }}
      .s-now.help {{ border-color:{t['red']}; animation: s-alarm 1.6s ease-in-out infinite; }}
      .s-now-body.in-a {{ animation: s-state-a .5s cubic-bezier(.2,.8,.2,1) both; }}
      .s-now-body.in-b {{ animation: s-state-b .5s cubic-bezier(.2,.8,.2,1) both; }}
      .s-strip.in-a {{ animation: s-sweep-a .7s ease-out both; }} .s-strip.in-b {{ animation: s-sweep-b .7s ease-out both; }}
      .s-word {{ transition: color .35s ease; }}
      /* Strip patterns: one per class. Ground classifier: a path line, steps, hazard stripes.
         Guiding-block camera: the real tiles (plain, bars, dots). */
      .s-strip {{ height:26px; }}
      .s-strip.flat {{ background-color:{t['green']};
          background-image: repeating-linear-gradient(90deg, rgba(255,255,255,.75) 0 20px, transparent 20px 36px);
          background-size: 100% 4px; background-repeat: no-repeat; background-position: 0 center; }}
      .s-strip.steps {{ background-color:{t['yellow']};
          background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='36' height='26'><path d='M0 6 H18 V20 H36 V6' fill='none' stroke='%231B2430' stroke-opacity='.55' stroke-width='3.5'/></svg>"); }}
      .s-strip.hazard {{ background: repeating-linear-gradient(135deg, {t['orange']} 0 14px, #1B2430 14px 28px); }}
      .s-strip.tiles {{ background-color: color-mix(in srgb, {t['grey']} 45%, transparent);
          background-image: repeating-linear-gradient(90deg, transparent 0 34px, rgba(0,0,0,.28) 34px 36px); }}
      .s-strip.bars {{ background:{t['yellow']};
          background-image: repeating-linear-gradient(90deg, transparent 0 22px, {t['yellow_deep']} 22px 30px); }}
      .s-strip.dots {{ background-color:{t['yellow']};
          background-image: radial-gradient(circle, {t['yellow_deep']} 0 4.5px, transparent 5.5px); background-size: 15px 15px; }}
      .s-strip.rails {{ background-color:{t['violet']};
          background-image: linear-gradient(to bottom, transparent 7px, #1B2430 7px 10px, transparent 10px 16px, #1B2430 16px 19px, transparent 19px),
                            repeating-linear-gradient(90deg, rgba(27,36,48,.45) 0 6px, transparent 6px 20px); }}
      .s-strip.help {{ background:{t['red']}; }}
      .s-strip.quiet {{ background-color:{t['panel']};
          background-image: repeating-linear-gradient(135deg, {t['grey']} 0 2px, transparent 2px 10px); }}
      .s-now-row {{ display:flex; gap:24px; align-items:center; }}
      .s-pict {{ flex:0 0 auto; display:flex; }}
      .st-key-now_row [data-testid="stHorizontalBlock"] {{ align-items: stretch; }}
      .st-key-now_row [data-testid="stColumn"] :is([data-testid="stVerticalBlock"], [data-testid="stElementContainer"],
          [data-testid="stMarkdown"], [data-testid="stMarkdown"] > div, [data-testid="stMarkdownContainer"]) {{ height:100%; }}
      .s-now {{ height:100%; display:flex; flex-direction:column; }}
      .s-now-body {{ flex:1; display:flex; flex-direction:column; justify-content:center; padding:24px; }}
      .s-now-text {{ flex:1; min-width:0; }}
      .s-word {{ font-size:3rem; font-weight:800; line-height:1.02; letter-spacing:-0.025em; }}
      .s-what {{ font-size:1.2rem; margin-top:8px; max-width:34em; line-height:1.4; }}
      .s-when {{ color:{t['steel']}; margin-top:8px; font-size:0.95rem; }}
      .s-meter {{ height:8px; border-radius:4px; background:{t['rule']}; margin-top:16px; max-width:360px; }}
      .s-meter > b {{ display:block; height:100%; border-radius:4px; transition: width .6s cubic-bezier(.2,.8,.2,1), background .35s ease; }}

      .s-figwrap {{ height:100%; display:flex; flex-direction:column; }}
      .s-figs {{ flex:1; display:grid; grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-rows: 1fr; gap:0; padding:0;
                 border:1px solid {t['rule']}; border-radius:12px; overflow:hidden; }}
      .s-fig {{ padding: 16px 20px; border-bottom:1px solid {t['rule']}; display:flex; flex-direction:column; justify-content:center; }}
      .s-fig:nth-child(odd) {{ border-right:1px solid {t['rule']}; }}
      .s-fig:nth-last-child(-n+1), .s-fig:nth-last-child(2):nth-child(odd) {{ border-bottom:none; }}
      .s-fig:last-child:nth-child(odd) {{ grid-column: 1 / -1; border-right:none; }}
      .s-fig.bump-a .v {{ animation: s-bump-a .6s ease; }} .s-fig.bump-b .v {{ animation: s-bump-b .6s ease; }}
      .s-fig .v {{ font-size:1.55rem; font-weight:700; }}
      .s-fig .v.old {{ color:{t['steel']}; }}
      .s-fig .l {{ font-size:0.9rem; color:{t['steel']}; }}
      .s-note {{ color:{t['steel']}; font-size:0.92rem; margin:8px 0 0; }}

      .s-events {{ list-style:none; padding:0; margin:10px 0 0; max-height: 560px; overflow-y:auto; }}
      .s-events li.in-a {{ animation: s-ev-a .7s ease both; }} .s-events li.in-b {{ animation: s-ev-b .7s ease both; }}
      .s-events li {{ display:grid; grid-template-columns: 72px 22px 1fr; gap:10px; align-items:center;
                      padding:8px 2px; border-bottom:1px solid {t['rule']}; }}
      .s-events li i {{ display:inline-flex; width:22px; height:22px; }}
      .s-events .t {{ color:{t['steel']}; }}
      .s-events .d {{ color:{t['steel']}; font-size:0.9rem; }}
      .s-foot {{ color:{t['steel']}; font-size:0.85rem; margin-top:14px; padding-top:12px; border-top:1px solid {t['rule']}; }}

      /* Titik: its own layer at the bottom right (figure-ground). */
      .st-key-titik_fab {{ position:fixed; right:28px; bottom:26px; width:86px !important; height:78px; z-index:999990; }}
      .st-key-titik_fab .s-fab {{ position:absolute; inset:0; pointer-events:none; animation: ti-pop .6s cubic-bezier(.3,1.6,.5,1) both; }}
      .st-key-titik_fab .s-fab svg {{ width:86px; height:78px; filter: drop-shadow(0 8px 14px rgba(0,0,0,.28)); }}
      .st-key-titik_fab:hover .s-fab svg {{ animation: ti-hop .5s ease; }}
      .st-key-titik_fab .stButton {{ position:absolute; inset:0; }}
      .st-key-titik_fab .stButton button {{ width:86px; height:78px; opacity:0; cursor:pointer; }}
      .st-key-titik_fab:has(button:focus-visible) .s-fab svg {{ outline:3px solid {t['yellow']}; outline-offset:2px; border-radius:16px; }}
      .s-alert-ring {{ position:fixed; right:28px; bottom:26px; width:86px; height:78px; border-radius:20px; z-index:999988;
                       box-shadow:0 0 0 0 {t['red']}; animation: ti-pulse 1.4s infinite; pointer-events:none; }}
      .s-alert-dot {{ position:fixed; right:30px; bottom:88px; width:18px; height:18px; border-radius:50%; z-index:999991;
                      background:{t['red']}; border:3px solid light-dark(#FFFFFF, #16202B); pointer-events:none; }}

      /* Titik's chat: a raised panel (lighter than the cards, strong shadow). Inside, one 8 px scale: header,
         conversation and box are 16 px apart; Titik's yellow tile is the only colour in the header. */
      .st-key-titik_panel {{ position:fixed; right:28px; bottom:120px; width:min(400px, calc(100vw - 32px));
          max-height:min(620px, calc(100vh - 150px)); overflow-y:auto; overflow-x:hidden; z-index:999990;
          padding:0 16px 16px; background: light-dark(#FFFFFF, #243243);
          border:1px solid light-dark(rgba(27,36,48,.14), rgba(255,255,255,.12)); border-radius:16px;
          box-shadow: 0 24px 60px rgba(0,0,0,.45), 0 4px 12px rgba(0,0,0,.22); animation: ti-rise .25s ease-out both; }}
      .st-key-titik_panel > [data-testid="stVerticalBlock"], .st-key-titik_panel {{ gap: 16px; }}
      .st-key-titik_head {{ position:sticky; top:0; z-index:2; margin: 0 -16px; padding: 12px 16px;
          width: calc(100% + 32px) !important; max-width: none !important; background: inherit;
          background-color: light-dark(#FFFFFF, #243243); border-bottom:1px solid {t['rule']}; }}
      .s-titik-head {{ display:flex; gap:12px; align-items:center; }}
      .s-titik-head svg {{ width:40px; height:36px; flex:0 0 auto; }}
      .s-titik-head .name {{ font-size:1.05rem; font-weight:800; line-height:1.2; }}
      .s-titik-head .sub {{ font-size:0.85rem; line-height:1.3; color:{t['steel']}; }}
      .st-key-titik_close button {{ width:36px; height:36px; min-height:36px; padding:0; border-radius:50%; border:none;
          background: color-mix(in srgb, currentColor 8%, transparent); color: inherit; }}
      .st-key-titik_close button:hover {{ background: color-mix(in srgb, currentColor 16%, transparent); color: inherit; }}
      .st-key-titik_close button span {{ font-size:1.2rem; }}
      .s-pop-h {{ font-weight:700; font-size:0.95rem; margin:0; }}
      [data-testid="stPopoverBody"] {{ min-width: 300px; }}
      .st-key-pop_display, .st-key-pop_titik {{ border-top:1px solid {t['rule']}; padding-top:16px; }}
      .s-chat {{ display:flex; flex-direction:column; gap:8px; margin:0; }}
      /* the conversation scrolls on its own; column-reverse keeps the newest message in view */
      .s-chat.log {{ flex-direction:column-reverse; max-height:clamp(160px, calc(100vh - 360px), 400px);
                     overflow-y:auto; overscroll-behavior:contain; padding-right:4px; }}
      .st-key-titik_quick {{ gap: 8px; flex-wrap: wrap; }}
      /* suggestions are actions, not messages: outlined, no fill */
      .st-key-titik_quick button {{ min-height:32px; padding:4px 12px; border-radius:999px; background:transparent;
          border:1px solid color-mix(in srgb, currentColor 30%, transparent); }}
      .st-key-titik_quick button:hover {{ background: color-mix(in srgb, currentColor 8%, transparent);
          border-color: color-mix(in srgb, currentColor 55%, transparent); color: inherit; }}
      .st-key-titik_quick button p {{ font-size:0.85rem; }}
      .s-msg {{ display:flex; gap:9px; align-items:flex-start; }}
      .s-msg.me {{ justify-content:flex-end; }}
      .s-bubble {{ padding:10px 14px; border-radius:16px; max-width:88%; line-height:1.45; }}
      .s-msg.me .s-bubble {{ background: light-dark(#D4E4F8, #2F5A8C); border-bottom-right-radius:4px; }}
      .s-msg.titik .s-bubble {{ background: light-dark(#EEF1F4, #34455A); border-top-left-radius:4px; }}
      .s-msg.new-a .s-bubble {{ animation: s-bub-a .35s cubic-bezier(.2,.8,.2,1) both; }}
      .s-msg.new-b .s-bubble {{ animation: s-bub-b .35s cubic-bezier(.2,.8,.2,1) both; }}
      .s-msg.me .s-bubble {{ transform-origin: bottom right; }} .s-msg.titik .s-bubble {{ transform-origin: top left; }}
      .s-src {{ display:block; margin-top:8px; font-size:0.8rem; color:{t['steel']}; }}
      .s-think span {{ display:inline-block; width:7px; height:7px; margin-right:4px; border-radius:50%;
                       background:{t['steel']}; animation: ti-dot 1s infinite ease-in-out; }}
      .s-think span:nth-child(2) {{ animation-delay:.15s; }} .s-think span:nth-child(3) {{ animation-delay:.3s; }}
      /* Button text: the label's line box must match the text, or the words sit low (Streamlit lays the label on
         a 1.4 line while the text is 1.25, which left ~3 px more space above than below) */
      .stButton button [data-testid="stMarkdownContainer"], .stFormSubmitButton button [data-testid="stMarkdownContainer"],
      [data-testid="stPopover"] button [data-testid="stMarkdownContainer"] {{ line-height:1.25; }}
      .stButton button p, .stFormSubmitButton button p, [data-testid="stPopover"] button p {{
          display:block; margin:0; white-space:normal; line-height:1.25; }}
      .stButton button, .stFormSubmitButton button, [data-testid='stPopover'] button {{ transition: transform .12s ease, background .2s ease, border-color .2s ease; }}
      .stButton button:active, .stFormSubmitButton button:active, [data-testid='stPopover'] button:active {{ transform: scale(.96); }}
      .st-key-titik_quick button:hover {{ transform: translateY(-1px); }}
      [data-testid='stPopover'] button [data-has-shortcut] [data-testid='stIconMaterial'] {{ transition: transform .3s ease; }}
      [data-testid='stPopover'] button[aria-expanded='true'] [data-has-shortcut] [data-testid='stIconMaterial'] {{ transform: rotate(90deg); }}

      /* Titik's face: blink, wave, look up while thinking, worry on help */
      .ti-eyes {{ transform-box: fill-box; transform-origin: center; animation: ti-blink 5s infinite; }}
      .s-fab .ti-cane {{ transform-box: view-box; transform-origin: 62px 60px; animation: ti-wave 1.4s ease .5s 1; }}
      .ti-thinking .ti-eyes {{ animation: ti-look 1.6s ease-in-out infinite; }}
      @keyframes s-card-in {{ from {{ opacity:0; transform: translateY(14px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes s-state-a {{ from {{ opacity:0; transform: translateY(10px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes s-state-b {{ from {{ opacity:0; transform: translateY(10px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes s-sweep-a {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
      @keyframes s-sweep-b {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
      @keyframes s-alarm {{ 0%,100% {{ box-shadow: 0 0 0 0 color-mix(in srgb, {t['red']} 45%, transparent); }}
                            50% {{ box-shadow: 0 0 0 8px color-mix(in srgb, {t['red']} 0%, transparent); }} }}
      @keyframes s-bump-a {{ 0%,100% {{ transform:none; }} 35% {{ transform: scale(1.22); color:{t['yellow_deep']}; }} }}
      @keyframes s-bump-b {{ 0%,100% {{ transform:none; }} 35% {{ transform: scale(1.22); color:{t['yellow_deep']}; }} }}
      .s-fig .v {{ display:inline-block; transform-origin: left center; }}
      @keyframes s-ev-a {{ from {{ opacity:0; transform: translateX(-12px); background: color-mix(in srgb, {t['yellow']} 30%, transparent); }}
                           60% {{ opacity:1; transform:none; background: color-mix(in srgb, {t['yellow']} 18%, transparent); }} to {{ background: transparent; }} }}
      @keyframes s-ev-b {{ from {{ opacity:0; transform: translateX(-12px); background: color-mix(in srgb, {t['yellow']} 30%, transparent); }}
                           60% {{ opacity:1; transform:none; background: color-mix(in srgb, {t['yellow']} 18%, transparent); }} to {{ background: transparent; }} }}
      @keyframes s-breathe {{ 0% {{ box-shadow: 0 0 0 0 color-mix(in srgb, {t['green']} 60%, transparent); }} 100% {{ box-shadow: 0 0 0 7px transparent; }} }}
      @keyframes s-bub-a {{ from {{ opacity:0; transform: scale(.85) translateY(6px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes s-bub-b {{ from {{ opacity:0; transform: scale(.85) translateY(6px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes ti-startle-a {{ 0%,100% {{ transform:none; }} 20% {{ transform: translateY(-14px) rotate(-6deg); }} 45% {{ transform: translateY(0) rotate(4deg); }} 65% {{ transform: rotate(-3deg); }} }}
      @keyframes ti-startle-b {{ 0%,100% {{ transform:none; }} 20% {{ transform: translateY(-14px) rotate(-6deg); }} 45% {{ transform: translateY(0) rotate(4deg); }} 65% {{ transform: rotate(-3deg); }} }}
      @keyframes ti-shake {{ 0%,100% {{ transform:none; }} 20%,60% {{ transform: translateX(-5px) rotate(-4deg); }} 40%,80% {{ transform: translateX(5px) rotate(4deg); }} }}
      @keyframes ti-pop {{ 0% {{ transform: scale(.4) translateY(30px); opacity:0; }} 100% {{ transform:none; opacity:1; }} }}
      @keyframes ti-hop {{ 0%,100% {{ transform: translateY(0); }} 40% {{ transform: translateY(-9px); }} 70% {{ transform: translateY(1px); }} }}
      @keyframes ti-blink {{ 0%, 94%, 100% {{ transform: scaleY(1); }} 96% {{ transform: scaleY(.1); }} }}
      @keyframes ti-wave {{ 0%,100% {{ transform: rotate(0); }} 25% {{ transform: rotate(-14deg); }} 50% {{ transform: rotate(8deg); }} 75% {{ transform: rotate(-8deg); }} }}
      @keyframes ti-look {{ 0%,100% {{ transform: translate(0,-2px); }} 50% {{ transform: translate(2px,-3px); }} }}
      @keyframes ti-squish {{ 0%,100% {{ transform: scale(1); }} 30% {{ transform: scale(1.12, .88); }} 60% {{ transform: scale(.94, 1.06); }} }}
      @keyframes ti-dot {{ 0%, 80%, 100% {{ transform: translateY(0); opacity:.35; }} 40% {{ transform: translateY(-5px); opacity:1; }} }}
      @keyframes ti-rise {{ from {{ transform: translateY(18px) scale(.98); opacity:0; }} to {{ transform:none; opacity:1; }} }}
      @keyframes ti-fade {{ from {{ opacity:0; transform: translateX(8px); }} to {{ opacity:1; transform:none; }} }}
      @keyframes ti-pulse {{ 0% {{ box-shadow: 0 0 0 0 color-mix(in srgb, {t['red']} 70%, transparent); }}
                            100% {{ box-shadow: 0 0 0 22px transparent; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .st-key-titik_fab .s-fab, .st-key-titik_fab:hover .s-fab svg, .ti-eyes, .s-fab .ti-cane, .s-think span,
        .st-key-titik_panel, .s-alert-ring {{ animation: none !important; }}
        [class*='st-key-sec_'], .s-root, .s-root *, .stButton button, [data-testid='stPopover'] button,
        [data-testid='stPopover'] [data-testid='stIconMaterial'] {{ animation: none !important; transition: none !important; }}
      }}
      @media (max-width: 640px) {{
        /* phones: the chat is a bottom sheet across the width; Titik's button steps aside while it is open */
        .st-key-titik_panel {{ left:0; right:0; bottom:0; width:auto; max-height:85vh; border-radius:18px 18px 0 0;
            padding-bottom: calc(14px + env(safe-area-inset-bottom)); }}
        .st-key-titik_close button {{ width:44px; height:44px; }}
        .stApp:has(.st-key-titik_panel) .st-key-titik_fab, .stApp:has(.st-key-titik_panel) .s-alert-ring,
        .stApp:has(.st-key-titik_panel) .s-alert-dot {{ display:none; }}
        .st-key-top_right {{ justify-content:flex-start; flex-wrap:nowrap; }}
        .st-key-topbar {{ gap: 12px; padding-bottom: 16px; }}
        /* Settings becomes an icon button on phones, so it fits on the status line */
        .st-key-top_right [data-testid="stPopover"] button [data-testid="stMarkdownContainer"] {{   /* hidden, still read aloud */
            position:absolute; width:1px; height:1px; overflow:hidden; clip-path: inset(50%); white-space:nowrap; }}
        .st-key-top_right [data-testid="stPopover"] button div[aria-hidden="true"] {{ display:none; }}
        .st-key-top_right [data-testid="stPopover"] button {{ width:40px; height:40px; padding:0; justify-content:center; }}
        .st-key-now_row [data-testid="stHorizontalBlock"] {{ gap:16px; }}
        [class*="st-key-sec_"] {{ gap: 16px; }}
        .st-key-titik_fab, .s-alert-ring {{ right:16px; bottom:16px; }}
        .s-alert-dot {{ right:18px; bottom:78px; }}
        .s-word {{ font-size:2.1rem; }}
        .s-pict svg {{ width:58px; height:58px; }} .s-now-row {{ gap:14px; }}
        .block-container {{ padding: 1rem 0.75rem 7rem; }}
        [class*='st-key-sec_'] {{ padding: 16px 14px 18px; border-radius:14px; }}
        .s-status {{ justify-content:flex-start; flex-wrap:wrap; }}   /* stacked top bar: everything starts on the left */
      }}
    </style>""", unsafe_allow_html=True)


def titik_svg(t, cls=""):
    """Titik, the companion: a tactile warning tile with a face, holding a white cane. Original artwork.
    cls: '' (idle), 'ti-thinking' (eyes up, mouth small) or 'ti-worried' (help is active)."""
    ink = "#1B2430"
    thinking, worried = "ti-thinking" in cls, "ti-worried" in cls
    eye_y = 25 if thinking else 27
    domes = "".join(f"<circle cx='{x}' cy='{y}' r='2.6' fill='{t['yellow_deep']}' opacity='.45'/>"
                    for x, y in ((14, 14), (50, 14), (14, 50), (50, 50), (32, 14), (32, 52)))
    eyes = (f"<g class='ti-eyes'><circle cx='23' cy='{eye_y}' r='3.4' fill='{ink}'/>"
            f"<circle cx='41' cy='{eye_y}' r='3.4' fill='{ink}'/></g>")
    brows = (f"<path d='M18 19 L27 21 M46 19 L37 21' stroke='{ink}' stroke-width='2.4' stroke-linecap='round'/>"
             if worried else "")
    if thinking:
        mouth = f"<circle cx='32' cy='39' r='2.6' fill='{ink}'/>"
    elif worried:
        mouth = f"<path d='M25 41 Q32 35 39 41' stroke='{ink}' stroke-width='3' fill='none' stroke-linecap='round'/>"
    else:
        mouth = f"<path d='M24 37 Q32 44 40 37' stroke='{ink}' stroke-width='3' fill='none' stroke-linecap='round'/>"
    cane = ("<g class='ti-cane'><line x1='66' y1='6' x2='58' y2='60' stroke='#FFFFFF' stroke-width='4' stroke-linecap='round'/>"
            "<line x1='59.4' y1='50' x2='58.2' y2='58.5' stroke='#C8102E' stroke-width='4.4' stroke-linecap='round'/>"
            f"<line x1='66' y1='6' x2='58' y2='60' stroke='{ink}' stroke-opacity='.5' stroke-width='1.2'/></g>")
    return (f"<svg class='{cls}' viewBox='0 0 72 64' role='img' aria-label='Titik, the SENTRA companion' "
            f"xmlns='http://www.w3.org/2000/svg'><rect x='4' y='4' width='56' height='56' rx='12' fill='{t['yellow']}'/>"
            f"{domes}{brows}{eyes}{mouth}"
            "<circle cx='17' cy='34' r='3' fill='#F28C8C' opacity='.55'/><circle cx='47' cy='34' r='3' fill='#F28C8C' opacity='.55'/>"
            f"{cane}</svg>")


def titik_reaction(snap, live, classes):
    """Titik reacts when the cane does: a startled jump at each new warning, a shake when help is requested.
    Done with a small style rule, so Titik's own part of the page doesn't have to refresh."""
    last = snap["status"][-1] if snap["status"] else None
    if snap["help_active"]:
        mood = "help"
    elif live and last and classes[last["predicted_class"]][1] == WARNING:
        mood = f"warn:{last['predicted_class']}"
    else:
        flip("titik_mood", "calm")
        return ""
    p = flip("titik_mood", mood)
    anim = "ti-shake .5s ease 3" if mood == "help" else f"ti-startle-{p} .8s ease"
    return (f"<style>.st-key-titik_fab .s-fab svg {{ animation: {anim}; transform-origin: 50% 90%; }}"
            "@media (prefers-reduced-motion: reduce) { .st-key-titik_fab .s-fab svg { animation: none; } }</style>")


def status_chip(t, snap, live, source):
    if live:
        word, c = "Online", t["green"]
    elif snap["online"] is False:
        word, c = "Offline", t["red"]
    else:
        word, c = "No data", t["grey"]
    age = snap["status_age_s"]
    when = f"updated {age:.0f} s ago" if age is not None else "no update yet"
    if source == SIM:
        where = "<span class='s-tag'>Simulation</span>"
    elif snap["broker_connected"]:
        where = ""
    else:
        where = f"<span class='s-tag' style='background:color-mix(in srgb, {t['red']} 18%, transparent)'>Broker disconnected</span>"
    return (f"<div class='s-status s-root'>{where}<span class='s-chip num'><i class='{'live' if live else ''}' style='background:{c}'></i>{word}"
            f"<small>{when}</small></span></div>")


def section(title, note):
    return f"<div class='s-section s-root'><h2>{html.escape(title)}</h2><p>{html.escape(note)}</p></div>"


# --- pieces of the page ------------------------------------------------------------------------------

def flip(name, key):
    """'a' or 'b', switching each time `key` changes. The page keeps its elements between refreshes, so an
    animation plays again only when its name changes: alternating two identical keyframes ('-a', '-b') replays
    it exactly when something changed (a new state, a new event), never on the 1 s refresh."""
    ss = st.session_state
    if ss.get(f"_flip_key_{name}") != key:
        ss[f"_flip_key_{name}"] = key
        ss[f"_flip_{name}"] = "b" if ss.get(f"_flip_{name}") == "a" else "a"
    return ss[f"_flip_{name}"]


def now_panel(t, snap, last, live, classes):
    """The focal panel. Help first, even when the cane has gone quiet; then the predicted class, with its own
    pictogram and strip so it can be told apart without reading."""
    meter = ""
    if snap["help_active"]:
        strip, ck, icon, word, c = "help", "red", "help", "Emergency", t["red"]
        what = "The passenger asked for help. Go to them now."
        when = f"Help requested at {snap['help_since']:%H:%M:%S}"
        if not live:
            seen = f"last status at {last['_t']:%H:%M:%S}" if last else "no status yet"
            when += f". The cane is not sending now ({seen})."
    elif not live:
        strip, ck, icon, c = "quiet", "grey", "quiet", t["grey"]
        word = "Offline" if snap["online"] is False else "No data"
        what = "The cane is not sending. Its alerts still work on the cane itself."
        when = f"Last status at {last['_t']:%H:%M:%S}; the values below are from then, not live." if last else "Waiting for the cane."
    else:
        code = last["predicted_class"]
        word, sev, what = classes[code]
        strip, ck, icon = look(code, classes)
        c = t["green"] if ck == "green" else t["ink"]    # yellow or orange text is hard to read; the shapes carry it
        conf = last["confidence"]
        when = f"Model confidence {conf:.0%}"
        meter = (f"<div class='s-meter' role='img' aria-label='confidence {conf:.0%}'>"
                 f"<b style='width:{conf * 100:.0f}%;background:{t[ck]}'></b></div>")
    p = flip("now", (strip, word))
    return (f"<div class='s-now s-root{' help' if strip == 'help' else ''}'><div class='s-strip {strip} in-{p}'></div>"
            f"<div class='s-now-body in-{p}'><div class='s-now-row'><div class='s-pict'>{pictogram(t, icon, ck)}</div>"
            f"<div class='s-now-text'><div class='s-word' style='color:{c}'>{html.escape(word)}</div>"
            f"<div class='s-what'>{html.escape(what)}</div>{meter}<div class='s-when num'>{when}</div></div></div></div></div>")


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


def figures(t, last, live, warnings, helps, window_min):
    figs = []
    if last:
        figs += [reading_text(k, v)[::-1] for k, v in last["readings"].items()]
    figs = [(v, l, "") for v, l in figs]
    figs += [(str(warnings), f"warnings in {window_min} min", f" bump-{'ab'[warnings % 2]}"),
             (str(helps), f"help requests in {window_min} min", f" bump-{'ab'[helps % 2]}"),
             (uptime_text(last["uptime_s"]) if last else "No data", "cane uptime", "")]
    old = "" if live else " old"
    cells = "".join(f"<div class='s-fig{bump}'><div class='v num{old}'>{html.escape(v)}</div><div class='l'>{html.escape(l)}</div></div>"
                    for v, l, bump in figs)
    note = "" if live or not last else "<div class='s-note'>Last known readings, not live.</div>"
    return f"<div class='s-figwrap s-root'><div class='s-figs'>{cells}</div>{note}</div>"


def plot_style(fig, t, height):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8), showlegend=False, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",   # sit on the card
                      font=dict(family="Atkinson Hyperlegible Next, Atkinson Hyperlegible, sans-serif", size=13))
    fig.update_xaxes(tickformat="%H:%M:%S", zeroline=False)
    fig.update_yaxes(zeroline=False)
    return fig


def history_figure(t, points, classes, window_min):
    codes = list(classes)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.62, 0.38])
    if points:
        # Breaks where the cane sent nothing, so an outage shows as a gap
        xs, labels, rows = with_gaps(points, lambda p: classes[p["predicted_class"]][0])
        colours = [t[look(p["predicted_class"], classes)[1]] if p else "rgba(0,0,0,0)" for p in rows]
        fig.add_trace(go.Scatter(x=xs, y=labels, mode="lines+markers", line=dict(shape="hv", color=t["grey"], width=1),
                                 marker=dict(color=colours, size=9, line=dict(width=0)), connectgaps=False,
                                 hovertemplate="%{y}<extra></extra>"), row=1, col=1)
        xs, conf, _ = with_gaps(points, lambda p: p["confidence"])
        fig.add_trace(go.Scatter(x=xs, y=conf, mode="lines", connectgaps=False, line=dict(color=t["blue"], width=2),
                                 hovertemplate="%{y:.0%}<extra>Confidence</extra>"), row=2, col=1)
    else:
        # Invisible points so the class names still show on an empty chart
        fig.add_trace(go.Scatter(x=[datetime.now()] * len(codes), y=[classes[c][0] for c in codes], mode="markers",
                                 marker=dict(opacity=0), hoverinfo="skip"), row=1, col=1)
        fig.add_annotation(text="Waiting for data", showarrow=False, xref="paper", yref="paper", x=0.5, y=0.75,
                           font=dict(color=t["grey"]))
    fig.update_yaxes(categoryorder="array", categoryarray=[classes[c][0] for c in codes], row=1, col=1,
                     range=[-0.5, len(codes) - 0.5], title_text="Prediction")
    fig.update_yaxes(range=[0, 1.02], tickformat=".0%", row=2, col=1, title_text="Confidence")
    return plot_style(fig, t, 360)


def readings_figure(t, points, key):
    label, unit, _ = READINGS.get(key, (key.replace("_", " ").capitalize(), "", 1))
    xs, ys, _ = with_gaps(points, lambda p: p["readings"].get(key))
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", connectgaps=False, line=dict(color=t["blue"], width=2),
                               hovertemplate=f"%{{y:.0f}}{'' if unit in ('°', '%') else ' '}{unit}<extra>{label}</extra>"))
    plot_style(fig, t, 200)
    fig.update_layout(margin=dict(l=8, r=8, t=32, b=8),
                      title=dict(text=f"{label} ({unit})" if unit else label, font=dict(size=14)))
    return fig


def event_title(e, classes):
    """Title, and (pictogram, colour token) for the event."""
    name = e["event"]
    if name == "CLASS_CHANGED" and e["predicted_class"]:
        _, ck, icon = look(e["predicted_class"], classes)
        return f"Now: {classes[e['predicted_class']][0]}", (icon, ck)
    if name == "HELP_REQUEST":
        return "Help requested", ("help", "red")
    if name == "HELP_CLEARED":
        return "Help cleared", ("ok", "green")
    return name.replace("_", " ").capitalize(), ("info", "blue")


def events_list(t, events, classes):
    items = []
    newest = flip("event", (events[-1]["_t"], events[-1]["event"])) if events else "a"
    for e in reversed(events[-12:]):
        title, (icon, ck) = event_title(e, classes)
        detail = []
        if e["confidence"] is not None:
            detail.append(f"confidence {e['confidence']:.0%}")
        if e["source"]:
            detail.append(e["source"].replace("_", " ").lower())
        cls = f" class='in-{newest}'" if not items else ""
        items.append(f"<li{cls}><span class='t num'>{e['_t']:%H:%M:%S}</span><i>{pictogram(t, icon, ck, 22)}</i>"
                     f"<span>{html.escape(title)} <span class='d'>{html.escape(', '.join(detail))}</span></span></li>")
    if not items:
        return "<p class='s-note s-root'>No events yet.</p>"
    return f"<ul class='s-events s-root'>{''.join(items)}</ul>"


# --- Titik, the companion (floating) -----------------------------------------------------------------

def bubble_text(text):
    return html.escape(text).replace("\n", "<br>")


FIRST = {"en": "Hi, I'm Titik. Ask me about the cane, in English or Bahasa Indonesia.",
         "id": "Hai, aku Titik. Tanya aku tentang tongkat, dalam Bahasa Indonesia atau English."}
PLACEHOLDER = {"en": "Ask Titik…", "id": "Tanya Titik…"}
SUB = {"en": "Answers from the cane's data", "id": "Menjawab dari data tongkat"}


def ui_lang():
    """The browser's language picks the greeting and suggestions; answers follow the language of each question."""
    try:
        loc = (st.context.locale or "").lower()
    except Exception:
        loc = ""
    return "id" if loc.startswith(("id", "in", "ms")) else "en"


def titik(t, store, preset, source, window_min, team):
    """Titik, shown only when switched on in Settings: a button at the bottom right that opens a small chat.
    Its own fragment, so opening, closing and asking never rerun the live view."""
    ss = st.session_state
    ss.setdefault("titik_open", False)
    ss.setdefault("companion_chat", [])
    mode = "team" if team else "companion"

    def show_log(slot, chat, thinking=False):
        """The conversation. Newest first in the page, shown at the bottom (column-reverse), so the latest
        message stays in view without scrolling."""
        rows = [f"<div class='s-msg titik'><div class='s-bubble'>{FIRST[ui_lang()]}</div></div>"]
        for msg in chat[-10:]:
            if msg["role"] == "user":
                rows.append(f"<div class='s-msg me'><div class='s-bubble'>{bubble_text(msg['text'])}</div></div>")
            else:
                words = cmp.UI[msg["lang"]]
                src = (words["by_ai"].format(model=msg["model"]) if msg["source"] == "ai"
                       else words["by_rules"].format(reason=msg["reason"]))
                rows.append(f"<div class='s-msg titik'><div class='s-bubble'>{bubble_text(msg['text'])}"
                            f"<span class='s-src'>{html.escape(src)}</span></div></div>")
        if rows and chat:                       # the newest message arrives with a small pop
            rows[-1] = rows[-1].replace("<div class='s-msg ", f"<div class='s-msg new-{'ab'[len(chat) % 2]} ", 1)
        if thinking:
            rows.append("<div class='s-msg titik'><div class='s-bubble s-think' aria-label='Titik is thinking'>"
                        "<span></span><span></span><span></span></div></div>")
        slot.markdown(f"<div class='s-chat log s-root' role='log' aria-live='polite'>{''.join(reversed(rows))}</div>",
                      unsafe_allow_html=True)

    @st.fragment
    def layer():
        chat = ss["companion_chat"]
        lang = ui_lang()
        ui = cmp.UI[lang]
        with st.container(key="titik_fab"):
            st.markdown(f"<div class='s-fab'>{titik_svg(t)}</div>", unsafe_allow_html=True)
            # Callbacks, not st.rerun(scope="fragment"): Streamlit refuses a fragment rerun during a full-page run,
            # which is when a click can land (right after Titik answers), so the page would show an error
            st.button("Close Titik" if ss["titik_open"] else "Ask Titik, the companion", key="titik_toggle",
                      on_click=lambda: ss.update(titik_open=not ss["titik_open"]))
        if not ss["titik_open"]:
            return

        with st.container(key="titik_panel"):
            # Header in Titik's own yellow: who you are talking to, and one clear way out
            with st.container(key="titik_head", horizontal=True, wrap=False, vertical_alignment="center", gap="small"):
                st.markdown(f"<div class='s-titik-head s-root'>{titik_svg(t)}<div><div class='name'>Titik</div>"
                            f"<div class='sub'>{SUB[lang]}</div></div></div>", unsafe_allow_html=True, width="stretch")
                st.button(":material/close:", key="titik_close", help="Close",
                          on_click=lambda: ss.update(titik_open=False))

            history = st.empty()
            question = None
            if not chat:                        # suggestions only until the first question
                quick = [ui["now"], ui["why"], ui["summary"].format(w=window_min)]
                if team:
                    quick.append(ui["accuracy"])
                with st.container(key="titik_quick", horizontal=True):
                    for i, text in enumerate(quick):
                        if st.button(text, key=f"quick_{i}"):
                            question = text
            typed = st.chat_input(PLACEHOLDER[lang], key="titik_input")
            if typed and typed.strip():
                question = typed.strip()

            if question and ss.get("titik_job") is not None:
                st.toast(ui["still_busy"])
            elif question:
                chat.append({"role": "user", "text": question})
                facts = cmp.build_facts(store.snapshot(), preset, window_min, simulated=source == SIM)
                llm, reason = get_llm()
                ss["titik_job"] = get_pool().submit(cmp.answer, question, facts, "auto", mode, llm, reason,
                                                    ss.get("companion_last_call"))
                ss["titik_job_llm"] = llm is not None
                st.rerun(scope="app")     # starts the poller below; the live view keeps running meanwhile

            show_log(history, chat, thinking=ss.get("titik_job") is not None)

            last_answer = next((m for m in reversed(chat) if m["role"] == "assistant"), None)
            if team and last_answer is not None:      # the team can see exactly what the AI was given
                with st.expander(cmp.UI[last_answer["lang"]]["facts"]):
                    st.code(last_answer["facts_block"], language=None)

    layer()

    @st.fragment(run_every=1.0)
    def poller():
        """Runs only while Gemini is answering: picks up the answer, then refreshes the page once."""
        job = ss.get("titik_job")
        if job is None or not job.done():
            return
        ss["titik_job"] = None
        try:
            res = job.result()
        except Exception as exc:  # answer() handles API errors itself; this is a last guard
            res = {"text": f"Titik could not answer: {type(exc).__name__}.", "lang": "en", "source": "rules",
                   "reason": type(exc).__name__, "model": None, "facts_block": ""}
        if ss.pop("titik_job_llm", False) and res["reason"] != cmp.REASONS["too_fast"][res["lang"]]:
            ss["companion_last_call"] = time.time()
        ss["companion_chat"].append({"role": "assistant", **res})
        st.rerun(scope="app")

    if ss.get("titik_job") is not None:
        poller()


# --- page --------------------------------------------------------------------------------------------

def main():
    args = cli_args()
    st.set_page_config(page_title="SENTRA companion", page_icon="🦯", layout="wide", initial_sidebar_state="collapsed")
    if streamlit_too_old():
        need = ".".join(map(str, MIN_STREAMLIT))
        st.error(f"This dashboard needs Streamlit {need} or newer; this computer has {st.__version__}. "
                 f"Update it with: pip install -U \"streamlit>={need}\"")
        st.stop()
    t = T
    style(t)
    ss = st.session_state

    # Settings live in the page address too, so a reload (or a shared link) keeps them
    qp = st.query_params
    ss.setdefault("set_source", SIM if qp.get("source", "sim" if args.sim else "live") == "sim" else LIVE)
    ss.setdefault("set_preset", qp.get("model") if qp.get("model") in PRESETS else args.preset)
    window_qp = qp.get("window", "5")
    ss.setdefault("set_window", min(15, max(1, int(window_qp))) if window_qp.isdigit() else 5)
    ss.setdefault("set_titik", qp.get("titik", "1") == "1")      # Titik is on unless switched off
    ss.setdefault("set_team", qp.get("team") == "1")
    current_theme = qp.get("theme") or browser_theme() or "dark"
    ss.setdefault("set_dark", current_theme != "light")

    # Top bar: who this is, one status, and one Settings menu (Streamlit's own ⋮ menu is hidden in config.toml)
    # One flex row: brand on the left; status and Settings on the right, centred on the same line
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="medium"):
        brand = st.container(key="brand", width="stretch")
        right = st.container(key="top_right", horizontal=True, horizontal_alignment="right",
                             vertical_alignment="center", width="content", gap="small")
        status_slot = right.container(key="status_slot", width="content")
        with right.popover("Settings", icon=":material/tune:"):
            # Three groups, each 16 px apart with a rule between (common region), headings close to their controls
            with st.container(key="pop_data", gap="small"):
                st.markdown("<div class='s-pop-h s-root'>Data</div>", unsafe_allow_html=True)
                source = st.radio("Data source", [LIVE, SIM], key="set_source")
                preset = st.selectbox("Model", list(PRESETS), format_func=lambda k: PRESETS[k]["name"], key="set_preset")
                window_min = st.slider("Chart window (minutes)", 1, 15, key="set_window")
            with st.container(key="pop_display", gap="small"):
                st.markdown("<div class='s-pop-h s-root'>Display</div>", unsafe_allow_html=True)
                dark = st.toggle("Dark mode", key="set_dark")
            with st.container(key="pop_titik", gap="small"):
                st.markdown("<div class='s-pop-h s-root'>Titik, the AI companion</div>", unsafe_allow_html=True)
                show_titik = st.toggle("Show Titik", key="set_titik",
                                       help="A button at the bottom right that answers questions about the cane.")
                team = False
                if show_titik:
                    team = st.toggle("Team mode", key="set_team",
                                     help="Titik can also say how accurate the model is, and shows the data it sent to the AI.")
                    llm, reason = get_llm()
                    st.caption(f"Answers by Gemini ({llm.model}), checked against the data." if llm else
                               f"AI is off ({cmp.REASONS[reason]['en']}): Titik gives offline summaries.")
    theme = "Dark" if dark else "Light"

    qp.update({"source": "sim" if source == SIM else "live", "model": preset, "window": str(window_min),
               "titik": "1" if show_titik else "0", "team": "1" if team else "0"})
    if theme.lower() != current_theme:
        # Streamlit keeps the theme in the browser; set it there and reload once (settings survive in the address)
        st.html(f"""<script>
          localStorage.setItem('stActiveTheme-' + window.location.pathname + '-v2', JSON.stringify('{theme}'));
          const u = new URL(window.location.href); u.searchParams.set('theme', '{theme.lower()}');
          window.location.replace(u.toString());
        </script>""", unsafe_allow_javascript=True)

    brand.markdown(f"<div class='s-brand s-root'>SENTRA companion<small>unit-01, {PRESETS[preset]['name'].lower()} "
                   f"({PRESETS[preset]['sensors']})</small></div>", unsafe_allow_html=True)

    classes = PRESETS[preset]["classes"]
    store = get_store(source, preset, args.name)

    @st.fragment(run_every=REFRESH_S)
    def status():
        snap = store.snapshot()
        live = bool(snap["online"]) and not snap["stale"]
        extra = ""
        if show_titik:
            if snap["help_active"]:    # Titik worries too: a red pulse and a dot on its button
                extra += "<div class='s-alert-ring'></div><div class='s-alert-dot'></div>"
            extra += titik_reaction(snap, live, classes)
        # one element only, so the row's height never changes
        st.markdown(status_chip(t, snap, live, source) + extra, unsafe_allow_html=True)

    with status_slot:
        status()

    # Each feature is its own surface, with space between (Gestalt: common region, proximity)
    @st.fragment(run_every=REFRESH_S)
    def now():
        snap = store.snapshot()
        status_rows, events = snap["status"], snap["events"]
        last = status_rows[-1] if status_rows else None
        since = datetime.now() - timedelta(minutes=window_min)
        live = bool(snap["online"]) and not snap["stale"]
        recent_events = [e for e in events if e["_t"] >= since]
        warnings = sum(1 for e in recent_events if e["event"] == "CLASS_CHANGED" and e["predicted_class"]
                       and classes[e["predicted_class"]][1] == WARNING)
        helps = sum(1 for e in recent_events if e["event"] == "HELP_REQUEST")
        with st.container(key="now_row"):
            panel, figs = st.columns([3, 2], gap="large")
            panel.markdown(now_panel(t, snap, last, live, classes), unsafe_allow_html=True)
            figs.markdown(figures(t, last, live, warnings, helps, window_min), unsafe_allow_html=True)


    @st.fragment(run_every=REFRESH_S)
    def history():
        snap = store.snapshot()
        since = datetime.now() - timedelta(minutes=window_min)
        recent = [s for s in snap["status"] if s["_t"] >= since]
        st.plotly_chart(history_figure(t, recent, classes, window_min), width="stretch", config={"displayModeBar": False})
        keys = sorted({k for p in recent for k in p["readings"]})
        if keys:
            st.markdown("<div class='s-sub s-root'>Sensor readings</div>", unsafe_allow_html=True)
            for col, key in zip(st.columns(len(keys)), keys):
                with col:
                    st.plotly_chart(readings_figure(t, recent, key), width="stretch", config={"displayModeBar": False})


    @st.fragment(run_every=REFRESH_S)
    def events():
        snap = store.snapshot()
        st.markdown(events_list(t, snap["events"], classes), unsafe_allow_html=True)
        name = store.log_path.name if store.log_path else "none"
        note = " Simulated data: never use it as test evidence." if source == SIM else ""
        late = (f" {snap['late']} status message(s) arrived late or out of order: logged, not shown as current."
                if snap["late"] else "")
        st.markdown(f"<p class='s-foot s-root'>Every message is saved to data/{html.escape(name)}. Ignored {snap['rejected']} "
                    f"message(s) that were not from unit-01 or not valid.{late}{note}</p>", unsafe_allow_html=True)


    with st.container(key="main"):
        with st.container(key="sec_now"):
            st.markdown(section("Right now", f"{PRESETS[preset]['what']}, and the latest readings."),
                        unsafe_allow_html=True)
            now()
        with st.container(key="row2"):
            left, right = st.columns([2, 1], gap="large")
            with left, st.container(key="sec_history"):
                st.markdown(section(f"Last {window_min} minutes",
                                    "How the prediction and the readings changed. Gaps mean the cane sent nothing."),
                            unsafe_allow_html=True)
                history()
            with right, st.container(key="sec_events"):
                st.markdown(section("Events", "Changes and help requests, newest first."), unsafe_allow_html=True)
                events()

    # Titik, on its own layer
    if show_titik:
        titik(t, store, preset, source, window_min, team)


main()
