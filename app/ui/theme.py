"""Global design system, CSS injection, tokens, and chrome-hiding for CatalogIQ.

Adheres strictly to docs/03_DESIGN_SYSTEM.md:
  - Linear/Stripe style calm, high-density analyst UI
  - Inter for typography, JetBrains Mono for identifiers/GTINs/scores
  - Custom tokens for colors, radii, shadows, and spacing
  - Complete elimination of default Streamlit chrome
"""

import streamlit as st

GLOBAL_CSS = """
<style>
/* 1. Google Fonts: Inter & JetBrains Mono */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* 2. Design Tokens */
:root {
    --bg: #F7F8FB;
    --surface: #FFFFFF;
    --border: #E6E8F0;
    --border-hover: #CBD5E1;
    --text: #0F172A;
    --muted: #64748B;
    --brand: #4F46E5;
    --brand-hover: #4338CA;
    --brand-weak: #EEF2FF;
    --accent: #14B8A6;
    --ok: #16A34A;
    --ok-weak: #DCFCE7;
    --warn: #D97706;
    --warn-weak: #FEF3C7;
    --bad: #DC2626;
    --bad-weak: #FEE2E2;
    --info: #2563EB;
    --info-weak: #DBEAFE;
    --radius-card: 12px;
    --radius-input: 8px;
    --radius-chip: 999px;
    --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.05);
    --shadow-md: 0 4px 16px rgba(16, 24, 40, 0.04), 0 1px 2px rgba(16, 24, 40, 0.06);
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

/* 3. Global Typography & Background */
html, body, [class*="css"] {
    font-family: var(--font-sans);
    color: var(--text);
    background-color: var(--bg);
    -webkit-font-smoothing: antialiased;
}

/* Base App Container */
.stApp {
    background-color: var(--bg);
}

.main .block-container {
    max-width: 1320px;
    padding-top: 1.5rem;
    padding-bottom: 3.5rem;
    padding-left: 2rem;
    padding-right: 2rem;
}

/* 4. Streamlit Chrome Clean-up: Transparent header, KEEP sidebar expand button visible */
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 3.5rem !important;
    color: var(--text) !important;
    pointer-events: none !important;
    z-index: 99999 !important;
}
header[data-testid="stHeader"] [data-testid="stToolbar"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    background: transparent !important;
    pointer-events: none !important;
}
header[data-testid="stHeader"] [data-testid="stDecoration"] {
    display: none !important;
}
header[data-testid="stHeader"] [data-testid="stStatusWidget"] {
    display: none !important;
}
#MainMenu {
    visibility: hidden !important;
    display: none !important;
}
footer {
    visibility: hidden !important;
    display: none !important;
}
*[data-testid="stDecoration"] {
    display: none !important;
}
*[data-testid="stStatusWidget"] {
    display: none !important;
}
*[data-testid="stToolbarActions"],
*[data-testid="stToolbarActionButton"],
button[data-testid="stDeployButton"] {
    display: none !important;
}

/* Hide default native multipage navigation link list */
*[data-testid="stSidebarNav"],
nav[data-testid="stSidebarNav"],
ul[data-testid="stSidebarNavItems"] {
    display: none !important;
}

/* Ensure the sidebar toggle / collapsed control is ALWAYS visible, prominent, and styled */
button[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: inline-flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    position: fixed !important;
    top: 14px !important;
    left: 14px !important;
    z-index: 999999 !important;
    background-color: #FFFFFF !important;
    border: 1.5px solid #CBD5E1 !important;
    border-radius: 8px !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15) !important;
    padding: 6px 12px !important;
    cursor: pointer !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 6px !important;
    transition: all 0.15s ease-in-out !important;
}

button[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"]:hover {
    background-color: var(--brand-weak) !important;
    border-color: var(--brand) !important;
    box-shadow: 0 4px 14px rgba(79, 70, 229, 0.25) !important;
}

button[data-testid="stExpandSidebarButton"] svg,
[data-testid="stExpandSidebarButton"] svg {
    color: var(--brand) !important;
    fill: var(--brand) !important;
}

button[data-testid="stExpandSidebarButton"]::after,
[data-testid="stExpandSidebarButton"]::after {
    content: "Open Menu" !important;
    font-family: var(--font-sans) !important;
    font-size: 0.8125rem !important;
    font-weight: 600 !important;
    color: var(--brand) !important;
    margin-left: 4px !important;
    white-space: nowrap !important;
}

button[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapseButton"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    cursor: pointer !important;
    color: var(--brand) !important;
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    padding: 4px !important;
}

/* 5. Custom Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
    box-shadow: var(--shadow-sm);
    padding-top: 1rem;
    z-index: 100 !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1rem;
    padding-left: 1.25rem;
    padding-right: 1.25rem;
}

/* 6. Button Refinement */
.stButton > button {
    font-family: var(--font-sans) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    border-radius: var(--radius-input) !important;
    padding: 0.5rem 1rem !important;
    transition: all 0.15s ease-in-out !important;
    border: 1px solid var(--border) !important;
    background-color: var(--surface) !important;
    color: var(--text) !important;
    box-shadow: var(--shadow-sm) !important;
}

.stButton > button:hover {
    border-color: var(--border-hover) !important;
    background-color: #F8FAFC !important;
    color: var(--text) !important;
    box-shadow: 0 2px 4px rgba(16, 24, 40, 0.08) !important;
}

.stButton > button[kind="primary"] {
    background-color: var(--brand) !important;
    color: #FFFFFF !important;
    border-color: var(--brand) !important;
    box-shadow: 0 1px 3px rgba(79, 70, 229, 0.25) !important;
}

.stButton > button[kind="primary"]:hover {
    background-color: var(--brand-hover) !important;
    border-color: var(--brand-hover) !important;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.35) !important;
}

/* 7. Inputs, Selects, and Tabs */
div[data-baseweb="input"] {
    border-radius: var(--radius-input) !important;
    border-color: var(--border) !important;
    background-color: var(--surface) !important;
    font-family: var(--font-sans) !important;
}

div[data-baseweb="select"] {
    border-radius: var(--radius-input) !important;
    border-color: var(--border) !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: transparent;
    border-bottom: 1px solid var(--border);
    padding-bottom: 4px;
}

.stTabs [data-baseweb="tab"] {
    font-family: var(--font-sans);
    font-weight: 500;
    font-size: 0.875rem;
    color: var(--muted);
    border-radius: var(--radius-input);
    padding: 0.4rem 0.9rem;
    border: none;
    background-color: transparent;
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: var(--brand) !important;
    background-color: var(--brand-weak) !important;
    font-weight: 600;
}

/* 8. Modern Dataframe Table Style */
div[data-testid="stDataFrame"] {
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-card) !important;
    overflow: hidden !important;
    box-shadow: var(--shadow-sm) !important;
    background-color: var(--surface) !important;
}

/* 9. Metric Cards Refinement */
div[data-testid="stMetric"] {
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-card);
    padding: 1rem 1.25rem;
    box-shadow: var(--shadow-sm);
}

div[data-testid="stMetricLabel"] {
    font-size: 0.8125rem !important;
    font-weight: 500 !important;
    color: var(--muted) !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

div[data-testid="stMetricValue"] {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: var(--text) !important;
}

/* 10. Monospace Elements */
code, pre, .font-mono, .code-pill {
    font-family: var(--font-mono) !important;
}

/* Responsive Side-by-Side Preservation for 1280x720 and 1366x768 */
[data-testid="column"] {
    min-width: 0 !important;
}
div[data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
}

/* Custom Scrollbar */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: #CBD5E1;
    border-radius: 999px;
}
::-webkit-scrollbar-thumb:hover {
    background: #94A3B8;
}
</style>
"""


def apply_theme():
    """Inject global CSS rules to ensure crisp, chrome-free Linear/Stripe styling."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
