"""
SafeStay Seattle: the Task 5 web app.   Run:  streamlit run app.py

"""
import calendar
from pathlib import Path
import pandas as pd
import streamlit as st

from task5 import assistant as A
from task5 import backend as B
from task5.llm_temp import load_env

load_env() # API keys come from .env / environment, never the UI
st.set_page_config(page_title="SafeStay Seattle", page_icon=str(Path(__file__).resolve().parent / "assets" / "shell.png"), layout="wide")

# Look and feel: ocean colours (theme in .streamlit/config.toml) and our waterfront photo as the banner.
import base64
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


def _img64(name):
    """Photo as base64 text, so it can sit in the banner's CSS. Missing file -> no photo."""
    p = ASSETS / name
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else ""


_bg = _img64("waterfront.jpg")
_logo = _img64("logo.jpg")
# the sidebar uses the logo's own cream (#EDE6E0, see .streamlit/config.toml) so the logo blends in
_photo = f", url(data:image/jpeg;base64,{_bg}) right center / cover" if _bg else ""
# Banner: our waterfront photo with the tagline. The logo itself sits in the sidebar.
st.markdown(f"""
<style>
.hero {{background: linear-gradient(90deg, rgba(30,62,88,0.82) 0%, rgba(30,62,88,0.45) 50%, rgba(30,62,88,0.0) 100%){_photo};
       background-color: #2E5E82; border-radius: 28px; padding: 52px 48px; min-height: 250px; margin-bottom: 8px;}}
.hero h2 {{font-family: Georgia, serif; color: #FFFDF9; font-size: 2.4rem; margin: 0 0 8px 0; padding: 0;}}
.hero p {{color: #F3EEE6; font-size: 1.15rem; margin: 0; max-width: 540px;}}
.pills {{margin-top: 18px;}}
.pill {{display: inline-block; background: #FFFDF9; color: #2E5E82; border: 1px solid #D9BF8C;
       border-radius: 999px; padding: 5px 15px; margin: 0 8px 6px 0; font-size: 0.92rem; font-weight: 600;}}
.side-logo {{width: 100%; display: block; margin: -8px 0 6px 0;
       -webkit-mask-image: radial-gradient(ellipse 50% 50% at center, #000 80%, transparent 100%);
       mask-image: radial-gradient(ellipse 50% 50% at center, #000 80%, transparent 100%);}}
</style>
<div class="hero">
  <h2>Plan your Seattle stay</h2>
  <p>Find a hotel by the water, see what to visit and pick the best month, in plain English.
     Every number comes from real city data.</p>
  <div class="pills">
    <span class="pill"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="#B8924A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;margin-right:6px"><path d="M3 18V7"/><path d="M3 14h18v4"/><path d="M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11" r="2"/></svg>Hotel prices</span><span class="pill"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="#B8924A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;margin-right:6px"><path d="M12 21s-6-5.3-6-10a6 6 0 0 1 12 0c0 4.7-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/></svg>Places to visit</span>
    <span class="pill"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="#B8924A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;margin-right:6px"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4"/></svg>Best month to go</span><span class="pill"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="#B8924A" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;margin-right:6px"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>Reported incidents</span>
  </div>
</div>
""", unsafe_allow_html=True)

# Cache teammates' data functions so repeat questions don't reload anything.
# (search_hotels is NOT cached here: its own disk cache decides live vs cached prices.)
for name in ["outlook", "best_months", "places", "all_attractions", "all_hotels", "nearby", "map_hotels"]:
    if not hasattr(getattr(B, name), "clear"):           # wrap only once per server
        setattr(B, name, st.cache_data(show_spinner=False)(getattr(B, name)))

# state that survives reruns
if "chat" not in st.session_state:
    st.session_state.chat = []               # what is shown: {"role", "content", "tables", "sources"}
    st.session_state.state = A.new_state()   # what the assistant knows (fields, intent, pending question)


def md(text):
    """Streamlit treats $...$ as maths; escape dollar signs so prices display correctly."""
    return text.replace("$", "\\$")


def show(m):
    with st.chat_message(m["role"], avatar=str(ASSETS / "shell.png") if m["role"] == "assistant" else ":material/person:"):
        st.markdown(md(m["content"]))
        for title, df in m.get("tables", []):
            st.caption(title)
            st.dataframe(df, hide_index=True, width="stretch")
        if m.get("sources"):
            st.caption("**Sources:** " + md(" · ".join(m["sources"])))


