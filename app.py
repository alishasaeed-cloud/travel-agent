"""Streamlit user interface for TravelMate AI."""
from __future__ import annotations

import re
import streamlit as st
import folium
from streamlit_folium import st_folium

from agents import get_travel_response
from config import GEMINI_API_KEY, TAVILY_API_KEY
from memory import (
    add_message,
    clear_memory,
    get_history,
    initialize_memory,
)
from tools import find_destination_coordinates


st.set_page_config(
    page_title="TravelMate AI",
    page_icon="✈️",
    layout="wide",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.main .block-container { max-width: 1150px; padding-top: 1.5rem; }
.travel-hero {
  padding: 1.35rem 1.5rem; border-radius: 18px;
  background: linear-gradient(120deg, #102b46, #176b75);
  color: white; margin-bottom: 1.2rem;
}
.travel-hero h1 { color: white; margin: 0; }
.travel-hero p { color: #e2f2f2; margin: .35rem 0 0; }
</style>
""", unsafe_allow_html=True)

initialize_memory()

st.markdown("""
<div class="travel-hero">
  <h1>✈️ TravelMate AI</h1>
  <p>Your AI companion for destinations, weather, and personalized travel plans.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🧭 Travel workspace")
    st.caption("Conversation memory stays in this browser session.")
    if st.button("＋ New conversation", use_container_width=True):
        clear_memory()
        st.rerun()

    st.divider()
    st.subheader("API status")
    st.write(("🟢" if GEMINI_API_KEY else "🔴") + " Gemini API")
    st.write(("🟢" if TAVILY_API_KEY else "🔴") + " Tavily API")
    st.caption("Open-Meteo does not need an API key.")

    st.divider()
    st.subheader("Try an example")
    examples = [
        "Plan a 3-day trip to Lahore focused on history and food.",
        "Find famous attractions in Istanbul.",
        "Check the weather in Murree.",
        "Make my itinerary more budget-friendly.",
    ]
    for example in examples:
        if st.button(example, use_container_width=True):
            st.session_state.pending_prompt = example
            st.rerun()

    st.divider()
    st.caption("CrewAI · Gemini · Tavily · Open-Meteo · Folium")

# Display previous messages.
for message in get_history():
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if not GEMINI_API_KEY:
    st.warning(
        "Gemini API key is missing. Add GEMINI_API_KEY in Streamlit Secrets "
        "before sending a message."
    )
if not TAVILY_API_KEY:
    st.info(
        "Tavily is not configured. Add TAVILY_API_KEY to enable destination web search. "
        "Weather and itinerary tools can still work."
    )

prompt = st.chat_input("Where would you like to travel?")
if "pending_prompt" in st.session_state:
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    add_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    if not GEMINI_API_KEY:
        answer = "Please configure GEMINI_API_KEY in Streamlit Secrets, then try again."
        with st.chat_message("assistant"):
            st.error(answer)
    else:
        try:
            with st.chat_message("assistant"):
                with st.status("TravelMate is working on your request…", expanded=False):
                    answer = get_travel_response(prompt)
                st.markdown(answer)
        except Exception as exc:
            answer = (
                "I couldn't complete that request. Check your Gemini API key, model "
                "access, and installed package versions, then try again.\n\n"
                f"Technical detail: `{type(exc).__name__}: {exc}`"
            )
            with st.chat_message("assistant"):
                st.error(answer)

    add_message("assistant", answer)

    # Lightweight destination tracking for the map.
    if re.search(r"\b(plan|itinerary|trip|travel)\b", prompt, re.I):
        match = re.search(
            r"\b(?:to|in|for)\s+([A-Z][A-Za-zÀ-ÿ.' -]{1,45}?)"
            r"(?=\s+(?:focused|with|for|from|starting|on)\b|[,!?\.]|$)",
            prompt,
        )
        if match:
            st.session_state.active_destination = match.group(1).strip(" .,!?")
            st.rerun()

destination = st.session_state.active_destination
if destination:
    with st.expander(f"🗺️ Destination map: {destination}", expanded=False):
        location = find_destination_coordinates(destination)
        if location:
            latitude, longitude, label = location
            map_object = folium.Map(
                location=[latitude, longitude],
                zoom_start=12,
                control_scale=True,
            )
            folium.Marker(
                [latitude, longitude],
                tooltip=label,
                popup=label,
                icon=folium.Icon(color="green", icon="plane", prefix="fa"),
            ).add_to(map_object)
            st_folium(
                map_object,
                use_container_width=True,
                height=420,
                returned_objects=[],
            )
            st.caption(
                "This map marks the destination center, not individual attraction pins. "
                "Verify exact places and routes before travelling."
            )
        else:
            st.caption("Could not locate this destination on the map.")
