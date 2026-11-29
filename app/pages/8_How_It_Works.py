"""Page 8: How It Works & Architecture Guide (Phase 7)."""
import streamlit as st

from app.ui.components import empty_state, page_header, render_sidebar
from app.ui.session import init_session_state
from app.ui.theme import apply_theme

st.set_page_config(page_title="CatalogIQ | 8 How It Works", page_icon="💡", layout="wide")
apply_theme()
init_session_state()
render_sidebar(active_page="How It Works")
page_header("8. System Architecture & Algorithms", "Step-by-step technical breakdown of blocking, scoring, grouping, and complexity bounds.", badge="Viva Guide")
empty_state("💡", "System Architecture & Viva Guide", "Full architecture diagram, algorithm justifications, and complexity proofs will be active in Phase 7.")
