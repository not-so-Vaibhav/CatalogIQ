"""Reusable UI components for CatalogIQ adhering to docs/03_DESIGN_SYSTEM.md.

Implements:
  - page_header, kpi_card, confidence_chip
  - rule_bar (transparency hero), listing_card, diff_text
  - reason_list, empty_state, skeleton, stage_timeline, top_navbar
  - before_after_table, and custom sidebar stepper with live progress
"""

import html
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

from app.ui.icons import brand_logo_svg, icon_badge, svg_icon
from catalogiq.store import get_all_decisions

# Map legacy emoji inputs (if passed by callers) to crisp Lucide SVG icon names
_LEGACY_EMOJI_MAP: Dict[str, Tuple[str, str]] = {
    "📦": ("package", "brand"),
    "🏪": ("store", "accent"),
    "👥": ("users", "brand"),
    "📉": ("trending_down", "ok"),
    "📈": ("trending_up", "ok"),
    "🏷️": ("tag", "brand"),
    "⚠️": ("alert_triangle", "warn"),
    "⚖️": ("scale", "brand"),
    "⚙️": ("sliders", "brand"),
    "📝": ("file_text", "brand"),
    "🔍": ("search", "brand"),
    "🟢": ("check_circle", "ok"),
    "🟡": ("alert_triangle", "warn"),
    "🔴": ("shield_alert", "bad"),
    "✓": ("check_circle", "ok"),
    "💰": ("indian_rupee", "ok"),
    "🧪": ("flask", "brand"),
    "🎯": ("target", "brand"),
    "📡": ("activity", "accent"),
    "⚡": ("bolt", "brand"),
    "💡": ("lightbulb", "brand"),
}


def _resolve_icon(icon: Optional[str], default_tone: str = "brand") -> Tuple[Optional[str], str]:
    """Resolve an icon name (or legacy emoji) to (svg_icon_name, tone)."""
    if not icon:
        return None, default_tone
    if icon in _LEGACY_EMOJI_MAP:
        return _LEGACY_EMOJI_MAP[icon]
    return icon, default_tone


# =====================================================================
# 1. Page Header & Layout Elements
# =====================================================================


