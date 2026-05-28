from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from models.schemas import TravelPlanState, TravelStyle, UserPreferences

st.set_page_config(page_title="GoChina — AI Travel Planner", page_icon="✈️", layout="wide")

st.title("GoChina — AI Travel Planner")
st.markdown("Tell us where you want to go and we'll build your itinerary.")

st.divider()

col1, col2 = st.columns([1, 2])

CITIES = ["Shanghai", "Chengdu", "Guilin", "Shenzhen"]
CITY_DESCRIPTIONS = {
    "Shanghai": "Cosmopolitan city — Art Deco heritage, skyline, world-class food",
    "Chengdu": "Giant pandas, Sichuan cuisine, teahouse culture",
    "Guilin": "Iconic karst mountains, Li River cruise, rice terraces",
    "Shenzhen": "Tech & innovation city, modern architecture, easy access to Hong Kong",
}

with col1:
    st.subheader("Your trip details")

    destination_city = st.radio(
        "Where do you want to go?",
        CITIES,
        format_func=lambda c: f"**{c}** — {CITY_DESCRIPTIONS[c]}",
    )

    st.divider()

    departure = st.text_input("Departing from", value="London", placeholder="e.g. London, Paris, Amsterdam")
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        start_date = st.date_input("Arrival date")
    with col_d2:
        end_date = st.date_input("Departure date")

    budget = st.number_input("Total budget (€)", min_value=500, max_value=20000, value=2000, step=100,
                              help="Covers flights, accommodation and activities")
    travelers = st.number_input("Number of travellers", min_value=1, max_value=10, value=1)
    style = st.selectbox(
        "Travel style",
        ["comfort", "budget", "luxury", "adventure", "cultural", "relaxation"],
        format_func=lambda x: {
            "comfort": "Comfort", "budget": "Budget", "luxury": "Luxury",
            "adventure": "Adventure", "cultural": "Cultural", "relaxation": "Relaxation",
        }[x],
    )
    interests = st.multiselect(
        "Interests (optional)",
        ["food", "history", "art", "nature", "shopping", "photography", "adventure", "architecture"],
    )
    notes = st.text_area("Anything else we should know?",
                         placeholder="e.g. vegetarian, allergic to nuts, limited walking ability...")

    plan_btn = st.button("Generate my itinerary →", type="primary", use_container_width=True)

with col2:
    if plan_btn:
        if end_date <= start_date:
            st.error("Departure date must be after arrival date.")
        else:
            with st.spinner("Planning your trip..."):
                from orchestrator.pipeline import TravelPlanningPipeline
                prefs = UserPreferences(
                    budget=float(budget),
                    travel_style=TravelStyle(style),
                    departure_city=departure,
                    start_date=start_date.strftime("%Y-%m-%d"),
                    end_date=end_date.strftime("%Y-%m-%d"),
                    num_travelers=travelers,
                    interests=interests,
                    notes=notes,
                    destination_city=destination_city,
                )
                pipeline = TravelPlanningPipeline()
                state: TravelPlanState = asyncio.run(pipeline.run(prefs))

            st.success("Your itinerary is ready!")

            if state.selected_destination:
                d = state.selected_destination
                st.subheader(f"{d.city}, {d.country}")
                st.write(d.description)
                if d.highlights:
                    st.write("**Highlights:** " + " · ".join(d.highlights))

            tab1, tab2, tab3, tab4 = st.tabs(["✈️ Flights", "🏨 Hotel", "📅 Itinerary", "💰 Budget"])

            with tab1:
                if state.flight_result:
                    fr = state.flight_result
                    if fr.recommended_outbound:
                        o = fr.recommended_outbound
                        st.metric("Outbound flight", f"{o.airline} {o.flight_no}",
                                  f"€{o.price:.0f} · {o.duration_hours}h · {o.stops} stop(s)")
                    if fr.recommended_return:
                        r = fr.recommended_return
                        st.metric("Return flight", f"{r.airline} {r.flight_no}",
                                  f"€{r.price:.0f} · {r.duration_hours}h · {r.stops} stop(s)")
                    st.write(f"**Total flights:** €{fr.total_flight_cost:.0f}")

            with tab2:
                if state.hotel_result and state.hotel_result.recommended:
                    h = state.hotel_result.recommended
                    st.metric("Recommended hotel", h.name, f"{'⭐' * int(h.star_rating)} {h.star_rating}-star")
                    st.write(f"€{h.price_per_night:.0f} / night × {state.hotel_result.total_nights} nights")
                    if h.amenities:
                        st.write("**Amenities:** " + " · ".join(h.amenities))
                    st.write(f"**Total accommodation:** €{state.hotel_result.total_hotel_cost:.0f}")

            with tab3:
                if state.activity_result:
                    for day in state.activity_result.day_plans:
                        st.markdown(f"### {day.date}")
                        for act in day.activities:
                            price_str = f"€{act.price:.0f}" if act.price > 0 else "Free"
                            tip = f" — *{act.description}*" if act.description else ""
                            st.write(f"**{act.time_slot.capitalize()}** · {act.name} · {act.duration_hours}h · {price_str}{tip}")
                        st.write(f"*Day total: €{day.day_cost:.0f}*")
                        st.divider()

            with tab4:
                if state.budget_breakdown:
                    bb = state.budget_breakdown
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Flights", f"€{bb.flight_cost:.0f}")
                    c2.metric("Hotel", f"€{bb.hotel_cost:.0f}")
                    c3.metric("Activities", f"€{bb.activity_cost:.0f}")
                    st.divider()
                    remaining = bb.budget - bb.total_cost
                    st.metric(
                        "Total vs budget",
                        f"€{bb.total_cost:.0f} / €{bb.budget:.0f}",
                        delta=f"{'€'+str(int(abs(remaining)))+' under' if remaining >= 0 else '€'+str(int(abs(remaining)))+' over'}",
                        delta_color="normal" if remaining >= 0 else "inverse",
                    )
                    if state.adjustment_round > 0:
                        st.info(f"Budget adjusted over {state.adjustment_round} round(s) to fit your budget.")
                    if bb.suggestions:
                        st.write("**Tips:**")
                        for s in bb.suggestions:
                            st.write(f"- {s}")

            if state.error_messages:
                for msg in state.error_messages:
                    st.warning(msg)
    else:
        st.markdown("""
        <div style="display:flex; align-items:center; justify-content:center; height:400px; color:#999; font-size:1.1rem;">
            Fill in your trip details on the left to get started.
        </div>
        """, unsafe_allow_html=True)
