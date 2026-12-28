"""Streamlit user interface. Run with:  streamlit run app.py"""
import html
import re
import time

import streamlit as st
from markdown_it import MarkdownIt

from research_agent import DEPTHS, ResearchError, research

st.set_page_config(page_title="Research Agent", page_icon="🔭", layout="centered")

st.markdown(
    """
<style>
.block-container {max-width: 860px; padding-top: 4.5rem;}
.hero {padding: 2.4rem 2rem; border-radius: 22px; text-align: center; margin-bottom: 1.4rem;
       background: linear-gradient(135deg,#4f46e5 0%,#7c3aed 50%,#db2777 100%);
       box-shadow: 0 18px 40px rgba(124,58,237,.35);}
.hero h1 {color:#fff; font-size:2.5rem; margin:0; padding:0;}
.hero p  {color:#f3e8ff; margin:.6rem 0 0; font-size:1.05rem;}
div.stButton > button, div.stDownloadButton > button, div.stFormSubmitButton > button
  {border-radius: 12px; font-weight: 600; transition: transform .15s;}
div.stButton > button:hover, div.stFormSubmitButton > button:hover {transform: translateY(-2px);}
[data-testid="stMetric"] {background: rgba(124,58,237,.10); border-radius: 14px; padding: .8rem 1rem;}
</style>
<div class="hero">
  <h1>🔭 AI Research Agent</h1>
  <p>Type a topic. The agent searches the web and writes a sourced report.</p>
</div>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def shared_cache() -> dict:
    """Finished reports, shared by all visitors, to save free-tier quota."""
    return {}


def app_key() -> str:
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # no secrets file yet
        return ""


def to_html(title: str, markdown_text: str) -> str:
    body = MarkdownIt("commonmark", {"html": False}).enable("table").render(markdown_text)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>body{{font-family:system-ui;max-width:760px;"
        "margin:40px auto;padding:0 20px;line-height:1.65}h1,h2{color:#4f46e5}"
        "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:6px}</style>"
        f"</head><body>{body}</body></html>"
    )


# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    depth = st.radio("Research depth", list(DEPTHS), index=1,
                     help="Deeper research is slower and uses more free quota.")
    language = st.selectbox("Report language", ["English", "Urdu", "Arabic", "Spanish", "French"])
    recency = st.selectbox("Sources from", ["Any time", "Past year", "Past month", "Past week"])
    with st.expander("🔑 Use your own Gemini key"):
        own_key = st.text_input("API key", type="password",
                                help="Optional. Used only for your session.")
        st.markdown("[Get a free key](https://aistudio.google.com/apikey)")

# ---------- Input ----------
st.session_state.setdefault("topic", "")
st.session_state.setdefault("history", [])

st.caption("Try an example:")
examples = ["AI agents in healthcare", "Solar energy in Pakistan", "Future of remote work"]
for column, example in zip(st.columns(len(examples)), examples):
    if column.button(example, width="stretch"):
        st.session_state.topic = example

with st.form("research_form"):
    topic = st.text_area("Research topic", key="topic", max_chars=300,
                         placeholder="e.g. How is AI changing education in 2026?")
    submitted = st.form_submit_button("🚀 Start research", type="primary",
                                      width="stretch")

# ---------- Run ----------
if submitted:
    topic = " ".join(topic.split())
    api_key = own_key.strip() or app_key()
    timelimit = {"Any time": None, "Past year": "y", "Past month": "m", "Past week": "w"}[recency]
    cache_key = (topic.lower(), depth, language, timelimit)
    cache = shared_cache()
    cached = cache.get(cache_key)

    if len(topic) < 5:
        st.warning("Please enter a topic of at least 5 characters.")
    elif cached and time.time() - cached["created"] < 6 * 3600:
        st.session_state.history.insert(0, cached)
        st.toast("Loaded a recent report on this topic.", icon="⚡")
    elif not api_key:
        st.error("No API key found. Add GEMINI_API_KEY to your Streamlit secrets, "
                 "or paste your own key in the sidebar.")
    else:
        started = time.time()
        with st.status("Your agent is working...", expanded=True) as status:
            st.write("This usually takes a few minutes. Please keep this tab open.")
            try:
                result = research(topic, api_key, depth, language, timelimit, on_status=st.write)
            except ResearchError as error:
                status.update(label="Research stopped", state="error")
                st.error(str(error))
            else:
                result.update(topic=topic, seconds=int(time.time() - started),
                              created=time.time())
                if len(cache) >= 100:
                    cache.clear()
                cache[cache_key] = result
                st.session_state.history.insert(0, result)
                status.update(label="Report ready!", state="complete", expanded=False)

# ---------- Results ----------
history = st.session_state.history
if history:
    with st.sidebar:
        st.header("🕘 This session")
        choice = st.radio("Reports", range(len(history)),
                          format_func=lambda i: history[i]["topic"][:40],
                          key=f"pick_{len(history)}", label_visibility="collapsed")
    item = history[choice]

    a, b, c = st.columns(3)
    a.metric("Words", len(item["report"].split()))
    b.metric("Sources found", len(item["sources"]))
    c.metric("Time", f"{item['seconds']}s")
    st.caption(f"Written by `{item['model']}`. AI can make mistakes: check important facts.")

    report_tab, sources_tab = st.tabs(["📄 Report", "🔗 All sources searched"])
    with report_tab:
        with st.container(border=True):
            st.markdown(item["report"])
    with sources_tab:
        for url, title in item["sources"].items():
            clean = re.sub(r"[\[\]]", "", title)
            st.markdown(f"- [{clean}](<{url}>)")

    name = re.sub(r"[^A-Za-z0-9]+", "-", item["topic"]).strip("-")[:50] or "report"
    left, right = st.columns(2)
    left.download_button("⬇️ Markdown", item["report"], f"{name}.md", "text/markdown",
                         width="stretch")
    right.download_button("⬇️ Web page (print to PDF)", to_html(item["topic"], item["report"]),
                          f"{name}.html", "text/html", width="stretch")