def page_header(title: str, subtitle: str, badge: Optional[str] = None):
    """Render standardized top-of-page header."""
    badge_html = (
        f'<span style="background-color: var(--brand-weak); color: var(--brand); '
        f"border: 1px solid var(--brand-border); font-size: 0.72rem; font-weight: 600; "
        f'padding: 3px 10px; border-radius: var(--radius-chip); margin-left: 10px; '
        f'letter-spacing: 0.01em; vertical-align: middle;">{html.escape(badge)}</span>'
        if badge
        else ""
    )
    st.markdown(
        f"""
        <div style="margin-bottom: 1.5rem; padding-bottom: 1rem; border-bottom: 1px solid var(--border);">
            <h1 style="font-size: 1.65rem; font-weight: 700; letter-spacing: -0.025em; color: var(--text); margin: 0; display: inline-flex; align-items: center; flex-wrap: wrap; gap: 4px;">
                {html.escape(title)} {badge_html}
            </h1>
            <p style="font-size: 0.92rem; color: var(--muted); margin: 5px 0 0 0; line-height: 1.5;">
                {html.escape(subtitle)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # Automatically render the interactive guided tour banner if active
    render_guided_tour()


def render_guided_tour():
    """Render the 5-minute interactive product walkthrough banner if active."""
    if not st.session_state.get("guided_tour_active", False):
        return

    step = st.session_state.get("guided_tour_step", 1)

    tour_steps = [
        (
            1,
            "1. The Multi-Seller Challenge",
            "pages/0_Dashboard.py",
            "Multi-seller marketplace listings arrive with conflicting titles, broken units, corrupted barcodes, and inconsistent categories. Duplicate products fragment gross sales reporting.",
            "Demonstrate how messy feeds create duplicate entities across 10 competing sellers.",
        ),
        (
            2,
            "2. Raw Feed Health & Anomaly Rates",
            "pages/1_Data.py",
            "Our data profiler empirically quantifies 98.7% title noise, 24.4% missing/corrupt barcodes, and multi-seller listing distributions.",
            "Highlight the exact breakdown of data defects CatalogIQ was engineered to resolve.",
        ),
        (
            3,
            "3. Deterministic Standardization",
            "pages/2_Standardize.py",
            "Our pure Python engine folds Unicode (NFKD), verifies GS1 Mod-10 barcodes, repairs Excel scientific notation, and parses fractional units (1/2 kg = 500.0 g).",
            "Inspect the before/after diffs where 98.7% of titles and 59.3% of barcodes are standardized.",
        ),
        (
            4,
            "4. Multi-Blocker & Hard-Negative Defense",
            "pages/3_Groups.py",
            "A 4-pass blocker reduces 2.84M comparisons to 6,140 candidates (>99.7% reduction). Crucially, rule vetoes and chain guards isolate hard-negative product variants (e.g. 500g vs 1kg).",
            "Verify that different sizes, colours, and models of the same brand are never falsely merged.",
        ),
        (
            5,
            "5. Human Confirmation Workbench",
            "pages/4_Review.py",
            "The analyst inspects side-by-side listing cards with amber diffs, per-rule score bars, and reasons. Merging generates an immutable golden record with full field-level provenance in SQLite.",
            "Show the transparent evidence bars and demonstrate approving a group with 100% reversible undo.",
        ),
        (
            6,
            "6. Realized Business Impact",
            "pages/5_Impact.py",
            "Deduplication consolidates multi-seller gross sales volume, drops duplicate fragmentation sharply, and restores top-selling products to their rightful sales ranks on the bump chart.",
            "Demonstrate the commercial value: fragmented sales are unified under canonical products.",
        ),
        (
            7,
            "7. Hybrid Typo-Tolerant Search",
            "pages/6_Search.py",
            "A hybrid TF-IDF + RapidFuzz engine instantly matches misspelled queries (e.g. 'tat salt') to canonical items with consolidated seller badges and expandable merchant feeds.",
            "Type a deliberate typo and show how the unified product is retrieved in under 50ms.",
        ),
    ]

    if step < 1 or step > len(tour_steps):
        step = 1

    curr_info = tour_steps[step - 1]
    _, step_title, _, talking_point, exam_tip = curr_info

    compass_svg = svg_icon("compass", size=14, color="#FFFFFF", stroke_width=2.0)
    mic_svg = svg_icon("mic", size=14, color="#C7D2FE", stroke_width=1.9)
    tip_svg = svg_icon("lightbulb", size=14, color="#6EE7B7", stroke_width=1.9)

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 55%, #312E81 100%); color: #FFF; border-radius: 10px; padding: 14px 20px; margin-bottom: 10px; border: 1px solid rgba(255,255,255,0.08);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; flex-wrap: wrap; gap: 8px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="background-color: rgba(79, 70, 229, 0.85); border: 1px solid rgba(199, 210, 254, 0.3); color: #FFF; font-size: 0.6875rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; display: inline-flex; align-items: center; gap: 5px; letter-spacing: 0.04em;">
                            {compass_svg} WALKTHROUGH • STEP {step} OF 7
                        </span>
                        <span style="font-size: 0.9375rem; font-weight: 700; letter-spacing: -0.01em;">{html.escape(step_title)}</span>
                    </div>
                    <span style="font-size: 0.72rem; color: #A5B4FC; font-weight: 500;">Interactive Product Tour</span>
                </div>
                <div style="font-size: 0.8125rem; color: #E2E8F0; line-height: 1.5; margin-bottom: 6px; display: flex; align-items: flex-start; gap: 8px;">
                    <span style="margin-top: 2px;">{mic_svg}</span>
                    <span><b>Overview:</b> "{html.escape(talking_point)}"</span>
                </div>
                <div style="font-size: 0.775rem; color: #6EE7B7; display: flex; align-items: flex-start; gap: 8px;">
                    <span style="margin-top: 1px;">{tip_svg}</span>
                    <span><b>Key Highlight:</b> {html.escape(exam_tip)}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b_col1, b_col2, b_col3, b_col4 = st.columns([1, 1, 1.2, 1.2])
        with b_col1:
            if step > 1:
                if st.button(
                    "Previous Step",
                    icon=":material/arrow_back:",
                    width="stretch",
                    key=f"tour_prev_{step}",
                ):
                    st.session_state["guided_tour_step"] = step - 1
                    target_page = tour_steps[step - 2][2]
                    st.switch_page(target_page)
        with b_col2:
            if step < 7:
                if st.button(
                    "Next Step",
                    icon=":material/arrow_forward:",
                    type="primary",
                    width="stretch",
                    key=f"tour_next_{step}",
                ):
                    st.session_state["guided_tour_step"] = step + 1
                    target_page = tour_steps[step][2]
                    st.switch_page(target_page)
            else:
                if st.button(
                    "Finish Tour",
                    icon=":material/check_circle:",
                    type="primary",
                    width="stretch",
                    key="tour_finish",
                ):
                    st.session_state["guided_tour_active"] = False
                    st.toast("Product Walkthrough completed.", icon=":material/check_circle:")
                    st.rerun()
        with b_col4:
            if st.button(
                "Exit Tour",
                icon=":material/close:",
                width="stretch",
                key="tour_exit",
            ):
                st.session_state["guided_tour_active"] = False
                st.rerun()


# =====================================================================
# 2. KPI Metric Card
# =====================================================================


def kpi_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_direction: str = "up",  # "up", "down", "neutral"
    help_text: Optional[str] = None,
    icon: Optional[str] = None,
    tone: Optional[str] = None,
):
    """Render clean Linear/Stripe style KPI card with crisp SVG badge."""
    if delta_direction == "up":
        delta_bg, delta_color = "var(--ok-weak)", "var(--ok)"
        delta_arrow = "↑"
    elif delta_direction == "down":
        delta_bg, delta_color = "var(--bad-weak)", "var(--bad)"
        delta_arrow = "↓"
    else:
        delta_bg, delta_color = "var(--bg-subtle)", "var(--muted)"
        delta_arrow = "•"

    delta_html = (
        f'<span style="background-color: {delta_bg}; color: {delta_color}; font-size: 0.7rem; '
        f'font-weight: 600; padding: 2px 7px; border-radius: var(--radius-chip); margin-left: 8px; '
        f'white-space: nowrap;">{delta_arrow} {html.escape(delta)}</span>'
        if delta
        else ""
    )

    icon_name, resolved_tone = _resolve_icon(icon, default_tone=tone or "brand")
    if tone:
        resolved_tone = tone
    icon_html = (
        icon_badge(icon_name, tone=resolved_tone, box_size=30, icon_size=15)
        if icon_name
        else ""
    )
    help_attr = f'title="{html.escape(help_text)}"' if help_text else ""

    st.markdown(
        f"""
        <div class="ciq-card" style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.15rem 1.25rem; box-shadow: var(--shadow-sm); min-height: 112px; display: flex; flex-direction: column; justify-content: space-between;" {help_attr}>
            <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px;">
                <span style="font-size: 0.72rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.055em; line-height: 1.25;">
                    {html.escape(label)}
                </span>
                {icon_html}
            </div>
            <div style="font-size: 1.65rem; font-weight: 700; letter-spacing: -0.025em; color: var(--text); display: flex; align-items: center; flex-wrap: wrap; font-variant-numeric: tabular-nums;">
                <span>{html.escape(value)}</span>{delta_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =====================================================================
# 3. Confidence Chip
# =====================================================================


def confidence_chip(score_or_band: Any, show_pct: bool = True) -> str:
    """Return HTML string for High/Medium/Low confidence chip and render directly via st.html."""
    if isinstance(score_or_band, (int, float)):
        score = float(score_or_band)
        if score >= 0.85:
            band = "High"
            color = "var(--ok)"
            bg = "var(--ok-weak)"
            border = "#A7F3D0"
        elif score >= 0.65:
            band = "Medium"
            color = "var(--warn)"
            bg = "var(--warn-weak)"
            border = "#FDE68A"
        else:
            band = "Low"
            color = "var(--bad)"
            bg = "var(--bad-weak)"
            border = "#FECACA"
        label = f"{band} ({score:.0%})" if show_pct else band
    else:
        band = str(score_or_band)
        if band.lower() == "high":
            color = "var(--ok)"
            bg = "var(--ok-weak)"
            border = "#A7F3D0"
        elif band.lower() == "medium":
            color = "var(--warn)"
            bg = "var(--warn-weak)"
            border = "#FDE68A"
        else:
            color = "var(--bad)"
            bg = "var(--bad-weak)"
            border = "#FECACA"
        label = band

    dot = f'<span style="width: 6px; height: 6px; border-radius: 50%; background-color: {color}; display: inline-block;"></span>'
    chip_html = (
        f'<span class="ciq-pop" style="background-color: {bg}; color: {color}; border: 1px solid {border}; '
        f"font-size: 0.72rem; font-weight: 600; padding: 3px 10px; border-radius: var(--radius-chip); "
        f'display: inline-flex; align-items: center; gap: 6px; letter-spacing: 0.01em;">'
        f"{dot}{html.escape(label)}</span>"
    )
    st.html(chip_html)
    return chip_html


# =====================================================================
# 4. Rule Breakdown Bar (The Transparency Hero)
# =====================================================================


def rule_bar(
    rule_scores: Dict[str, Optional[float]],
    rule_weights: Optional[Dict[str, float]] = None,
    contributions: Optional[Dict[str, float]] = None,
):
    """Render horizontal stacked or detailed progress bars showing transparent rule breakdown."""
    default_weights = {
        "name_sim": 0.30,
        "tfidf_cos": 0.15,
        "brand": 0.15,
        "quantity": 0.15,
        "model_token": 0.10,
        "price_prox": 0.10,
        "category": 0.05,
    }
    weights = rule_weights or default_weights

    rule_labels = {
        "name_sim": "Title String Similarity (Token Sort)",
        "tfidf_cos": "TF-IDF Vector Cosine Similarity",
        "brand": "Brand Exact / Alias Agreement",
        "quantity": "Pack & Unit Quantity Equivalence",
        "model_token": "Alphanumeric Model Token Overlap",
        "price_prox": "Price Ratio Proximity",
        "category": "Taxonomy Category Agreement",
    }

    rows_html = []
    for row_idx, (r_key, r_name) in enumerate(rule_labels.items()):
        score = rule_scores.get(r_key)
        w = weights.get(r_key, 0.0)
        c = (
            contributions.get(r_key)
            if contributions
            else ((score * w) if score is not None else 0.0)
        )

        if score is None:
            score_text = "N/A (Excluded)"
            pct = 0.0
            bar_color = "var(--border)"
            contrib_text = "+0.00"
        else:
            pct = max(0.0, min(100.0, score * 100.0))
            score_text = f"{score:.2f}"
            contrib_text = f"+{c:.3f}"
            bar_color = (
                "var(--brand)" if pct >= 80 else ("var(--accent)" if pct >= 50 else "var(--muted)")
            )

        delay_s = 0.05 * row_idx
        rows_html.append(
            f'<div style="margin-bottom: 10px;">'
            f'<div style="display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 4px;">'
            f'<span style="font-weight: 500; color: var(--text);">{r_name} <span style="color: var(--muted); font-size: 0.7rem;">(w={w:.2f})</span></span>'
            f'<span style="font-family: var(--font-mono); color: var(--muted); font-variant-numeric: tabular-nums;">Score: <b style="color: var(--text);">{score_text}</b> &middot; Contrib: <b style="color: var(--brand);">{contrib_text}</b></span>'
            f"</div>"
            f'<div style="background-color: #F1F5F9; border-radius: 999px; height: 6px; overflow: hidden; width: 100%;">'
            f'<div class="ciq-rule-fill" style="background-color: {bar_color}; width: {pct}%; height: 100%; border-radius: 999px; animation-delay: {delay_s:.2f}s;"></div>'
            f"</div>"
            f"</div>"
        )

    header_icon = svg_icon("sliders", size=14, color="var(--brand)", stroke_width=2.0)
    full_bar_html = (
        f'<div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.3rem; margin: 0.75rem 0; box-shadow: var(--shadow-xs);">'
        f'<div style="font-size: 0.8125rem; font-weight: 600; color: var(--text); margin-bottom: 0.85rem; display: flex; align-items: center; gap: 7px;">'
        f"{header_icon}<span>Weighted Rule Agreement Breakdown</span>"
        f"</div>"
        f"{''.join(rows_html)}"
        f"</div>"
    )
    st.html(full_bar_html)


# =====================================================================
# 5. Listing Card with Field Diff Highlighting
# =====================================================================


def listing_card(
    listing: Dict[str, Any],
    highlight_diff: Optional[Dict[str, bool]] = None,
    is_canonical: bool = False,
    badge_label: Optional[str] = None,
):
    """Render a clean product listing card with amber highlight on differing attributes."""
    lid = listing.get("listing_id", "")
    title = listing.get("title_clean") or listing.get("title", "")

    def _clean_val(v: Any, fallback: str = "—") -> str:
        if v is None or pd.isna(v):
            return fallback
        s = str(v).strip()
        if s.lower() in ("", "nan", "none", "null", "<na>"):
            return fallback
        return s

    raw_brand = listing.get("brand_std")
    if (
        raw_brand is None
        or pd.isna(raw_brand)
        or str(raw_brand).strip().lower() in ("", "nan", "none")
    ):
        raw_brand = listing.get("brand")
    brand = _clean_val(raw_brand, "Unknown")

    raw_cat = listing.get("category_std")
    if raw_cat is None or pd.isna(raw_cat) or str(raw_cat).strip().lower() in ("", "nan", "none"):
        raw_cat = listing.get("category")
    category = _clean_val(raw_cat, "Uncategorised")

    raw_seller = listing.get("seller_name") or listing.get("seller_id")
    seller = _clean_val(raw_seller, "Direct Seller")

    raw_gtin = listing.get("gtin_std")
    if (
        raw_gtin is None
        or pd.isna(raw_gtin)
        or str(raw_gtin).strip().lower() in ("", "nan", "none")
    ):
        raw_gtin = listing.get("gtin")
    gtin_str = _clean_val(raw_gtin, "—")
    if gtin_str.endswith(".0"):
        gtin_str = gtin_str[:-2]

    qty_val = listing.get("qty_value")
    qty_unit = listing.get("qty_unit")
    if (
        qty_val is not None
        and pd.notna(qty_val)
        and str(qty_val).strip().lower() not in ("", "nan", "none")
    ):
        q_v = int(qty_val) if isinstance(qty_val, float) and qty_val.is_integer() else qty_val
        q_u = (
            ""
            if (qty_unit is None or pd.isna(qty_unit) or str(qty_unit).lower() in ("nan", "none"))
            else str(qty_unit)
        )
        qty_str = f"{q_v} {q_u}".strip()
    else:
        qty_str = "—"

    price = listing.get("price_inr")
    price_str = (
        f"₹{price:,.2f}"
        if (
            price is not None
            and pd.notna(price)
            and not (isinstance(price, str) and price.lower() == "nan")
        )
        else "—"
    )

    sales = listing.get("units_sold_30d", 0)
    sales_num = int(sales) if (sales is not None and pd.notna(sales)) else 0

    diff_map = highlight_diff or {}

    def field_style(name: str) -> str:
        if diff_map.get(name):
            return "background-color: var(--warn-weak); color: #92400E; padding: 1px 5px; border-radius: 4px; font-weight: 500; border: 1px solid #FDE68A;"
        return "color: var(--text);"

    badge_html = ""
    if badge_label:
        clean_lbl = badge_label.replace("★ ", "").strip()
        award_svg = svg_icon("award", size=12, color="#FFFFFF", stroke_width=2.0)
        badge_html = (
            f'<span style="background-color: var(--brand); color: #FFF; font-size: 0.6875rem; '
            f'font-weight: 600; padding: 2px 9px; border-radius: var(--radius-chip); display: inline-flex; '
            f'align-items: center; gap: 4px;">{award_svg}{html.escape(clean_lbl)}</span>'
        )
    elif is_canonical:
        award_svg = svg_icon("award", size=12, color="var(--ok)", stroke_width=2.0)
        badge_html = (
            f'<span style="background-color: var(--ok-weak); color: var(--ok); border: 1px solid #A7F3D0; '
            f'font-size: 0.6875rem; font-weight: 600; padding: 2px 9px; border-radius: var(--radius-chip); '
            f'display: inline-flex; align-items: center; gap: 4px;">{award_svg}Canonical</span>'
        )

    card_html = (
        f'<div style="padding-top: 4px;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">'
        f'<span style="font-family: var(--font-mono); font-size: 0.75rem; color: var(--muted);">{html.escape(str(lid))}</span>'
        f"{badge_html}"
        f"</div>"
        f'<div style="font-size: 0.9375rem; font-weight: 600; line-height: 1.4; margin-bottom: 10px; {field_style("title")}">'
        f"{html.escape(title)}"
        f"</div>"
        f'<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 7px; font-size: 0.8125rem; border-top: 1px solid var(--border); padding-top: 10px;">'
        f'<div><span style="color: var(--muted);">Brand:</span> <span style="{field_style("brand")}">{html.escape(str(brand))}</span></div>'
        f'<div><span style="color: var(--muted);">Qty:</span> <span style="{field_style("quantity")}">{html.escape(qty_str)}</span></div>'
        f'<div><span style="color: var(--muted);">Price:</span> <span style="font-variant-numeric: tabular-nums; {field_style("price")}"><b>{price_str}</b></span></div>'
        f'<div><span style="color: var(--muted);">Sales (30d):</span> <b style="font-variant-numeric: tabular-nums;">{sales_num:,} units</b></div>'
        f'<div style="grid-column: span 2;"><span style="color: var(--muted);">Category:</span> <span style="{field_style("category")}">{html.escape(str(category))}</span></div>'
        f'<div style="grid-column: span 2;"><span style="color: var(--muted);">GTIN:</span> <span class="font-mono" style="{field_style("gtin")}">{html.escape(str(gtin_str))}</span></div>'
        f'<div style="grid-column: span 2;"><span style="color: var(--muted);">Seller:</span> <span style="color: var(--text);">{html.escape(str(seller))}</span></div>'
        f"</div></div>"
    )
    st.html(card_html)


# =====================================================================
# 6. Diff Highlighting for Strings
# =====================================================================


def diff_text(a: str, b: str) -> str:
    """Return inline HTML with token-level diff highlighting between two strings."""
    tokens_a = set(a.lower().split())
    tokens_b = set(b.lower().split())

    words_a = a.split()
    words_b = b.split()

    out_a = []
    for w in words_a:
        clean = w.lower().strip(".,;:()[]{}\"'-")
        if clean not in tokens_b:
            out_a.append(
                f'<span style="background-color: var(--bad-weak); color: var(--bad); text-decoration: line-through; padding: 1px 4px; border-radius: 4px;">{html.escape(w)}</span>'
            )
        else:
            out_a.append(html.escape(w))

    out_b = []
    for w in words_b:
        clean = w.lower().strip(".,;:()[]{}\"'-")
        if clean not in tokens_a:
            out_b.append(
                f'<span style="background-color: var(--ok-weak); color: var(--ok); font-weight: 500; padding: 1px 4px; border-radius: 4px;">{html.escape(w)}</span>'
            )
        else:
            out_b.append(html.escape(w))

    return (
        f'<div style="font-size: 0.875rem; line-height: 1.55; margin: 4px 0;">'
        f'<div style="margin-bottom: 4px;"><span style="color: var(--muted); font-size: 0.75rem; font-weight: 500;">Listing 1:</span> {" ".join(out_a)}</div>'
        f'<div><span style="color: var(--muted); font-size: 0.75rem; font-weight: 500;">Listing 2:</span> {" ".join(out_b)}</div>'
        f"</div>"
    )


# =====================================================================
# 7. Reason List & Veto Banner
# =====================================================================


def reason_list(
    reasons_for: List[str],
    reasons_against: List[str],
    veto_reason: Optional[str] = None,
):
    """Render human-readable evidence reasons and veto alert."""
    if veto_reason:
        veto_svg = svg_icon("shield_alert", size=17, color="#991B1B", stroke_width=2.0)
        st.markdown(
            f"""
            <div class="ciq-veto-banner" style="background-color: var(--bad-weak); border: 1px solid #FECACA; border-radius: var(--radius-input); padding: 0.75rem 1rem; color: #991B1B; font-size: 0.8125rem; font-weight: 500; margin-bottom: 0.85rem; display: flex; align-items: center; gap: 10px;">
                {veto_svg}
                <div><b>VETO TRIGGERED:</b> {html.escape(veto_reason)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    ok_svg = svg_icon("check_circle", size=14, color="var(--ok)", stroke_width=2.0)
    bad_svg = svg_icon("x_circle", size=14, color="var(--bad)", stroke_width=2.0)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            f'<div style="font-size: 0.75rem; font-weight: 600; color: var(--ok); margin-bottom: 6px; display: flex; align-items: center; gap: 5px;">{ok_svg}<span>Supporting Evidence</span></div>',
            unsafe_allow_html=True,
        )
        if reasons_for:
            items = "".join(
                [f'<li style="margin-bottom: 3px;">{html.escape(r)}</li>' for r in reasons_for]
            )
            st.markdown(
                f'<ul style="font-size: 0.8125rem; color: var(--text); padding-left: 18px; margin: 0;">{items}</ul>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="font-size: 0.75rem; color: var(--muted); font-style: italic;">No strong positive matches</div>',
                unsafe_allow_html=True,
            )

    with col2:
        st.markdown(
            f'<div style="font-size: 0.75rem; font-weight: 600; color: var(--bad); margin-bottom: 6px; display: flex; align-items: center; gap: 5px;">{bad_svg}<span>Conflicting Evidence</span></div>',
            unsafe_allow_html=True,
        )
        if reasons_against:
            items = "".join(
                [f'<li style="margin-bottom: 3px;">{html.escape(r)}</li>' for r in reasons_against]
            )
            st.markdown(
                f'<ul style="font-size: 0.8125rem; color: var(--text); padding-left: 18px; margin: 0;">{items}</ul>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="font-size: 0.75rem; color: var(--muted); font-style: italic;">No conflicting signals detected</div>',
                unsafe_allow_html=True,
            )


# =====================================================================
# 8. Empty State & Skeleton Loader
# =====================================================================


def empty_state(icon: str, title: str, message: str, cta_label: Optional[str] = None):
    """Render a polished empty state view with crisp SVG badge."""
    icon_name, tone = _resolve_icon(icon, default_tone="brand")
    badge_html = icon_badge(icon_name or "layers", tone=tone, box_size=52, icon_size=24)

    st.markdown(
        f"""
        <div style="background-color: var(--surface); border: 1.5px dashed var(--border-hover); border-radius: var(--radius-card); padding: 3rem 2rem; text-align: center; margin: 1.5rem 0;">
            <div style="display: flex; justify-content: center; margin-bottom: 1rem;">{badge_html}</div>
            <div style="font-size: 1.0625rem; font-weight: 600; color: var(--text); margin-bottom: 0.35rem; letter-spacing: -0.01em;">{html.escape(title)}</div>
            <div style="font-size: 0.875rem; color: var(--muted); max-width: 480px; margin: 0 auto 1rem auto; line-height: 1.5;">{html.escape(message)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def skeleton(height: int = 120):
    """Render a shimmering placeholder skeleton during computation."""
    st.markdown(
        f"""
        <style>
        @keyframes shimmer {{
            0% {{ background-position: -468px 0; }}
            100% {{ background-position: 468px 0; }}
        }}
        .skeleton-shimmer {{
            background: linear-gradient(to right, #F1F5F9 8%, #E2E8F0 18%, #F1F5F9 33%);
            background-size: 800px 104px;
            animation: shimmer 1.2s linear infinite forwards;
            border-radius: var(--radius-card);
            height: {height}px;
            width: 100%;
            margin-bottom: 12px;
        }}
        </style>
        <div class="skeleton-shimmer"></div>
        """,
        unsafe_allow_html=True,
    )


# =====================================================================
# 9. Pipeline Stage Timeline & Persistent Top Navbar
# =====================================================================


def stage_timeline(active_step: int = 1):
    """Render a horizontal pipeline step indicator with direct clickable links."""
    steps = [
        ("1", "Data Ingest", "Load & Profile", "/Data"),
        ("2", "Standardize", "Units & GTIN", "/Standardize"),
        ("3", "Groups", "Block & Score", "/Groups"),
        ("4", "Review", "Human Confirm", "/Review"),
        ("5", "Impact", "Consolidate", "/Impact"),
    ]

    check_svg = svg_icon("check", size=14, color="#FFFFFF", stroke_width=2.5)
    items_html = []
    for num, name, sub, target in steps:
        step_idx = int(num)
        active_cls = ""
        if step_idx < active_step:
            circle_bg = "var(--ok)"
            circle_border = "var(--ok)"
            circle_text = check_svg
            circle_color = "#FFFFFF"
            title_color = "var(--text)"
        elif step_idx == active_step:
            circle_bg = "var(--brand)"
            circle_border = "var(--brand)"
            circle_text = num
            circle_color = "#FFFFFF"
            title_color = "var(--brand)"
            active_cls = " ciq-stage-active"
        else:
            circle_bg = "var(--surface)"
            circle_border = "var(--border-hover)"
            circle_text = num
            circle_color = "var(--muted)"
            title_color = "var(--muted)"

        items_html.append(
            f'<a class="ciq-stage-link" href="{target}" target="_self" style="flex: 1; display: flex; flex-direction: column; align-items: center; position: relative; text-decoration: none; cursor: pointer; z-index: 2;">'
            f'<div class="ciq-stage-circle{active_cls}" style="width: 30px; height: 30px; border-radius: 50%; background-color: {circle_bg}; border: 1.5px solid {circle_border}; color: {circle_color}; font-size: 0.78rem; font-weight: 700; display: flex; align-items: center; justify-content: center; margin-bottom: 7px; transition: all 0.2s var(--ease-spring);">{circle_text}</div>'
            f'<div style="font-size: 0.78rem; font-weight: 600; color: {title_color}; text-align: center; letter-spacing: -0.01em;">{name}</div>'
            f'<div style="font-size: 0.69rem; color: var(--muted); text-align: center; margin-top: 1px;">{sub}</div>'
            f"</a>"
        )

    timeline_html = (
        f'<div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.15rem 1.5rem; margin-bottom: 1.35rem; box-shadow: var(--shadow-sm); position: relative; overflow: hidden;">'
        f'<div style="position: relative; display: flex; align-items: flex-start; justify-content: space-between;">'
        f'<div style="position: absolute; top: 15px; left: 10%; right: 10%; height: 1.5px; background-color: var(--border); z-index: 1;"></div>'
        f'<div class="ciq-rail-spark"></div>'
        f"{''.join(items_html)}"
        f"</div></div>"
    )
    st.html(timeline_html)


def top_navbar(active_page: str = "Home"):
    """Render a persistent single-row SPA top navigation bar with zero-reload page transitions."""
    nav_items = [
        ("Home", "Home", "Home.py", ":material/home:", "home", "/"),
        ("Dashboard", "Dashboard", "pages/0_Dashboard.py", ":material/dashboard:", "layers", "/Dashboard"),
        ("Data", "Data", "pages/1_Data.py", ":material/database:", "database", "/Data"),
        ("Standardize", "Standardize", "pages/2_Standardize.py", ":material/tune:", "sliders", "/Standardize"),
        ("Groups", "Groups", "pages/3_Groups.py", ":material/layers:", "layers", "/Groups"),
        ("Review", "Review", "pages/4_Review.py", ":material/balance:", "scale", "/Review"),
        ("Impact", "Impact", "pages/5_Impact.py", ":material/trending_up:", "trending_up", "/Impact"),
        ("Search", "Search", "pages/6_Search.py", ":material/search:", "search", "/Search"),
        ("Rules Lab", "Rules Lab", "pages/7_Rules_Lab.py", ":material/science:", "flask", "/Rules_Lab"),
        ("How It Works", "Architecture", "pages/8_How_It_Works.py", ":material/menu_book:", "book_open", "/How_It_Works"),
    ]

    df_raw = st.session_state.get("df_raw")
    n_rows = len(df_raw) if df_raw is not None else 0
    status_text = f"{n_rows:,} rows" if n_rows > 0 else "Ready"

    try:
        with st.container(
            border=True,
            key="ciq_top_navbar",
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="small",
        ):
            with st.container(
                horizontal=True,
                vertical_alignment="center",
                gap="small",
                width="content",
            ):
                for _key, label, page_file, mat_icon, _svg_name, _href in nav_items:
                    st.page_link(page_file, label=label, icon=mat_icon, width="content")

            st.markdown(
                f'<div style="display: inline-flex; align-items: center; gap: 6px; background-color: var(--bg-subtle); border: 1px solid var(--border); padding: 3px 10px; border-radius: var(--radius-chip); font-size: 0.7rem; font-weight: 600; color: var(--text-secondary); font-family: var(--font-mono); white-space: nowrap;">'
                f'<span class="ciq-pulse-dot" style="width: 6px; height: 6px; border-radius: 50%; background-color: var(--ok); display: inline-block;"></span>'
                f"<span>{html.escape(status_text)}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
    except StreamlitPageNotFoundError:
        # Fallback for standalone single-page AppTest runs outside Home.py entrypoint
        links = []
        for key, label, _pf, _mi, icon_name, target in nav_items:
            is_active = key.lower() == active_page.lower()
            bg = "var(--brand)" if is_active else "transparent"
            color = "#FFFFFF" if is_active else "var(--text-secondary)"
            border = "var(--brand)" if is_active else "transparent"
            fw = "600" if is_active else "500"
            ic = svg_icon(icon_name, size=13, color="#FFFFFF" if is_active else "var(--muted)", stroke_width=2.0)
            links.append(
                f'<a class="ciq-top-pill" href="{target}" target="_self" style="display: inline-flex; align-items: center; gap: 5px; background-color: {bg}; color: {color}; '
                f'border: 1px solid {border}; font-size: 0.765rem; font-weight: {fw}; padding: 4px 8px; border-radius: 7px; white-space: nowrap; text-decoration: none;">'
                f"{ic}<span>{label}</span></a>"
            )
        st.markdown(
            f'<nav style="display: flex; align-items: center; justify-content: space-between; gap: 8px; background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 7px 12px; margin-bottom: 1rem;">'
            f'<div style="display: flex; align-items: center; gap: 4px;">{"".join(links)}</div>'
            f'<div style="font-size: 0.7rem; font-family: var(--font-mono); color: var(--text-secondary);">{html.escape(status_text)}</div>'
            f"</nav>",
            unsafe_allow_html=True,
        )


# =====================================================================
# 10. Side-by-Side Before/After Comparison Table
# =====================================================================


def before_after_table(
    df_raw: pd.DataFrame,
    df_std: pd.DataFrame,
    fields: List[Tuple[str, str, str]],  # (label, raw_col, std_col)
    limit: int = 10,
):
    """Render side-by-side raw vs standardized comparison table with changed cells tinted."""
    display_df = df_raw.head(limit)

    table_rows = []
    for idx, raw_row in display_df.iterrows():
        lid = raw_row.get("listing_id", f"L-{idx}")
        std_row = df_std.loc[idx] if idx in df_std.index else {}

        cols_html = [
            f'<td class="font-mono" style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.75rem; color: var(--muted);">{html.escape(str(lid))}</td>'
        ]

        for label, raw_col, std_col in fields:
            raw_v = str(raw_row.get(raw_col, "") or "")
            std_v = str(std_row.get(std_col, "") or "")

            changed = (raw_v.strip() != std_v.strip()) and (std_v.strip() != "")
            tint = (
                'style="background-color: var(--warn-weak); font-weight: 500; padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.8125rem; color: #92400E;"'
                if changed
                else 'style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.8125rem; color: var(--text);"'
            )

            raw_disp = raw_v.strip() or "—"
            std_disp = std_v.strip() or "—"

            cols_html.append(
                f'<td style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.8125rem; color: var(--muted); line-height: 1.45; white-space: normal; word-break: break-word;">{html.escape(raw_disp)}</td>'
            )
            cols_html.append(f"<td {tint}>{html.escape(std_disp)}</td>")

        table_rows.append(f'<tr class="ciq-table-row">{"".join(cols_html)}</tr>')

    header_cols = [
        '<th style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; text-align: left; color: var(--muted);">ID</th>'
    ]
    for label, _, _ in fields:
        header_cols.append(
            f'<th style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; text-align: left; color: var(--muted);">{html.escape(label)} (Raw)</th>'
        )
        header_cols.append(
            f'<th style="padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; text-align: left; color: var(--brand);">{html.escape(label)} (Clean)</th>'
        )

    table_html = (
        f'<div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); overflow-x: auto; box-shadow: var(--shadow-sm); margin: 1rem 0;">'
        f'<table style="width: 100%; border-collapse: collapse; font-family: var(--font-sans);">'
        f'<thead><tr style="background-color: #F8FAFC;">{"".join(header_cols)}</tr></thead>'
        f"<tbody>{''.join(table_rows)}</tbody>"
        f"</table></div>"
    )
    st.html(table_html)


# =====================================================================
# 11. Custom Sidebar Stepper Navigation with Live Progress
# =====================================================================


def render_sidebar(active_page: str = "Home"):
    """Render custom Linear/Stripe style sidebar with geometric brand logo, SVG stepper, and live progress."""
    with st.sidebar:
        # Wordmark (right-padded so floating sidebar collapse button sits cleanly beside it)
        st.markdown(
            f"""
            <div style="display: flex; align-items: center; justify-content: space-between; padding: 2px 34px 1rem 0; margin-bottom: 0.9rem; border-bottom: 1px solid var(--border);">
                <div style="display: flex; align-items: center; gap: 9px;">
                    {brand_logo_svg(28)}
                    <span style="font-size: 1.0625rem; font-weight: 700; color: var(--text); letter-spacing: -0.025em;">CatalogIQ</span>
                </div>
                <span style="background-color: var(--bg-subtle); color: var(--muted); border: 1px solid var(--border); font-family: var(--font-mono); font-size: 0.65rem; font-weight: 600; padding: 2px 7px; border-radius: var(--radius-chip);">v1.0</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Stepper Navigation
        st.markdown(
            '<div style="font-size: 0.675rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; padding-left: 6px;">Workspace</div>',
            unsafe_allow_html=True,
        )

        nav_items = [
            ("Home", "Home", "Home.py", ":material/home:", "home", "/"),
            ("Dashboard", "Dashboard", "pages/0_Dashboard.py", ":material/dashboard:", "layers", "/Dashboard"),
            ("Data", "1. Data Profile", "pages/1_Data.py", ":material/database:", "database", "/Data"),
            ("Standardize", "2. Standardize", "pages/2_Standardize.py", ":material/tune:", "sliders", "/Standardize"),
            ("Groups", "3. Duplicate Groups", "pages/3_Groups.py", ":material/layers:", "layers", "/Groups"),
            ("Review", "4. Review Workbench", "pages/4_Review.py", ":material/balance:", "scale", "/Review"),
            ("Impact", "5. Business Impact", "pages/5_Impact.py", ":material/trending_up:", "trending_up", "/Impact"),
            ("Search", "6. Hybrid Search", "pages/6_Search.py", ":material/search:", "search", "/Search"),
            ("Rules Lab", "7. Rules Lab", "pages/7_Rules_Lab.py", ":material/science:", "flask", "/Rules_Lab"),
            ("How It Works", "8. Architecture", "pages/8_How_It_Works.py", ":material/menu_book:", "book_open", "/How_It_Works"),
        ]

        try:
            for _key, label, page_file, mat_icon, _svg_name, _href in nav_items:
                st.page_link(page_file, label=label, icon=mat_icon, width="stretch")
        except StreamlitPageNotFoundError:
            nav_html_parts = []
            for key, label, _pf, _mi, icon_name, target_path in nav_items:
                is_active = key.lower() == active_page.lower()
                bg = "var(--brand-weak)" if is_active else "transparent"
                color = "var(--brand)" if is_active else "var(--text-secondary)"
                icon_color = "var(--brand)" if is_active else "var(--muted)"
                fw = "600" if is_active else "500"
                border_left = "2.5px solid var(--brand)" if is_active else "2.5px solid transparent"
                cls = "ciq-nav-item ciq-nav-item-active" if is_active else "ciq-nav-item"
                ic = svg_icon(icon_name, size=15, color=icon_color, stroke_width=1.9)
                nav_html_parts.append(
                    f'<a class="{cls}" href="{target_path}" target="_self" style="background-color: {bg}; color: {color}; font-weight: {fw}; font-size: 0.825rem; padding: 7px 11px; border-radius: 7px; border-left: {border_left}; margin-bottom: 2px; display: flex; align-items: center; gap: 9px; text-decoration: none;">'
                    f"{ic}<span>{label}</span></a>"
                )
            st.markdown(f'<nav style="display: flex; flex-direction: column;">{"".join(nav_html_parts)}</nav>', unsafe_allow_html=True)

        st.markdown(
            "<hr style='border: none; border-top: 1px solid var(--border); margin: 1.05rem 0 0.95rem 0;'>",
            unsafe_allow_html=True,
        )

        # Live Progress Tracker
        st.markdown(
            '<div style="font-size: 0.675rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px; padding-left: 2px;">Review Progress</div>',
            unsafe_allow_html=True,
        )

        dataset_id = st.session_state.get("dataset_id")
        all_decisions = get_all_decisions(dataset_id=dataset_id)
        n_decisions = len(all_decisions)
        candidate_groups = st.session_state.get("candidate_groups") or []
        n_groups = len(candidate_groups)

        pct = min(100.0, (n_decisions / n_groups * 100.0)) if n_groups > 0 else 0.0

        st.markdown(
            f"""
            <div style="background-color: var(--bg); border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 12px; margin-bottom: 1rem;">
                <div style="display: flex; justify-content: space-between; font-size: 0.75rem; font-weight: 600; margin-bottom: 6px; font-variant-numeric: tabular-nums;">
                    <span style="color: var(--text);">{n_decisions} / {n_groups} Groups</span>
                    <span style="color: var(--brand);">{pct:.1f}%</span>
                </div>
                <div style="background-color: var(--border); border-radius: 999px; height: 6px; overflow: hidden; width: 100%;">
                    <div class="ciq-progress-fill" style="width: {pct}%; height: 100%; border-radius: 999px;"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Dataset & DB status badge
        ds_name = st.session_state.get("dataset_name", "Dev Set (Seed 42)")
        df_raw = st.session_state.get("df_raw")
        n_listings = len(df_raw) if df_raw is not None else 2385

        st.markdown(
            f"""
            <div style="font-size: 0.75rem; color: var(--muted); border-top: 1px solid var(--border); padding-top: 10px;">
                <div style="margin-bottom: 5px; color: var(--text-secondary);">
                    <span style="color: var(--muted);">Dataset:</span> <b>{html.escape(ds_name)}</b>
                    <span style="font-family: var(--font-mono); font-size: 0.7rem; color: var(--muted);">({n_listings:,})</span>
                </div>
                <div style="display: flex; align-items: center; gap: 7px;">
                    <span class="ciq-pulse-dot" style="width: 7px; height: 7px; border-radius: 50%; background-color: var(--ok); display: inline-block;"></span>
                    <span style="font-size: 0.7rem; font-weight: 500;">SQLite WAL Mode Active</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
