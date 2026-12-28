"""Short-term conversational memory stored in Streamlit session state."""
from __future__ import annotations

import streamlit as st


def initialize_memory() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_destination" not in st.session_state:
        st.session_state.active_destination = ""
    if "last_itinerary" not in st.session_state:
        st.session_state.last_itinerary = ""


def get_history() -> list[dict[str, str]]:
    return list(st.session_state.messages)


def add_message(role: str, content: str) -> None:
    st.session_state.messages.append({"role": role, "content": content})


def clear_memory() -> None:
    st.session_state.messages = []
    st.session_state.active_destination = ""
    st.session_state.last_itinerary = ""


def format_recent_history(limit: int = 12) -> str:
    recent = st.session_state.messages[-limit:]
    if not recent:
        return "No previous conversation."
    return "\n".join(
        f"{'User' if item['role'] == 'user' else 'TravelMate'}: {item['content']}"
        for item in recent
    )
