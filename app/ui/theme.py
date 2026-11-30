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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* 2. Design Tokens */
:root {
    --bg: #F8FAFC;
    --bg-subtle: #F1F5F9;
    --surface: #FFFFFF;
    --border: #E2E8F0;
    --border-subtle: #EEF2F6;
    --border-hover: #CBD5E1;
    --text: #0F172A;
    --text-secondary: #334155;
    --muted: #64748B;
    --brand: #4F46E5;
    --brand-hover: #4338CA;
    --brand-weak: #EEF2FF;
    --brand-border: #C7D2FE;
    --accent: #0D9488;
    --accent-weak: #F0FDFA;
    --ok: #059669;
    --ok-weak: #ECFDF5;
    --warn: #D97706;
    --warn-weak: #FFFBEB;
    --bad: #DC2626;
    --bad-weak: #FEF2F2;
    --info: #2563EB;
    --info-weak: #EFF6FF;
    --radius-card: 12px;
    --radius-input: 8px;
    --radius-chip: 999px;
    --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
    --shadow-md: 0 8px 24px rgba(15, 23, 42, 0.06), 0 2px 6px rgba(15, 23, 42, 0.04);
    --shadow-hero: 0 16px 40px -12px rgba(30, 27, 75, 0.28), 0 4px 12px rgba(15, 23, 42, 0.08);
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

/* 3. Global Typography & Background */
html, body, [class*="css"] {
    font-family: var(--font-sans);
    color: var(--text);
    background-color: var(--bg);
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
}

/* Base App Container */
.stApp {
    background-color: var(--bg);
    background-image: radial-gradient(circle at 100% 0%, rgba(79, 70, 229, 0.035) 0%, transparent 40%),
                      radial-gradient(circle at 0% 100%, rgba(13, 148, 136, 0.03) 0%, transparent 40%);
}

.main .block-container,
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    max-width: 1320px !important;
    padding-top: 0.75rem !important;
    padding-bottom: 3rem !important;
    padding-left: 1.75rem !important;
    padding-right: 1.75rem !important;
}

/* Remove vertical flex gap caused by invisible <style> injection containers */
div[data-testid="stElementContainer"]:has(> div > div > style),
div[data-testid="stElementContainer"]:has(style) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
    height: 0 !important;
}

/* 4. Streamlit Chrome Clean-up: Zero-height header, remove Deploy/Menu, KEEP sidebar expand toggle */
header[data-testid="stHeader"],
.stAppHeader {
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    right: 0 !important;
    height: 0 !important;
    min-height: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    overflow: visible !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: var(--text) !important;
    pointer-events: none !important;
    z-index: 99999 !important;
}
header[data-testid="stHeader"] [data-testid="stToolbar"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    height: 0 !important;
    padding: 0 !important;
    background: transparent !important;
    pointer-events: none !important;
}
header[data-testid="stHeader"] [data-testid="stDecoration"],
header[data-testid="stHeader"] [data-testid="stStatusWidget"],
#MainMenu,
[data-testid="stMainMenu"],
footer,
*[data-testid="stDecoration"],
*[data-testid="stStatusWidget"],
*[data-testid="stToolbarActions"],
*[data-testid="stToolbarActionButton"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
button[data-testid="stDeployButton"] {
    display: none !important;
    visibility: hidden !important;
}

/* Hide default native multipage navigation link list */
*[data-testid="stSidebarNav"],
nav[data-testid="stSidebarNav"],
ul[data-testid="stSidebarNavItems"] {
    display: none !important;
}

/* Sleek, refined sidebar expand button (only shown when sidebar is collapsed) */
button[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    display: inline-flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    position: fixed !important;
    top: 12px !important;
    left: 14px !important;
    z-index: 999999 !important;
    background-color: rgba(255, 255, 255, 0.92) !important;
    backdrop-filter: blur(8px) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    box-shadow: var(--shadow-sm) !important;
    padding: 5px 10px !important;
    cursor: pointer !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 4px !important;
    transition: all 0.16s ease !important;
}

button[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"]:hover {
    background-color: var(--surface) !important;
    border-color: var(--brand-border) !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.14) !important;
}

button[data-testid="stExpandSidebarButton"] svg,
[data-testid="stExpandSidebarButton"] svg {
    color: var(--brand) !important;
    fill: var(--brand) !important;
    width: 16px !important;
    height: 16px !important;
}

button[data-testid="stExpandSidebarButton"]::after,
[data-testid="stExpandSidebarButton"]::after {
    content: "Sidebar" !important;
    font-family: var(--font-sans) !important;
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    color: var(--text-secondary) !important;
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
    color: var(--muted) !important;
    background-color: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 6px !important;
    padding: 4px !important;
    transition: all 0.15s ease !important;
}

button[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stSidebarCollapseButton"]:hover {
    color: var(--text) !important;
    background-color: var(--bg-subtle) !important;
    border-color: var(--border) !important;
}