# sidebar
with st.sidebar:
    if _logo:
        st.markdown(f'<img class="side-logo" src="data:image/jpeg;base64,{_logo}" alt="SafeStay Seattle logo">',
                    unsafe_allow_html=True)
    else:
        st.title("SafeStay Seattle")
    st.caption("Plan a stay in Seattle using open city data. Prices are searched and compared, never booked.")
    if st.button("New conversation", icon=":material/refresh:", width="stretch"):
        st.session_state.chat = []
        st.session_state.state = A.new_state()
        st.rerun()
    st.session_state.state["live"] = st.toggle("Live hotel prices (up to 20 hotels)", value=False,
                                               help="Off = use cached prices, labelled with their age.")
    st.subheader("Details collected so far")
    c = st.session_state.state["collected"]
    st.json({"intent": st.session_state.state["intent"], **{k: v for k, v in c.items()}}, expanded=False)
    if B.STUBBED:
        st.warning("Placeholder data still in use for: " + ", ".join(B.STUBBED))

chat_tab, map_tab = st.tabs([":material/chat_bubble: Chat", ":material/map: Map"])

# chat page
with chat_tab:
    if not st.session_state.chat:
        st.markdown("#### What would you like to plan?")
        examples = [
            ("Cheap hotels", ":material/hotel:", "Hotels for 2 guests, 3 nights from 2027-03-12, under $150 a night"),
            ("Near Pike Place", ":material/location_on:", "Hotels near Pike Place Market for 3 nights from 2027-01-08, 2 guests, under $250"),
            ("Best month", ":material/wb_sunny:", "When is the best month to visit Seattle?"),
            ("Things to see", ":material/museum:", "Which neighbourhood is best to stay in for museums in August, under $200 a night?"),
        ]
        cols = st.columns(len(examples))
        for col, (label, icon, text) in zip(cols, examples):
            if col.button(label, icon=icon, help=text, width="stretch"):
                st.session_state.suggested = text      # sent as if typed, on the rerun below
                st.rerun()
        st.caption("Or type your own question below. Prices are compared, never booked.")
    for m in st.session_state.chat:
        show(m)

    prompt = st.chat_input("Ask about a trip to Seattle…") or st.session_state.pop("suggested", None)
    if prompt:
        user_msg = {"role": "user", "content": prompt}
        st.session_state.chat.append(user_msg)
        show(user_msg)
        with st.spinner("Working on it…"):
            r = A.handle(prompt, st.session_state.state)
        bot_msg = {"role": "assistant", "content": r["text"], "tables": r["tables"], "sources": r["sources"]}
        st.session_state.chat.append(bot_msg)
        st.rerun()                           # redraw so the sidebar shows the updated fields

# map page
with map_tab:
    col1, col2 = st.columns(2)
    month = col1.selectbox("Month", list(range(1, 13)), index=6, format_func=lambda m: calendar.month_name[m])
    budget = col2.number_input("Max price per night (USD)", min_value=50, max_value=1000, value=200, step=10)

    with st.spinner("Loading hotels and places…"):
        hotels, meta = B.map_hotels(budget)          # saved Task 4 prices: no API calls on every click
        top10, top5 = B.places(month, budget)

    in_budget = hotels[hotels.within_budget]
    pts = pd.concat([
        pd.DataFrame({"lat": in_budget.lat, "lon": in_budget.lon, "color": "#2E5E82", "size": 40}),
        pd.DataFrame({"lat": top10.lat, "lon": top10.lon, "color": "#C08A3E", "size": 70}),
    ])
    st.map(pts, latitude="lat", longitude="lon", color="color", size="size")
    st.caption(f":blue[●] {len(in_budget)} hotels within \\${budget} a night (saved prices for {meta['dates']})  ·  "
               f":orange[●] top 10 places to visit in {calendar.month_name[month]}  ·  Map data © OpenStreetMap contributors")

    st.subheader(f"Top 10 places to visit in {calendar.month_name[month]}")
    st.dataframe(top10.drop(columns=["lat", "lon"]), hide_index=True, width="stretch")
    st.subheader("Top 5 neighbourhoods")
    st.dataframe(top5, hide_index=True, width="stretch")
    st.caption("**Sources:** " + md(
        f"Attractions: © OpenStreetMap contributors (Overpass API). "
        f"Reported incidents: Seattle Police Department, data.seattle.gov, 2022-2024 (Tasks 1-2). "
        f"{A._price_source(meta)}"))
