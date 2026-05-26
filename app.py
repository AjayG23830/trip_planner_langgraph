"""
Streamlit Web UI for the Multi-Agent Trip Planner.
Run with:  streamlit run app.py
"""

import streamlit as st
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

st.set_page_config(
    page_title="AI Trip Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar: API Key inputs ────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Configuration")
    st.markdown("---")
    openai_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
    openweather_key = st.text_input("OpenWeatherMap API Key", type="password", value=os.getenv("OPENWEATHER_API_KEY", ""))
    amadeus_id = st.text_input("Amadeus Client ID", type="password")
    amadeus_secret = st.text_input("Amadeus Client Secret", type="password")

    if openai_key:
        os.environ["OPENAI_API_KEY"] = openai_key
    if openweather_key:
        os.environ["OPENWEATHER_API_KEY"] = openweather_key
    if amadeus_id:
        os.environ["AMADEUS_CLIENT_ID"] = amadeus_id
    if amadeus_secret:
        os.environ["AMADEUS_CLIENT_SECRET"] = amadeus_secret

    st.markdown("---")
    st.markdown("**Note:** Without API keys, the system uses intelligent mock data.")

# ── Main UI ────────────────────────────────────────────────────────────────────
st.title("✈️ AI Multi-Agent Trip Planner")
st.caption("Powered by LangGraph + OpenAI | 10 Specialized Agents + Orchestrator")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Trip Details")
    source = st.text_input("From (Source City)", "Bangalore")
    destination = st.text_input("To (Destination)", "Goa")

    date_col1, date_col2 = st.columns(2)
    with date_col1:
        start_date = st.date_input("Start Date")
    with date_col2:
        end_date = st.date_input("End Date")

    budget = st.number_input("Total Budget (₹)", min_value=5000, max_value=500000, value=30000, step=1000)
    num_travelers = st.slider("Number of Travellers", 1, 10, 2)

with col2:
    st.subheader("Preferences")
    travel_type = st.selectbox("Travel Type", ["couple", "solo", "family", "business"])
    hotel_pref = st.selectbox("Hotel Preference", ["mid-range", "budget", "luxury"])
    food_pref = st.selectbox("Food Preference", ["any", "veg", "non-veg", "vegan"])
    transport_pref = st.selectbox("Transport Preference", ["flight", "train", "car", "any"])
    luxury_vs_budget = st.selectbox("Style", ["balanced", "luxury", "budget"])

st.subheader("Interests & Special Requests")
interests_input = st.text_input("Places of Interest (comma-separated)", "beach, nightlife, sightseeing, seafood")
special_requests = st.text_area("Special Requests", "Prefer beach-facing hotel. Need seafood restaurant recommendations.")

# ── Run Button ────────────────────────────────────────────────────────────────
st.markdown("---")
run_col, _ = st.columns([1, 3])

with run_col:
    run_btn = st.button("🚀 Plan My Trip", type="primary", use_container_width=True)

