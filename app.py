"""
SafeStay Seattle: the Task 5 web app.   Run:  streamlit run app.py

Streamlit runs this whole file again on EVERY click or message. Anything that must
survive (the conversation, the fields collected so far) lives in st.session_state.
Slow data loading is wrapped in st.cache_data so it runs once, not on every rerun.
"""
import calendar
import pandas as pd
import pydeck as pdk
import streamlit as st

from task5 import assistant as A
from task5 import backend as B
from task5.llm_temp import load_env

load_env()                                   # API keys come from .env / environment, never the UI
st.set_page_config(page_title="SafeStay Seattle", page_icon="🧳", layout="wide")

# Cache teammates' data functions so repeat questions don't reload anything.
# (search_hotels is NOT cached here: its own disk cache decides live vs cached prices.)
for name in ["outlook", "best_months", "places", "all_attractions", "all_hotels", "nearby", "map_hotels"]:
    if not hasattr(getattr(B, name), "clear"):           # wrap only once per server
        setattr(B, name, st.cache_data(show_spinner=False)(getattr(B, name)))

# ----------------------------------------------------------------- state that survives reruns
if "chat" not in st.session_state:
    st.session_state.chat = []               # what is shown: {"role", "content", "tables", "sources"}
    st.session_state.state = A.new_state()   # what the assistant knows (fields, intent, pending question)


def md(text):
    """Streamlit treats $...$ as maths; escape dollar signs so prices display correctly."""
    return text.replace("$", "\\$")


def show(m):
    with st.chat_message(m["role"]):
        st.markdown(md(m["content"]))
        for title, df in m.get("tables", []):
            st.caption(title)
            st.dataframe(df, hide_index=True, width="stretch")
        if m.get("sources"):
            st.caption("**Sources:** " + md(" · ".join(m["sources"])))


# ----------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("🧳 SafeStay Seattle")
    st.caption("Plan a stay in Seattle using open city data. Prices are searched and compared, never booked.")
    if st.button("🔄 New conversation", width="stretch"):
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
             ("Check-in", pd.to_datetime(c["check_in"]).strftime("%-d %b %Y") if c.get("check_in") else None),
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

chat_tab, map_tab = st.tabs(["💬 Chat", "🗺️ Map"])

# ----------------------------------------------------------------- chat page
with chat_tab:
    if not st.session_state.chat:
        st.info('Try: "I\'m going to Seattle for three nights from 10 July 2027, 2 guests, '
                'budget $180 a night. What\'s the cheapest hotel in a calmer area?"')
    for m in st.session_state.chat:
        show(m)

    prompt = st.chat_input("Ask about a trip to Seattle…")
    if prompt:
        user_msg = {"role": "user", "content": prompt}
        st.session_state.chat.append(user_msg)
        show(user_msg)
        with st.spinner("Working on it…"):
            r = A.handle(prompt, st.session_state.state)
        bot_msg = {"role": "assistant", "content": r["text"], "tables": r["tables"], "sources": r["sources"]}
        st.session_state.chat.append(bot_msg)
        st.rerun()                           # redraw so the sidebar shows the updated fields

# ----------------------------------------------------------------- map page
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

    # Fix 2: the map's hotel prices come from one saved search, not from the chosen month.
    start_d, _, end_d = meta["dates"].partition(" to ")
    price_dates = f"{_pretty_date(start_d)} to {_pretty_date(end_d)}" if end_d else meta["dates"]
    st.info(md(f"**Hotel prices on this map are reference rates** from one saved search for {price_dates}, "
               f"**not quotes for {month_name}.** The month you choose changes the reported-incident data and "
               f"the attraction and neighbourhood rankings, not the hotel-price dates. "
               f"For prices on your own dates, ask in the Chat tab."))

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
                  get_position="[lon, lat]", get_fill_color=[31, 119, 180, 200], get_radius=60,
                  radius_min_pixels=5, pickable=True),
        pdk.Layer("ScatterplotLayer", data=places_pts[["lat", "lon", "label", "detail"]],
                  get_position="[lon, lat]", get_fill_color=[228, 87, 46, 220], get_radius=80,
                  radius_min_pixels=7, pickable=True),
    ]
    view = pdk.ViewState(latitude=47.615, longitude=-122.335, zoom=11.5)
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, map_provider="carto", map_style="light",
                             tooltip={"html": "<b>{label}</b><br/>{detail}"}))
    st.caption(md(f"🔵 {len(in_budget)} hotels at or under ${budget} a night (reference rates)  ·  "
                  f"🔴 top 10 places to visit in {month_name}  ·  Hover over a dot for details  ·  Map data {OSM_CREDIT}"))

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
