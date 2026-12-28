"""Configuration and secret loading for TravelMate AI."""
from __future__ import annotations

import os
import streamlit as st


def get_setting(name: str, default: str = "") -> str:
    """Read a setting from Streamlit secrets, falling back to environment variables."""
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = default
    return str(value or os.getenv(name, default)).strip()


GEMINI_API_KEY = get_setting("GEMINI_API_KEY")
TAVILY_API_KEY = get_setting("TAVILY_API_KEY")
GEMINI_MODEL = get_setting("GEMINI_MODEL", "gemini/gemini-2.5-flash")


def configure_environment() -> None:
    """Configure provider environment variables without displaying secret values."""
    if GEMINI_API_KEY:
        os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY
        os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY
    if TAVILY_API_KEY:
        os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
