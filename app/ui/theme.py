"""Global design system, CSS injection, tokens, motion choreography, and chrome-hiding for CatalogIQ.

Adheres strictly to docs/03_DESIGN_SYSTEM.md:
  - Linear/Stripe style calm, high-density analyst UI
  - Inter for typography, JetBrains Mono for identifiers/GTINs/scores
  - Custom tokens for colors, radii, shadows, and spacing
  - Smooth cross-page transitions, staggered entrance choreography, and tactile micro-interactions
  - Complete elimination of default Streamlit chrome
"""

import streamlit as st

GLOBAL_CSS = """
<style>
/* 1. Google Fonts: Inter & JetBrains Mono */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* 1b. Native Cross-Document View Transitions (smooth cross-fade on hard links too) */
@view-transition {
    navigation: auto;
}

::view-transition-old(ciq-main) {
    animation: 180ms cubic-bezier(0.22, 1, 0.36, 1) both ciqViewOut;
}
::view-transition-new(ciq-main) {
    animation: 260ms cubic-bezier(0.22, 1, 0.36, 1) both ciqViewIn;
}
::view-transition-old(ciq-sidebar),
::view-transition-new(ciq-sidebar) {
    animation: none;
}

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
    --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
    --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
    --shadow-md: 0 10px 26px -4px rgba(15, 23, 42, 0.08), 0 4px 10px -2px rgba(15, 23, 42, 0.04);
    --shadow-hero: 0 18px 44px -14px rgba(30, 27, 75, 0.32), 0 4px 14px rgba(15, 23, 42, 0.08);
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

/* 2b. Motion Keyframes */
@keyframes ciqViewOut {
    from { opacity: 1; transform: translateY(0); }
    to   { opacity: 0; transform: translateY(-6px); }
}

@keyframes ciqViewIn {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
}

@keyframes ciqFadeSlideUp {
    0%   { opacity: 0; transform: translateY(12px); }
    100% { opacity: 1; transform: translateY(0); }
}

@keyframes ciqScaleReveal {
    0%   { opacity: 0; transform: translateY(8px) scale(0.985); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes ciqTabEnter {
    0%   { opacity: 0; transform: translateY(6px); }
    100% { opacity: 1; transform: translateY(0); }
}

@keyframes ciqPopIn {
    0%   { opacity: 0; transform: scale(0.92); }
    70%  { opacity: 1; transform: scale(1.02); }
    100% { opacity: 1; transform: scale(1); }
}

@keyframes ciqBarGrow {
    0%   { transform: scaleX(0); opacity: 0.4; }
    100% { transform: scaleX(1); opacity: 1; }
}

@keyframes ciqFloatOrbA {
    0%, 100% { transform: translate(0px, 0px) scale(1); }
    50%      { transform: translate(-22px, 16px) scale(1.1); }
}

@keyframes ciqFloatOrbB {
    0%, 100% { transform: translate(0px, 0px) scale(1); }
    50%      { transform: translate(20px, -14px) scale(1.12); }
}

@keyframes ciqPulseDot {
    0%   { box-shadow: 0 0 0 0 rgba(5, 150, 105, 0.45); }
    70%  { box-shadow: 0 0 0 6px rgba(5, 150, 105, 0); }
    100% { box-shadow: 0 0 0 0 rgba(5, 150, 105, 0); }
}

@keyframes ciqStepPulse {
    0%   { box-shadow: 0 0 0 0 rgba(79, 70, 229, 0.38); }
    70%  { box-shadow: 0 0 0 8px rgba(79, 70, 229, 0); }
    100% { box-shadow: 0 0 0 0 rgba(79, 70, 229, 0); }
}

@keyframes ciqShimmerSweep {
    0%   { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}

@keyframes ciqArrowNudge {
    0%, 100% { transform: translateX(0px); opacity: 0.65; }
    50%      { transform: translateX(3px); opacity: 1; }
}

@keyframes ciqVetoPulse {
    0%, 100% { border-color: #FECACA; }
    50%      { border-color: #F87171; }
}

@keyframes ciqGradientText {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes ciqBeamFlow {
    0%   { stroke-dashoffset: 64; }
    100% { stroke-dashoffset: 0; }
}

@keyframes ciqFloatCardA {
    0%, 100% { transform: translateY(0px); }
    50%      { transform: translateY(-3px); }
}

@keyframes ciqFloatCardB {
    0%, 100% { transform: translateY(0px); }
    50%      { transform: translateY(-3px); }
}

@keyframes ciqNodeGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(99, 102, 241, 0.45), 0 4px 16px rgba(79, 70, 229, 0.35); }
    50%      { box-shadow: 0 0 0 8px rgba(99, 102, 241, 0), 0 6px 22px rgba(20, 184, 166, 0.35); }
}

@keyframes ciqRailSpark {
    0%   { left: 8%; opacity: 0; }
    12%  { opacity: 1; }
    88%  { opacity: 1; }
    100% { left: 88%; opacity: 0; }
}

/* 3. Global Typography & Background */
html, body, [class*="css"] {
    font-family: var(--font-sans);
    color: var(--text);
    background-color: var(--bg);
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    scroll-behavior: smooth;
}

/* Base App Container */
.stApp {
    background-color: var(--bg);
    background-image: radial-gradient(circle at 100% 0%, rgba(79, 70, 229, 0.04) 0%, transparent 42%),
                      radial-gradient(circle at 0% 100%, rgba(13, 148, 136, 0.035) 0%, transparent 42%);
}

.main .block-container,
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    max-width: 1320px !important;
    padding-top: 0.75rem !important;
    padding-bottom: 3rem !important;
    padding-left: 1.75rem !important;
    padding-right: 1.75rem !important;
    view-transition-name: ciq-main;
}

/* Smooth page-content entrance on every SPA route switch */
div[data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] > div[data-testid="stElementContainer"],
div[data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] > div[data-testid="stLayoutWrapper"] {
    animation: ciqFadeSlideUp 0.38s var(--ease-spring) both;
}

/* Keep the top navbar completely steady (no bounce) when switching pages */
div[data-testid="stMainBlockContainer"] .st-key-ciq_top_navbar {
    animation: none !important;
}

/* Staggered left-to-right column cascade for KPI strips & feature cards */
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(1) {
    animation: ciqScaleReveal 0.42s var(--ease-spring) 0.03s both;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) {
    animation: ciqScaleReveal 0.42s var(--ease-spring) 0.08s both;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(3) {
    animation: ciqScaleReveal 0.42s var(--ease-spring) 0.13s both;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(4) {
    animation: ciqScaleReveal 0.42s var(--ease-spring) 0.18s both;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(5) {
    animation: ciqScaleReveal 0.42s var(--ease-spring) 0.23s both;
}

/* Smooth reveal for charts & dataframes */
div[data-testid="stPlotlyChart"],
div[data-testid="stDataFrame"] {
    animation: ciqScaleReveal 0.46s var(--ease-spring) 0.1s both;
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
    transition: all 0.2s var(--ease-spring) !important;
}

button[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"]:hover {
    background-color: var(--surface) !important;
    border-color: var(--brand-border) !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.16) !important;
    transform: translateY(-1px);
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
    transition: all 0.18s var(--ease-spring) !important;
}

button[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stSidebarCollapseButton"]:hover {
    color: var(--text) !important;
    background-color: var(--bg-subtle) !important;
    border-color: var(--border) !important;
    transform: scale(1.06);
}

/* 5. Custom Sidebar Styling */
section[data-testid="stSidebar"] {
    background-color: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
    box-shadow: 1px 0 0 rgba(15, 23, 42, 0.02);
    padding-top: 0 !important;
    z-index: 100 !important;
    view-transition-name: ciq-sidebar;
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

/* 5b. Native SPA st.page_link Styling — Sidebar */
section[data-testid="stSidebar"] div[data-testid="stPageLink"] {
    margin: 0 !important;
}

section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    padding: 7px 11px !important;
    margin: 1px 0 !important;
    border-radius: 8px !important;
    border-left: 2.5px solid transparent !important;
    color: var(--text-secondary) !important;
    font-size: 0.825rem !important;
    font-weight: 500 !important;
    background-color: transparent !important;
    transition: background-color 0.18s var(--ease-spring),
                color 0.18s var(--ease-spring),
                transform 0.18s var(--ease-spring),
                border-color 0.18s var(--ease-spring) !important;
}

section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background-color: var(--bg-subtle) !important;
    color: var(--text) !important;
    transform: translateX(3px);
}

section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span[data-testid="stIconMaterial"] {
    color: var(--muted) !important;
    font-size: 1.05rem !important;
    transition: color 0.18s var(--ease-spring), transform 0.18s var(--ease-spring) !important;
}

section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover span[data-testid="stIconMaterial"] {
    color: var(--brand) !important;
    transform: scale(1.06);
}

/* Active Sidebar SPA Link (Streamlit bolds the active page label) */
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:has(strong),
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background-color: var(--brand-weak) !important;
    border-left: 2.5px solid var(--brand) !important;
    color: var(--brand) !important;
    font-weight: 600 !important;
}

section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:has(strong) p,
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:has(strong) strong,
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:has(strong) span[data-testid="stIconMaterial"] {
    color: var(--brand) !important;
    font-weight: 600 !important;
}

/* 5c. Native SPA Top Navigation Bar (.st-key-ciq_top_navbar) */
.st-key-ciq_top_navbar {
    background-color: rgba(255, 255, 255, 0.92) !important;
    backdrop-filter: blur(12px) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-card) !important;
    padding: 6px 10px !important;
    margin-bottom: 0.75rem !important;
    box-shadow: var(--shadow-sm) !important;
    overflow-x: auto !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"] {
    padding: 4px 9px !important;
    margin: 0 !important;
    border-radius: 7px !important;
    border: 1px solid transparent !important;
    font-size: 0.775rem !important;
    font-weight: 500 !important;
    color: var(--text-secondary) !important;
    background-color: transparent !important;
    transition: all 0.18s var(--ease-spring) !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"] p {
    font-size: 0.775rem !important;
    line-height: 1.35 !important;
    white-space: nowrap !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"] span[data-testid="stIconMaterial"] {
    font-size: 0.95rem !important;
    color: var(--muted) !important;
    transition: color 0.18s var(--ease-spring) !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:hover {
    background-color: var(--bg-subtle) !important;
    border-color: var(--border) !important;
    color: var(--text) !important;
    transform: translateY(-1px);
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:hover span[data-testid="stIconMaterial"] {
    color: var(--brand) !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:has(strong),
.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(180deg, #5249F0 0%, #4F46E5 100%) !important;
    border-color: #4338CA !important;
    color: #FFFFFF !important;
    box-shadow: 0 2px 8px rgba(79, 70, 229, 0.26) !important;
}

.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:has(strong) p,
.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:has(strong) strong,
.st-key-ciq_top_navbar [data-testid="stPageLink-NavLink"]:has(strong) span[data-testid="stIconMaterial"] {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

/* Fallback HTML Nav & Card Hover Polish */
a.ciq-nav-item,
a.ciq-nav-item:visited {
    text-decoration: none !important;
    transition: all 0.18s var(--ease-spring) !important;
}
a.ciq-nav-item:hover {
    background-color: #F1F5F9 !important;
    color: var(--text) !important;
    transform: translateX(3px);
}
a.ciq-top-pill,
a.ciq-top-pill:visited {
    text-decoration: none !important;
    transition: all 0.18s var(--ease-spring) !important;
}
a.ciq-top-pill:hover {
    background-color: #F8FAFC !important;
    border-color: var(--border-hover) !important;
    color: var(--text) !important;
    transform: translateY(-1px);
}

/* 5d. Cards, Badges, Bars, Orbs, Pulses & Micro-Interactions */
.ciq-card {
    transition: border-color 0.22s var(--ease-spring),
                box-shadow 0.22s var(--ease-spring),
                transform 0.22s var(--ease-spring) !important;
}
.ciq-card:hover {
    border-color: var(--brand-border) !important;
    box-shadow: var(--shadow-md) !important;
    transform: translateY(-3px);
}
.ciq-card .ciq-icon-badge {
    transition: transform 0.24s var(--ease-spring), box-shadow 0.24s var(--ease-spring) !important;
}
.ciq-card:hover .ciq-icon-badge {
    transform: scale(1.09) rotate(-3deg);
    box-shadow: 0 4px 10px rgba(79, 70, 229, 0.14);
}

/* Bordered Streamlit containers subtle interactive polish */
div[data-testid="stVerticalBlockBorderWrapper"] {
    transition: border-color 0.2s var(--ease-spring), box-shadow 0.2s var(--ease-spring) !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: var(--border-hover) !important;
}

/* Ambient floating aurora orbs inside dark Hero / Pipeline headers */
.ciq-orb-a {
    animation: ciqFloatOrbA 14s ease-in-out infinite;
    will-change: transform;
}
.ciq-orb-b {
    animation: ciqFloatOrbB 18s ease-in-out infinite;
    will-change: transform;
}

/* Live emerald status pulse dot */
.ciq-pulse-dot {
    animation: ciqPulseDot 2.4s ease-out infinite;
}

/* Active pipeline stage circle halo + hover lift */
.ciq-stage-active {
    animation: ciqStepPulse 2.6s ease-out infinite;
}
.ciq-stage-link:hover .ciq-stage-circle {
    transform: translateY(-3px) scale(1.08);
    box-shadow: 0 6px 14px rgba(79, 70, 229, 0.26);
}

/* Animated weighted rule breakdown bars */
.ciq-rule-fill {
    transform-origin: left center;
    animation: ciqBarGrow 0.65s var(--ease-spring) both;
}

/* Animated gradient shimmer on sidebar progress fill */
.ciq-progress-fill {
    background: linear-gradient(90deg, #4F46E5 0%, #0D9488 50%, #4F46E5 100%) !important;
    background-size: 200% 100% !important;
    animation: ciqShimmerSweep 3.6s linear infinite;
    transition: width 0.5s var(--ease-spring) !important;
}

/* Crisp pop-in for chips, badges & veto alerts */
.ciq-pop {
    animation: ciqPopIn 0.34s var(--ease-spring) both;
}
.ciq-veto-banner {
    animation: ciqPopIn 0.36s var(--ease-spring) both, ciqVetoPulse 2.8s ease-in-out infinite;
}

/* Pipeline flowchart nodes & animated arrows (Architecture page) */
.ciq-pipe-node {
    transition: transform 0.2s var(--ease-spring), background-color 0.2s ease, border-color 0.2s ease !important;
}
.ciq-pipe-node:hover {
    transform: translateY(-2px);
    background-color: rgba(255, 255, 255, 0.18) !important;
    border-color: rgba(199, 210, 254, 0.4) !important;
}
.ciq-pipe-arrow {
    display: inline-block;
    animation: ciqArrowNudge 2.2s ease-in-out infinite;
}

/* Before/after comparison table row hover */
tr.ciq-table-row {
    transition: background-color 0.15s ease;
}
tr.ciq-table-row:hover {
    background-color: #F8FAFC;
}

/* 5e. Landing Page Hero Visual Stage, SVG Beams & Bento Cards */
.ciq-hero-stage {
    position: relative;
    overflow: hidden;
    background: linear-gradient(135deg, #090D1F 0%, #151740 48%, #252275 100%);
    border: 1px solid rgba(165, 180, 252, 0.16);
    border-radius: 18px;
    padding: 2.3rem 2.5rem;
    color: #FFFFFF;
    margin-bottom: 1.35rem;
    box-shadow: 0 24px 56px -16px rgba(15, 23, 42, 0.38),
                0 6px 18px rgba(15, 23, 42, 0.12),
                inset 0 1px 0 rgba(255, 255, 255, 0.12);
}

.ciq-hero-grid-bg {
    position: absolute;
    inset: 0;
    background-image: radial-gradient(rgba(199, 210, 254, 0.14) 1px, transparent 1px);
    background-size: 22px 22px;
    mask-image: radial-gradient(ellipse 80% 80% at 65% 40%, #000 35%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 80% 80% at 65% 40%, #000 35%, transparent 100%);
    pointer-events: none;
}

.ciq-hero-rim {
    position: absolute;
    top: 0;
    left: 12%;
    right: 12%;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(165, 180, 252, 0.65), rgba(94, 234, 212, 0.55), transparent);
    pointer-events: none;
}

.ciq-hero-layout {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: 1.12fr 0.98fr;
    gap: 2.25rem;
    align-items: center;
}

.ciq-hero-accent-text {
    background: linear-gradient(95deg, #FFFFFF 0%, #C7D2FE 35%, #5EEAD4 70%, #E0E7FF 100%);
    background-size: 220% auto;
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    animation: ciqGradientText 7s ease-in-out infinite;
}

.ciq-hero-stat {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.11);
    backdrop-filter: blur(8px);
    border-radius: 10px;
    padding: 8px 13px;
    transition: transform 0.2s var(--ease-spring), background-color 0.2s ease, border-color 0.2s ease;
}
.ciq-hero-stat:hover {
    transform: translateY(-2px);
    background: rgba(255, 255, 255, 0.1);
    border-color: rgba(165, 180, 252, 0.35);
}

.ciq-glass-source {
    background: rgba(15, 23, 42, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(12px);
    border-radius: 11px;
    padding: 10px 12px;
    transition: transform 0.22s var(--ease-spring), border-color 0.22s ease, box-shadow 0.22s ease;
}
.ciq-glass-source:hover {
    border-color: rgba(165, 180, 252, 0.42);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);
}
.ciq-float-a {
    animation: ciqFloatCardA 5.5s ease-in-out infinite;
}
.ciq-float-b {
    animation: ciqFloatCardB 5.5s ease-in-out 0.9s infinite;
}

.ciq-beam-path {
    stroke-dasharray: 7 9;
    animation: ciqBeamFlow 1.8s linear infinite;
}

.ciq-match-node {
    background: linear-gradient(135deg, #4F46E5 0%, #0D9488 100%);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 999px;
    padding: 4px 13px;
    font-size: 0.7rem;
    font-weight: 700;
    font-family: var(--font-mono);
    color: #FFFFFF;
    letter-spacing: 0.02em;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    animation: ciqNodeGlow 3s ease-in-out infinite;
}

.ciq-gold-record {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, rgba(15, 23, 42, 0.74) 45%, rgba(79, 70, 229, 0.2) 100%);
    border: 1px solid rgba(52, 211, 153, 0.36);
    backdrop-filter: blur(14px);
    border-radius: 12px;
    padding: 12px 14px;
    box-shadow: 0 12px 28px -6px rgba(0, 0, 0, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    transition: transform 0.22s var(--ease-spring), border-color 0.22s ease;
}
.ciq-gold-record:hover {
    transform: translateY(-2px);
    border-color: rgba(110, 231, 183, 0.6);
}

/* Travelling light spark on pipeline timeline */
.ciq-rail-spark {
    position: absolute;
    top: 13.5px;
    width: 48px;
    height: 3.5px;
    border-radius: 999px;
    background: linear-gradient(90deg, transparent, #4F46E5, #14B8A6, transparent);
    animation: ciqRailSpark 3.8s ease-in-out infinite;
    z-index: 1;
    pointer-events: none;
}

/* Architectural Bento Feature Cards */
.ciq-bento-card {
    position: relative;
    overflow: hidden;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1.4rem 1.5rem;
    height: 100%;
    box-shadow: var(--shadow-sm);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: transform 0.24s var(--ease-spring),
                box-shadow 0.24s var(--ease-spring),
                border-color 0.24s var(--ease-spring) !important;
}
.ciq-bento-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2.5px;
    background: var(--bento-accent, linear-gradient(90deg, #4F46E5, #14B8A6));
    transform: scaleX(0);
    transform-origin: left;
    transition: transform 0.28s var(--ease-spring);
}
.ciq-bento-card:hover {
    transform: translateY(-4px);
    border-color: var(--brand-border);
    box-shadow: var(--shadow-md);
}
.ciq-bento-card:hover::before {
    transform: scaleX(1);
}
.ciq-bento-card:hover .ciq-icon-badge {
    transform: scale(1.1) rotate(-3deg);
    box-shadow: 0 5px 12px rgba(79, 70, 229, 0.16);
}

/* Quick-Launch Workspace Bento Links */
.st-key-ciq_quick_launch [data-testid="stPageLink-NavLink"] {
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 11px !important;
    padding: 11px 14px !important;
    box-shadow: var(--shadow-xs) !important;
    transition: all 0.2s var(--ease-spring) !important;
}
.st-key-ciq_quick_launch [data-testid="stPageLink-NavLink"]:hover {
    border-color: var(--brand-border) !important;
    background-color: var(--brand-weak) !important;
    box-shadow: var(--shadow-sm) !important;
    transform: translateY(-2px);
}
.st-key-ciq_quick_launch [data-testid="stPageLink-NavLink"] p {
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    color: var(--text) !important;
}
.st-key-ciq_quick_launch [data-testid="stPageLink-NavLink"] span[data-testid="stIconMaterial"] {
    color: var(--brand) !important;
    font-size: 1.15rem !important;
}

@media (max-width: 1120px) {
    .ciq-hero-layout {
        grid-template-columns: 1fr;
        gap: 1.5rem;
    }
}

/* 6. Button Refinement & Tactile Press */
.stButton > button,
.stDownloadButton > button {
    font-family: var(--font-sans) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    border-radius: var(--radius-input) !important;
    padding: 0.55rem 1.05rem !important;
    transition: transform 0.18s var(--ease-spring),
                box-shadow 0.18s var(--ease-spring),
                background-color 0.18s ease,
                border-color 0.18s ease !important;
    border: 1px solid var(--border) !important;
    background-color: var(--surface) !important;
    color: var(--text) !important;
    box-shadow: var(--shadow-xs) !important;
    letter-spacing: -0.005em !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: var(--border-hover) !important;
    background-color: #F8FAFC !important;
    color: var(--text) !important;
    box-shadow: var(--shadow-sm) !important;
    transform: translateY(-1.5px);
}

.stButton > button:active,
.stDownloadButton > button:active {
    transform: translateY(0px) scale(0.982) !important;
    box-shadow: var(--shadow-xs) !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(180deg, #5249F0 0%, #4F46E5 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid #4338CA !important;
    box-shadow: 0 2px 4px rgba(79, 70, 229, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(180deg, #473EE6 0%, #4338CA 100%) !important;
    border-color: #3730A3 !important;
    box-shadow: 0 6px 16px rgba(79, 70, 229, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.2) !important;
    transform: translateY(-1.5px);
}

/* 7. Inputs, Selects, Expanders, and Tabs */
div[data-baseweb="input"] {
    border-radius: var(--radius-input) !important;
    border-color: var(--border) !important;
    background-color: var(--surface) !important;
    font-family: var(--font-sans) !important;
    box-shadow: var(--shadow-xs) !important;
    transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
}
div[data-baseweb="input"]:focus-within {
    border-color: var(--brand) !important;
    box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.14) !important;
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
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
}

div[data-testid="stExpander"]:hover {
    border-color: var(--border-hover) !important;
    box-shadow: var(--shadow-sm) !important;
}

div[data-testid="stExpander"] details[open] > div {
    animation: ciqTabEnter 0.26s var(--ease-spring) both;
}

div[data-testid="stExpander"] summary {
    font-family: var(--font-sans) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    color: var(--text-secondary) !important;
    padding: 0.75rem 1rem !important;
    transition: color 0.15s ease, background-color 0.15s ease !important;
}

div[data-testid="stExpander"] summary:hover {
    color: var(--text) !important;
    background-color: #F8FAFC !important;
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
    transition: all 0.18s var(--ease-spring);
}

.stTabs [data-baseweb="tab"]:hover {
    color: var(--text);
    background-color: var(--bg-subtle);
    transform: translateY(-1px);
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: var(--brand) !important;
    background-color: var(--brand-weak) !important;
    border-color: var(--brand-border) !important;
    font-weight: 600;
}

.stTabs [role="tabpanel"] {
    animation: ciqTabEnter 0.28s var(--ease-spring) both;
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

/* =====================================================================
   11. Flagship Landing Page & Native CSS Scroll-Driven Animation Engine
   ===================================================================== */

/* Bind scroll timeline on Streamlit's primary scrolling container */
section[data-testid="stMain"] {
    scroll-timeline-name: --ciq-main-scroll;
    scroll-timeline-axis: block;
}

/* Scroll Progress Laser Bar pinned to very top of viewport */
.ciq-scroll-progress {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, #4F46E5 0%, #818CF8 48%, #14B8A6 100%);
    transform-origin: left center;
    transform: scaleX(0);
    z-index: 999999;
    pointer-events: none;
    box-shadow: 0 0 14px rgba(79, 70, 229, 0.65);
}

@keyframes ciqScrollProgress {
    from { transform: scaleX(0); }
    to   { transform: scaleX(1); }
}

@keyframes ciqSrUp {
    from { opacity: 0; transform: translateY(38px) scale(0.985); filter: blur(4px); }
    to   { opacity: 1; transform: translateY(0) scale(1); filter: blur(0px); }
}

@keyframes ciqSrLeft {
    from { opacity: 0; transform: translateX(-42px); filter: blur(3px); }
    to   { opacity: 1; transform: translateX(0); filter: blur(0px); }
}

@keyframes ciqSrRight {
    from { opacity: 0; transform: translateX(42px); filter: blur(3px); }
    to   { opacity: 1; transform: translateX(0); filter: blur(0px); }
}

@keyframes ciqSrScale {
    from { opacity: 0; transform: scale(0.90) translateY(24px); }
    to   { opacity: 1; transform: scale(1) translateY(0); }
}

@keyframes ciqSrTilt3D {
    from {
        opacity: 0.72;
        transform: perspective(1200px) rotateX(11deg) scale(0.94) translateY(28px);
    }
    to {
        opacity: 1;
        transform: perspective(1200px) rotateX(0deg) scale(1) translateY(0px);
    }
}

@keyframes ciqSrBarGrow {
    from { transform: scaleX(0); }
    to   { transform: scaleX(1); }
}

@keyframes ciqMarqueeScroll {
    0%   { transform: translateX(0); }
    100% { transform: translateX(-50%); }
}

@keyframes ciqHeroReveal {
    0%   { opacity: 0; transform: translateY(22px); filter: blur(6px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0px); }
}

@keyframes ciqOrbDriftSlow {
    0%, 100% { transform: translate(0px, 0px) scale(1); }
    33%      { transform: translate(35px, -25px) scale(1.1); }
    66%      { transform: translate(-25px, 20px) scale(0.95); }
}

/* Activate GPU scroll-driven animations natively on Chrome 115+ / modern engines */
@supports (animation-timeline: view()) {
    .ciq-scroll-progress {
        animation: ciqScrollProgress linear both;
        animation-timeline: scroll(nearest block);
    }
    .ciq-sr-up {
        animation: ciqSrUp linear both;
        animation-timeline: view(block);
        animation-range: entry 0% cover 28%;
    }
    .ciq-sr-left {
        animation: ciqSrLeft linear both;
        animation-timeline: view(block);
        animation-range: entry 0% cover 30%;
    }
    .ciq-sr-right {
        animation: ciqSrRight linear both;
        animation-timeline: view(block);
        animation-range: entry 0% cover 30%;
    }
    .ciq-sr-scale {
        animation: ciqSrScale linear both;
        animation-timeline: view(block);
        animation-range: entry 0% cover 28%;
    }
    .ciq-sr-tilt3d {
        animation: ciqSrTilt3D linear both;
        animation-timeline: view(block);
        animation-range: entry 0% cover 40%;
        will-change: transform, opacity;
    }
    .ciq-sr-bar {
        transform-origin: left center;
        animation: ciqSrBarGrow linear both;
        animation-timeline: view(block);
        animation-range: entry 5% cover 36%;
    }
}

/* Landing Page Cinematic Hero Canvas */
.ciq-lp-hero {
    position: relative;
    overflow: hidden;
    background: radial-gradient(ellipse 90% 70% at 50% -10%, rgba(79, 70, 229, 0.36) 0%, transparent 60%),
                radial-gradient(ellipse 65% 55% at 85% 95%, rgba(20, 184, 166, 0.22) 0%, transparent 60%),
                linear-gradient(160deg, #060917 0%, #0E1230 50%, #17174A 100%);
    border: 1px solid rgba(165, 180, 252, 0.16);
    border-radius: 22px;
    padding: 4rem 3rem 3.5rem 3rem;
    color: #FFFFFF;
    text-align: center;
    margin-bottom: 1.5rem;
    box-shadow: 0 32px 72px -20px rgba(9, 13, 31, 0.45),
                inset 0 1px 0 rgba(255, 255, 255, 0.14);
}

.ciq-lp-perspective-grid {
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(to right, rgba(165, 180, 252, 0.07) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(165, 180, 252, 0.07) 1px, transparent 1px);
    background-size: 46px 46px;
    mask-image: radial-gradient(ellipse 75% 70% at 50% 45%, #000 20%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 75% 70% at 50% 45%, #000 20%, transparent 100%);
    pointer-events: none;
}

.ciq-lp-hero-title {
    font-size: clamp(2.55rem, 4.5vw, 3.85rem);
    font-weight: 800;
    letter-spacing: -0.042em;
    line-height: 1.06;
    margin: 0 auto 1.15rem auto;
    max-width: 860px;
    color: #FFFFFF;
    animation: ciqHeroReveal 0.72s var(--ease-spring) 0.05s both;
}

.ciq-lp-hero-sub {
    font-size: 1.1rem;
    color: #CBD5E1;
    max-width: 670px;
    margin: 0 auto 2rem auto;
    line-height: 1.65;
    animation: ciqHeroReveal 0.75s var(--ease-spring) 0.16s both;
}

.ciq-lp-hero-metrics {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 14px;
    margin-top: 1.75rem;
    animation: ciqHeroReveal 0.78s var(--ease-spring) 0.28s both;
}

/* Infinite Kinetic Noise-to-Clarity Marquee */
.ciq-marquee-wrap {
    position: relative;
    overflow: hidden;
    padding: 10px 0;
    margin: 0.75rem 0 2.25rem 0;
    mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent);
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent);
}
.ciq-marquee-track {
    display: flex;
    gap: 14px;
    width: max-content;
    animation: ciqMarqueeScroll 34s linear infinite;
}
.ciq-marquee-wrap:hover .ciq-marquee-track {
    animation-play-state: paused;
}
.ciq-marquee-chip {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 7px 14px;
    font-size: 0.78rem;
    box-shadow: var(--shadow-xs);
    white-space: nowrap;
    transition: border-color 0.2s ease, transform 0.2s var(--ease-spring);
}
.ciq-marquee-chip:hover {
    border-color: var(--brand-border);
    transform: translateY(-2px);
}

/* 3D Scroll-Tilting Product Window Mockup */
.ciq-lp-window {
    background: linear-gradient(160deg, #0B1024 0%, #13183A 55%, #1D1E52 100%);
    border: 1px solid rgba(165, 180, 252, 0.22);
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 30px 70px -18px rgba(15, 23, 42, 0.42),
                0 0 0 1px rgba(255, 255, 255, 0.06) inset;
    margin-bottom: 2.5rem;
}
.ciq-lp-window-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 11px 18px;
    background: rgba(255, 255, 255, 0.04);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

/* Section Eyebrow & Headings */
.ciq-lp-section-header {
    text-align: center;
    max-width: 720px;
    margin: 2.75rem auto 1.85rem auto;
}
.ciq-lp-section-kicker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--brand);
    background: var(--brand-weak);
    border: 1px solid var(--brand-border);
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 0.85rem;
}
.ciq-lp-section-title {
    font-size: clamp(1.7rem, 2.7vw, 2.3rem);
    font-weight: 800;
    letter-spacing: -0.032em;
    line-height: 1.15;
    color: var(--text);
    margin: 0 0 0.65rem 0;
}
.ciq-lp-section-sub {
    font-size: 0.98rem;
    color: var(--muted);
    line-height: 1.6;
    margin: 0;
}

/* Numbered Scroll-Journey Cards (01..04) */
.ciq-lp-step-card {
    position: relative;
    overflow: hidden;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.65rem 1.7rem;
    height: 100%;
    box-shadow: var(--shadow-sm);
    transition: transform 0.25s var(--ease-spring), border-color 0.25s ease, box-shadow 0.25s ease;
}
.ciq-lp-step-card:hover {
    transform: translateY(-5px);
    border-color: var(--brand-border);
    box-shadow: var(--shadow-md);
}
.ciq-lp-step-watermark {
    position: absolute;
    top: 8px;
    right: 16px;
    font-size: 3.4rem;
    font-weight: 800;
    letter-spacing: -0.04em;
    color: rgba(79, 70, 229, 0.06);
    font-family: var(--font-mono);
    line-height: 1;
    pointer-events: none;
    user-select: none;
}

/* Benchmark Metric Cards with Scroll-Driven Bars */
.ciq-lp-bench-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.5rem 1.55rem;
    height: 100%;
    box-shadow: var(--shadow-sm);
    transition: transform 0.24s var(--ease-spring), border-color 0.24s ease, box-shadow 0.24s ease;
}
.ciq-lp-bench-card:hover {
    transform: translateY(-4px);
    border-color: var(--brand-border);
    box-shadow: var(--shadow-md);
}
.ciq-lp-bench-num {
    font-size: 2.35rem;
    font-weight: 800;
    letter-spacing: -0.04em;
    font-variant-numeric: tabular-nums;
    background: linear-gradient(135deg, #0F172A 0%, #4F46E5 65%, #0D9488 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    line-height: 1.1;
    margin-bottom: 6px;
}

/* Final Dark Aurora CTA Banner */
.ciq-lp-cta {
    position: relative;
    overflow: hidden;
    background: radial-gradient(ellipse 75% 80% at 20% 0%, rgba(99, 102, 241, 0.35) 0%, transparent 65%),
                radial-gradient(ellipse 60% 80% at 85% 100%, rgba(20, 184, 166, 0.25) 0%, transparent 65%),
                linear-gradient(135deg, #090D1F 0%, #17174A 100%);
    border: 1px solid rgba(165, 180, 252, 0.18);
    border-radius: 20px;
    padding: 3rem 2.5rem 2.4rem 2.5rem;
    text-align: center;
    color: #FFFFFF;
    margin-top: 2.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 24px 60px -18px rgba(15, 23, 42, 0.42);
}

/* Accessibility: Respect Reduced Motion */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        animation-timeline: auto !important;
    }
}
</style>
"""


def apply_theme():
    """Inject global CSS rules to ensure crisp, chrome-free Linear/Stripe styling."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