/* 5. Custom Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
    box-shadow: 1px 0 0 rgba(15, 23, 42, 0.02);
    padding-top: 0 !important;
    z-index: 100 !important;
}

div[data-testid="stSidebarHeader"] {
    position: absolute !important;
    top: 10px !important;
    right: 10px !important;
    height: auto !important;
    min-height: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    z-index: 20 !important;
    background: transparent !important;
}

div[data-testid="stSidebarUserContent"] {
    padding-top: 0.75rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 0.75rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}

/* Interactive Navigation & Card Hover Polish */
a.ciq-nav-item,
a.ciq-nav-item:visited {
    text-decoration: none !important;
    transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease !important;
}
a.ciq-nav-item:hover {
    background-color: #F1F5F9 !important;
    color: var(--text) !important;
    text-decoration: none !important;
}
a.ciq-nav-item-active:hover {
    background-color: var(--brand-weak) !important;
    color: var(--brand) !important;
}

a.ciq-top-pill,
a.ciq-top-pill:visited {
    text-decoration: none !important;
    transition: all 0.15s ease !important;
}
a.ciq-top-pill:hover {
    background-color: #F8FAFC !important;
    border-color: var(--border-hover) !important;
    color: var(--text) !important;
    text-decoration: none !important;
}
a.ciq-top-pill-active:hover {
    background-color: var(--brand-hover) !important;
    border-color: var(--brand-hover) !important;
    color: #FFFFFF !important;
}

.ciq-card {
    transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease !important;
}
.ciq-card:hover {
    border-color: var(--border-hover) !important;
    box-shadow: var(--shadow-md) !important;
}

.ciq-stage-link:hover .ciq-stage-circle {
    transform: translateY(-2px);
    box-shadow: 0 4px 10px rgba(79, 70, 229, 0.22);
}

/* 6. Button Refinement */
.stButton > button {
    font-family: var(--font-sans) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    border-radius: var(--radius-input) !important;
    padding: 0.55rem 1.05rem !important;
    transition: all 0.16s ease !important;
    border: 1px solid var(--border) !important;
    background-color: var(--surface) !important;
    color: var(--text) !important;
    box-shadow: var(--shadow-xs) !important;
    letter-spacing: -0.005em !important;
}

.stButton > button:hover {
    border-color: var(--border-hover) !important;
    background-color: #F8FAFC !important;
    color: var(--text) !important;
    box-shadow: var(--shadow-sm) !important;
    transform: translateY(-0.5px);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(180deg, #5249F0 0%, #4F46E5 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid #4338CA !important;
    box-shadow: 0 1px 2px rgba(79, 70, 229, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(180deg, #473EE6 0%, #4338CA 100%) !important;
    border-color: #3730A3 !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
    transform: translateY(-0.5px);
}

/* 7. Inputs, Selects, Expanders, and Tabs */
div[data-baseweb="input"] {
    border-radius: var(--radius-input) !important;
    border-color: var(--border) !important;
    background-color: var(--surface) !important;
    font-family: var(--font-sans) !important;
    box-shadow: var(--shadow-xs) !important;
}

div[data-baseweb="select"] {
    border-radius: var(--radius-input) !important;
    border-color: var(--border) !important;
}

div[data-testid="stExpander"] {
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-card) !important;
    box-shadow: var(--shadow-xs) !important;
    overflow: hidden !important;
}

div[data-testid="stExpander"] summary {
    font-family: var(--font-sans) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    color: var(--text-secondary) !important;
    padding: 0.75rem 1rem !important;
}

div[data-testid="stExpander"] summary:hover {
    color: var(--text) !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background-color: transparent;
    border-bottom: 1px solid var(--border);
    padding-bottom: 6px;
}

.stTabs [data-baseweb="tab"] {
    font-family: var(--font-sans);
    font-weight: 500;
    font-size: 0.8125rem;
    color: var(--muted);
    border-radius: var(--radius-input);
    padding: 0.45rem 0.85rem;
    border: 1px solid transparent;
    background-color: transparent;
    transition: all 0.15s ease;
}

.stTabs [data-baseweb="tab"]:hover {
    color: var(--text);
    background-color: var(--bg-subtle);
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: var(--brand) !important;
    background-color: var(--brand-weak) !important;
    border-color: var(--brand-border) !important;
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
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    color: var(--muted) !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

div[data-testid="stMetricValue"] {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: var(--text) !important;
    font-variant-numeric: tabular-nums !important;
}

/* 10. Monospace & Inline Code Elements */
code, pre, .font-mono, .code-pill {
    font-family: var(--font-mono) !important;
}

code {
    background-color: #F1F5F9 !important;
    color: #334155 !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 5px !important;
    padding: 0.1em 0.38em !important;
    font-size: 0.85em !important;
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
