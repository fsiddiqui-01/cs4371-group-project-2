"""
SafeStay Seattle: the Task 5 web app.   Run:  streamlit run app.py

"""
import calendar
from pathlib import Path
import pandas as pd
import pydeck as pdk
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
    # What the assistant remembers from this conversation (only the details already given).
    st.subheader("Your trip so far")
    c = st.session_state.state["collected"]
    kinds = {"outlook": "Reported incidents by area", "hotels": "Hotel search", "nearby": "Hotels near a place",
             "best_month": "Best month to visit", "places": "Places to visit"}
    shown = [("Looking for", kinds.get(st.session_state.state["intent"])),
             ("City", c.get("city")),
             ("Check-in", (lambda d: f"{d.day} {d.strftime('%b %Y')}")(pd.to_datetime(c["check_in"])) if c.get("check_in") else None),
             ("Nights", c.get("nights")),
             ("Guests", c.get("guests")),
             ("Budget", f"${c['max_price_per_night']:,.0f} a night" if c.get("max_price_per_night") else None),
             ("Month", calendar.month_name[c["month"]] if c.get("month") else None),
             ("Near", c.get("near")),
             ("Wishes", ", ".join(c.get("preferences") or []) or None)]
    shown = [(k, v) for k, v in shown if v]
    if shown:
        st.markdown(md("\n".join(f"- **{k}:** {v}" for k, v in shown)))
    else:
        st.caption("Nothing yet. Ask a question in the Chat tab.")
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
OSM_CREDIT = "© OpenStreetMap contributors (BBBike Seattle extract)"


def _pretty_date(iso):
    d = pd.to_datetime(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


with map_tab:
    col1, col2 = st.columns(2)
    month = col1.selectbox("Month", list(range(1, 13)), index=6, format_func=lambda m: calendar.month_name[m])
    budget = col2.number_input("Max price per night (USD)", min_value=50, max_value=1000, value=200, step=10)
    month_name = calendar.month_name[month]

    with st.spinner("Loading hotels and places…"):
        hotels, meta = B.map_hotels(budget)          # saved Task 4 prices: no API calls on every click
        top10, top5 = B.places(month, budget)

    # The map's hotel prices come from one saved search, not from the chosen month (labelled in the caption).
    start_d, _, end_d = meta["dates"].partition(" to ")
    price_dates = f"{_pretty_date(start_d)} to {_pretty_date(end_d)}" if end_d else meta["dates"]
    # Fix 1: hover tooltips, so each dot can be identified (pydeck instead of st.map).
    in_budget = hotels[hotels.within_budget].copy()
    in_budget["label"] = in_budget["name"]
    in_budget["detail"] = [f"${p:,.0f} a night (reference rate) · {n.title()}"
                           for p, n in zip(in_budget.cheapest_price, in_budget.neighbourhood.fillna(""))]
    places_pts = top10.copy()
    places_pts["label"] = [f"#{r} {n}" for r, n in zip(places_pts["rank"], places_pts["name"])]
    places_pts["detail"] = [f"{str(k).title()} · {str(n).title()}"
                            for k, n in zip(places_pts["kind"], places_pts["neighbourhood"].fillna(""))]
    layers = [
        pdk.Layer("ScatterplotLayer", data=in_budget[["lat", "lon", "label", "detail"]],
                  get_position="[lon, lat]", get_fill_color=[46, 94, 130, 210], get_radius=60,
                  radius_min_pixels=5, pickable=True),
        pdk.Layer("ScatterplotLayer", data=places_pts[["lat", "lon", "label", "detail"]],
                  get_position="[lon, lat]", get_fill_color=[192, 138, 62, 230], get_radius=80,
                  radius_min_pixels=7, pickable=True),
    ]
    view = pdk.ViewState(latitude=47.615, longitude=-122.335, zoom=11.5)
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_provider="carto", map_style="light",
                             tooltip={"html": "<b>{label}</b><br/>{detail}"}))
    st.caption(md(f":blue[●] {len(in_budget)} hotels at or under ${budget} a night (reference rates from {price_dates})  ·  "
                  f":orange[●] top 10 places to visit in {month_name}  ·  Hover over a dot for details  ·  Map data {OSM_CREDIT}"))

    st.subheader(f"Top 10 places to visit in {month_name}")
    st.dataframe(top10.drop(columns=["lat", "lon"]).rename(columns={
                     "hotels_within_1km": "hotels within 1 km (any price)",
                     "cheapest_nearby_hotel": "cheapest hotel within 1 km",
                     "cheapest_nearby_price": "its reference rate (USD)"}),
                 hide_index=True, width="stretch")
    # Fix 3: say what the nearby-hotel columns count.
    st.caption(md("**Hotels within 1 km** counts every hotel within 1 km of the place, whatever its price; it is not "
                  "limited to your budget. The cheapest nearby hotel and its rate come from the same saved "
                  f"reference prices ({price_dates})."))

    st.subheader("Top 5 neighbourhoods")
    st.dataframe(top5, hide_index=True, width="stretch")
    # Fix 5: the score is a recommendation match, not a safety score.
    st.caption(md("**Score** (out of 100) shows how well a neighbourhood matches our weighted recommendation "
                  "criteria: attractions 30%, fewer reported incidents 25%, hotels within your budget 25% and a "
                  "lower median hotel price 20%. A higher score means a stronger match, **not** that a "
                  "neighbourhood is safer."))

    # Fix 4: the attractions came from a BBBike extract of OpenStreetMap.
    st.caption("**Sources:** " + md(
        f"Attractions: {OSM_CREDIT}. "
        f"Reported incidents: Seattle Police Department, data.seattle.gov, 2022-2024 (Tasks 1-2). "
        f"{A._price_source(meta)}"))