if run_btn:
    if not openai_key:
        st.error("Please enter your OpenAI API Key in the sidebar to continue.")
        st.stop()

    duration = (end_date - start_date).days or 5
    interests = [i.strip() for i in interests_input.split(",") if i.strip()]

    query = (
        f"Plan a {duration}-day {destination} trip from {source} for {num_travelers} {'person' if num_travelers == 1 else 'people'} "
        f"({travel_type}). Budget: ₹{budget:,}. Travel dates: {start_date} to {end_date}. "
        f"Hotel preference: {hotel_pref}. Food: {food_pref}. Transport: {transport_pref}. "
        f"Interests: {', '.join(interests)}. Style: {luxury_vs_budget}. "
        f"Special requests: {special_requests}"
    )

    st.info(f"**Query:** {query}")

    # Progress display
    progress_bar = st.progress(0)
    status_text = st.empty()
    agent_log = st.expander("🔍 Agent Activity Log", expanded=True)

    from graph.workflow import compile_graph

    graph = compile_graph()

    initial_state = {
        "messages": [{"role": "user", "content": query}],
        "user_profile": {},
        "trip_preferences": {
            "source": source, "destination": destination,
            "start_date": str(start_date), "end_date": str(end_date),
            "duration_days": duration, "budget_inr": float(budget),
            "num_travelers": num_travelers, "travel_type": travel_type,
            "hotel_preference": hotel_pref, "food_preference": food_pref,
            "transport_preference": transport_pref,
            "places_of_interest": interests, "luxury_vs_budget": luxury_vs_budget,
            "special_requests": special_requests,
        },
        "orchestrator_decision": {"completed_agents": [], "failed_agents": [], "retry_count": 0},
        "errors": [], "iteration_count": 0, "final_output": "",
    }

    AGENT_STEPS = [
        "user_input_agent", "memory_agent", "weather_agent", "transport_agent",
        "hotel_agent", "places_agent", "budget_agent", "itinerary_agent",
        "review_agent", "pdf_agent",
    ]
    completed_count = 0
    final_state = None

    with agent_log:
        try:
            for step in graph.stream(initial_state, {"recursion_limit": 50}):
                node_name = list(step.keys())[0]
                node_state = step[node_name]

                if node_name == "orchestrator":
                    decision = node_state.get("orchestrator_decision", {})
                    reason = decision.get("reason", "")
                    next_a = decision.get("next_agent", "?")
                    st.write(f"🧠 **Orchestrator** → `{next_a}` | {reason}")
                    status_text.text(f"Orchestrating: {reason}")
                else:
                    st.write(f"✅ **{node_name}** completed")
                    if node_name in AGENT_STEPS:
                        completed_count = min(completed_count + 1, len(AGENT_STEPS))
                        progress_bar.progress(completed_count / len(AGENT_STEPS))
                    status_text.text(f"Completed: {node_name}")

                final_state = node_state

        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

    progress_bar.progress(1.0)
    status_text.text("Done!")

    if final_state:
        st.success("✈️ Your trip plan is ready!")
        st.markdown("---")

        tabs = st.tabs(["📋 Summary", "🌤️ Weather", "✈️ Transport", "🏨 Hotel", "📍 Places", "💰 Budget", "🗓️ Itinerary", "📄 PDF"])

        with tabs[0]:
            prefs = final_state.get("trip_preferences", {})
            st.subheader(f"Trip to {prefs.get('destination', destination)}")
            c1, c2, c3 = st.columns(3)
            c1.metric("Duration", f"{prefs.get('duration_days', duration)} days")
            c2.metric("Travellers", prefs.get("num_travelers", num_travelers))
            budget_s = final_state.get("budget_summary", {})
            c3.metric("Est. Cost", f"₹{budget_s.get('total_estimated', 0):,.0f}", delta=f"₹{budget_s.get('remaining', 0):,.0f} remaining")

        with tabs[1]:
            weather = final_state.get("weather_data", {})
            if weather:
                st.write("**Forecast:**")
                for f in weather.get("forecast", [])[:7]:
                    st.write(f"📅 {f.get('date')} — {f.get('temp_min')}°C to {f.get('temp_max')}°C — {f.get('description', '').title()}")
                if weather.get("alerts"):
                    st.warning("⚠️ " + " | ".join(weather["alerts"]))

        with tabs[2]:
            transport = final_state.get("transport_data", {})
            flights = transport.get("flights", {})
            if flights:
                st.subheader("Outbound Flights")
                for f in flights.get("outbound", [])[:3]:
                    st.write(f"✈️ {f.get('airline')} {f.get('flight_no')} | Dep: {f.get('departure')} | ₹{f.get('price_inr', 0):,}")
                st.subheader("Return Flights")
                for f in flights.get("return", [])[:3]:
                    st.write(f"✈️ {f.get('airline')} {f.get('flight_no')} | Dep: {f.get('departure')} | ₹{f.get('price_inr', 0):,}")

        with tabs[3]:
            hotel = final_state.get("hotel_data", {})
            rec = hotel.get("recommended", {})
            if rec:
                st.subheader(f"Recommended: {rec.get('name', '')}")
                st.write(f"⭐ {'★' * int(rec.get('stars', 3))}  |  Rating: {rec.get('rating', 0)}/10")
                st.write(f"📍 {rec.get('location', '')}")
                st.write(f"💰 ₹{rec.get('price_per_night', 0):,}/night  |  Total: ₹{hotel.get('total_cost', 0):,.0f}")
                st.write(f"🛎️ Amenities: {', '.join(rec.get('amenities', []))}")

        with tabs[4]:
            places = final_state.get("places_data", {})
            for attr in places.get("attractions", [])[:8]:
                st.write(f"📍 **{attr.get('name')}** — {attr.get('category', '').title()} | ⭐{attr.get('rating', 0)} | Entry: ₹{attr.get('entry_fee', 0)}")
            if places.get("restaurants"):
                st.subheader("Restaurants")
                for r in places["restaurants"][:5]:
                    st.write(f"🍽️ {r.get('name')} — {r.get('cuisine')} | Avg: ₹{r.get('avg_cost', 0)}")

        with tabs[5]:
            budget_s = final_state.get("budget_summary", {})
            if budget_s:
                cols = st.columns(3)
                cols[0].metric("Transport", f"₹{budget_s.get('transport_cost', 0):,.0f}")
                cols[1].metric("Hotel", f"₹{budget_s.get('hotel_cost', 0):,.0f}")
                cols[2].metric("Food", f"₹{budget_s.get('food_cost', 0):,.0f}")
                cols2 = st.columns(3)
                cols2[0].metric("Activities", f"₹{budget_s.get('activities_cost', 0):,.0f}")
                cols2[1].metric("Misc", f"₹{budget_s.get('misc_cost', 0):,.0f}")
                cols2[2].metric("TOTAL", f"₹{budget_s.get('total_estimated', 0):,.0f}")
                if not budget_s.get("within_budget"):
                    st.error("⚠️ Trip cost exceeds budget!")
                for tip in budget_s.get("savings_tips", []):
                    st.write(f"💡 {tip}")

        with tabs[6]:
            itinerary = final_state.get("itinerary", {})
            if itinerary:
                st.subheader(itinerary.get("trip_title", ""))
                for day in itinerary.get("days", []):
                    with st.expander(f"Day {day.get('day')} — {day.get('date', '')} | {day.get('theme', '')}"):
                        st.write("**Morning:**", " | ".join(day.get("morning", [])))
                        st.write("**Afternoon:**", " | ".join(day.get("afternoon", [])))
                        st.write("**Evening:**", " | ".join(day.get("evening", [])))
                        st.write("**Meals:**", str(day.get("meals", {})))
                        st.write("**Transport:**", day.get("transport", ""))
                        st.write(f"**Est. Cost:** ₹{day.get('estimated_cost', 0):,.0f}")

        with tabs[7]:
            pdf_status = final_state.get("pdf_status", {})
            if pdf_status.get("generated"):
                pdf_path = pdf_status.get("file_path", "")
                st.success(f"✅ PDF generated: **{pdf_status.get('file_name')}**")
                if pdf_path and Path(pdf_path).exists():
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            label="📥 Download Trip Plan PDF",
                            data=f,
                            file_name=pdf_status.get("file_name", "trip_plan.pdf"),
                            mime="application/pdf",
                        )
            else:
                st.warning("PDF generation pending or failed.")
                if pdf_status.get("error"):
                    st.error(pdf_status["error"])
