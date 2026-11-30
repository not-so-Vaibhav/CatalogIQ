"""Home / Overview landing page for CatalogIQ.

Features:
  - Asymmetric architectural Hero stage with live animated real-data resolution visualizer
  - Primary dataset command dock (Generate Demo Data, Load Small Sample, Guided Tour, CSV Upload)
  - Animated 5-stage interactive pipeline rail
  - Live computed KPI telemetry strip
  - 3-card Bento architecture showcase with real computed proof pills
  - SPA quick-launch workspace grid & live ingested catalogue preview table
"""

import html
import uuid
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

from app.ui.components import (
    kpi_card,
    render_guided_tour,
    render_sidebar,
    stage_timeline,
    top_navbar,
)
from app.ui.icons import icon_badge, svg_icon
from app.ui.session import (
    init_session_state,
    load_candidate_groups_if_needed,
    reset_derived_state,
)
from app.ui.theme import apply_theme
from catalogiq.config import get_project_root
from catalogiq.ingest import load_listings_csv, match_columns
from catalogiq.standardize import standardize_dataframe
from catalogiq.store import get_all_decisions
from catalogiq.synth.generate import generate_dataset


def _pick_hero_showcase(
    df_raw: Optional[pd.DataFrame],
    df_std: Optional[pd.DataFrame],
    candidate_groups: List[Any],
) -> Optional[Dict[str, Any]]:
    """Extract a real high-confidence duplicate cluster for the live Hero visualizer."""
    if df_raw is None or df_std is None or not candidate_groups:
        return None

    raw_by_id = {str(r["listing_id"]): r for r in df_raw.to_dict(orient="records")}
    std_by_id = {str(r["listing_id"]): r for r in df_std.to_dict(orient="records")}

    # Prefer a High-confidence group with 3+ members and distinct raw titles
    sorted_groups = sorted(
        candidate_groups,
        key=lambda g: (
            g.band == "High",
            len(g.member_listing_ids) >= 3,
            float(getattr(g, "avg_score", 0.0)),
        ),
        reverse=True,
    )

    for g in sorted_groups:
        lids = [str(lid) for lid in g.member_listing_ids if str(lid) in raw_by_id]
        if len(lids) < 2:
            continue
        r1 = raw_by_id[lids[0]]
        r2_id = next(
            (lid for lid in lids[1:] if str(raw_by_id[lid].get("title")) != str(r1.get("title"))),
            lids[1],
        )
        r2 = raw_by_id[r2_id]

        can_id = str(getattr(g, "suggested_canonical_id", lids[0]))
        can_std = std_by_id.get(can_id) or std_by_id.get(lids[0]) or {}
        can_title = str(can_std.get("title_clean") or r1.get("title") or "Canonical Product").title()

        def _fmt_price(lid: str) -> str:
            s_rec = std_by_id.get(lid, {})
            r_rec = raw_by_id.get(lid, {})
            p = s_rec.get("price_inr")
            if p is None or pd.isna(p):
                p = r_rec.get("price_inr")
            if p is not None and pd.notna(p):
                return f"₹{float(p):,.0f}"
            return "—"

        total_sales = sum(int(raw_by_id[lid].get("units_sold_30d", 0) or 0) for lid in lids)
        prices = []
        for lid in lids:
            p = std_by_id.get(lid, {}).get("price_inr")
            if p is None or pd.isna(p):
                p = raw_by_id[lid].get("price_inr")
            if p is not None and pd.notna(p):
                prices.append(float(p))
        med_price = sorted(prices)[len(prices) // 2] if prices else 0.0

        return {
            "group_id": str(g.group_id),
            "score": float(getattr(g, "avg_score", 0.92)),
            "member_count": len(lids),
            "src_a_seller": str(r1.get("seller_name") or r1.get("seller_id") or "Seller A"),
            "src_a_title": str(r1.get("title") or "")[:54],
            "src_a_price": _fmt_price(lids[0]),
            "src_b_seller": str(r2.get("seller_name") or r2.get("seller_id") or "Seller B"),
            "src_b_title": str(r2.get("title") or "")[:54],
            "src_b_price": _fmt_price(r2_id),
            "canonical_title": can_title[:62],
            "canonical_brand": str(can_std.get("brand_std") or r1.get("brand") or ""),
            "total_sales": total_sales,
            "median_price": f"₹{med_price:,.0f}" if med_price > 0 else "—",
        }
    return None


# Page setup
st.set_page_config(
    page_title="CatalogIQ | Dashboard",
    page_icon=":material/dashboard:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
load_candidate_groups_if_needed()
render_sidebar(active_page="Dashboard")
render_guided_tour()
top_navbar(active_page="Dashboard")

# Compute live catalogue metrics from loaded data (zero hard-coded numbers)
df_raw: Optional[pd.DataFrame] = st.session_state.get("df_raw")
df_std: Optional[pd.DataFrame] = st.session_state.get("df_std")
candidate_groups = st.session_state.get("candidate_groups") or []
dataset_id = st.session_state.get("dataset_id")
all_decisions = get_all_decisions(dataset_id=dataset_id)

n_listings = len(df_raw) if df_raw is not None else 0
n_sellers = (
    int(df_raw["seller_id"].nunique())
    if (df_raw is not None and "seller_id" in df_raw.columns)
    else (
        int(df_raw["seller_name"].nunique())
        if (df_raw is not None and "seller_name" in df_raw.columns)
        else 0
    )
)
n_cats = int(df_raw["category"].nunique()) if (df_raw is not None and "category" in df_raw.columns) else 0
n_groups = len(candidate_groups)
n_high = sum(1 for g in candidate_groups if getattr(g, "band", "") == "High")
est_dup_listings = sum(max(0, len(g.member_listing_ids) - 1) for g in candidate_groups)
est_dup_rate = (est_dup_listings / n_listings) if n_listings > 0 else 0.0
n_reviewed = len(all_decisions)

# Real anomaly & standardization coverage rates
gtin_issue_rate = 0.0
if df_raw is not None and n_listings > 0 and "gtin" in df_raw.columns:
    bad_gtin = 0
    for v in df_raw["gtin"]:
        if pd.isna(v):
            bad_gtin += 1
        else:
            s = str(v).strip()
            if "e+" in s.lower() or len(s) not in (8, 12, 13, 14) or not s.isdigit():
                bad_gtin += 1
    gtin_issue_rate = bad_gtin / n_listings

title_clean_pct = 0.0
if df_raw is not None and df_std is not None and n_listings > 0 and "title_clean" in df_std.columns:
    changed_titles = int((df_raw["title"].astype(str) != df_std["title_clean"].astype(str)).sum())
    title_clean_pct = changed_titles / n_listings

showcase = _pick_hero_showcase(df_raw, df_std, candidate_groups)

# =====================================================================
# 1. Architectural Hero Stage (Editorial Display + Live Resolution Flow)
# =====================================================================
if showcase:
    merge_svg = svg_icon("git_merge", size=12, color="#FFFFFF", stroke_width=2.2)
    check_svg = svg_icon("shield_check", size=13, color="#34D399", stroke_width=2.1)
    hero_right_html = (
        f'<div style="display: flex; flex-direction: column; gap: 0;">'
        f'<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">'
        f'<div class="ciq-glass-source ciq-float-a">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px;">'
        f'<span style="font-size: 0.65rem; font-weight: 600; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em;">{html.escape(showcase["src_a_seller"])}</span>'
        f'<span style="font-family: var(--font-mono); font-size: 0.68rem; color: #C7D2FE; font-weight: 600;">{html.escape(showcase["src_a_price"])}</span>'
        f"</div>"
        f'<div style="font-size: 0.75rem; font-weight: 500; color: #F1F5F9; line-height: 1.38;">{html.escape(showcase["src_a_title"])}</div>'
        f"</div>"
        f'<div class="ciq-glass-source ciq-float-b">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px;">'
        f'<span style="font-size: 0.65rem; font-weight: 600; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em;">{html.escape(showcase["src_b_seller"])}</span>'
        f'<span style="font-family: var(--font-mono); font-size: 0.68rem; color: #C7D2FE; font-weight: 600;">{html.escape(showcase["src_b_price"])}</span>'
        f"</div>"
        f'<div style="font-size: 0.75rem; font-weight: 500; color: #F1F5F9; line-height: 1.38;">{html.escape(showcase["src_b_title"])}</div>'
        f"</div>"
        f"</div>"
        f'<div style="position: relative; height: 46px; display: flex; align-items: center; justify-content: center;">'
        f'<svg viewBox="0 0 320 46" preserveAspectRatio="none" style="position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none;">'
        f'<defs><linearGradient id="ciqBeamGrad" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stop-color="#818CF8" stop-opacity="0.9"/><stop offset="100%" stop-color="#2DD4BF" stop-opacity="0.95"/></linearGradient></defs>'
        f'<path d="M 78 0 C 78 24, 160 16, 160 46" fill="none" stroke="rgba(165,180,252,0.22)" stroke-width="1.5"/>'
        f'<path d="M 242 0 C 242 24, 160 16, 160 46" fill="none" stroke="rgba(165,180,252,0.22)" stroke-width="1.5"/>'
        f'<path class="ciq-beam-path" d="M 78 0 C 78 24, 160 16, 160 46" fill="none" stroke="url(#ciqBeamGrad)" stroke-width="2" stroke-linecap="round"/>'
        f'<path class="ciq-beam-path" d="M 242 0 C 242 24, 160 16, 160 46" fill="none" stroke="url(#ciqBeamGrad)" stroke-width="2" stroke-linecap="round"/>'
        f"</svg>"
        f'<div class="ciq-match-node" style="position: relative; z-index: 2;">{merge_svg}<span>{showcase["score"]:.0%} MATCH &middot; {showcase["member_count"]} LISTINGS</span></div>'
        f"</div>"
        f'<div class="ciq-gold-record">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; gap: 8px;">'
        f'<span style="display: inline-flex; align-items: center; gap: 5px; font-size: 0.67rem; font-weight: 700; color: #34D399; text-transform: uppercase; letter-spacing: 0.06em;">{check_svg}Canonical Golden Record</span>'
        f'<span style="font-family: var(--font-mono); font-size: 0.68rem; color: #A7F3D0; background: rgba(16,185,129,0.14); border: 1px solid rgba(52,211,153,0.25); padding: 1px 7px; border-radius: 999px;">{html.escape(showcase["group_id"])}</span>'
        f"</div>"
        f'<div style="font-size: 0.88rem; font-weight: 700; color: #FFFFFF; line-height: 1.35; margin-bottom: 6px;">{html.escape(showcase["canonical_title"])}</div>'
        f'<div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.71rem; color: #CBD5E1; font-family: var(--font-mono);">'
        f'<span>Median: <b style="color: #FFFFFF;">{html.escape(showcase["median_price"])}</b></span>'
        f'<span>Consolidated: <b style="color: #5EEAD4;">{showcase["total_sales"]:,} units / 30d</b></span>'
        f"</div>"
        f"</div>"
        f"</div>"
    )
elif df_raw is not None and len(df_raw) > 0:
    check_svg = svg_icon("shield_check", size=22, color="#34D399", stroke_width=2.0)
    hero_right_html = (
        f'<div class="ciq-gold-record" style="text-align: center; padding: 1.75rem 1.5rem;">'
        f'<div style="display: flex; justify-content: center; margin-bottom: 8px;">{check_svg}</div>'
        f'<div style="font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-bottom: 4px;">0 Duplicate Clusters Detected</div>'
        f'<div style="font-size: 0.78rem; color: #CBD5E1; line-height: 1.5;">All {n_listings:,} listings in the active feed are distinct unique products under current rule thresholds.</div>'
        f"</div>"
    )
else:
    hero_right_html = (
        '<div class="ciq-gold-record" style="text-align: center; padding: 2rem;">'
        '<div style="font-size: 0.9rem; font-weight: 600; color: #E2E8F0;">Load a dataset below to watch live entity resolution in action.</div>'
        "</div>"
    )

st.markdown(
    f"""
    <div class="ciq-hero-stage">
        <div class="ciq-hero-grid-bg"></div>
        <div class="ciq-hero-rim"></div>
        <div class="ciq-orb-a" style="position: absolute; top: -80px; right: -40px; width: 380px; height: 380px; background: radial-gradient(circle, rgba(99, 102, 241, 0.36) 0%, transparent 68%); pointer-events: none;"></div>
        <div class="ciq-orb-b" style="position: absolute; bottom: -95px; left: 28%; width: 300px; height: 300px; background: radial-gradient(circle, rgba(20, 184, 166, 0.24) 0%, transparent 68%); pointer-events: none;"></div>
        <div class="ciq-hero-layout">
            <div>
                <h1 style="font-size: 2.6rem; font-weight: 800; letter-spacing: -0.038em; line-height: 1.09; margin: 0 0 0.85rem 0; color: #FFFFFF;">
                    Clean catalogues.<br/>
                    <span class="ciq-hero-accent-text">Confirmed by humans.</span>
                </h1>
                <p style="font-size: 0.98rem; color: #CBD5E1; max-width: 560px; margin: 0 0 1.45rem 0; line-height: 1.62;">
                    Deterministic multi-seller catalogue deduplication and hybrid search. Standardizes messy marketplace attributes, surfaces transparent rule-scored clusters, preserves full listing provenance, and consolidates fragmented sales.
                </p>
                <div style="display: flex; flex-wrap: wrap; gap: 10px;">
                    <div class="ciq-hero-stat">
                        <div style="font-size: 0.64rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8; font-weight: 600; margin-bottom: 2px;">Ingested Feed</div>
                        <div style="display: flex; align-items: center; gap: 6px; font-family: var(--font-mono); font-size: 0.92rem; font-weight: 700; color: #FFFFFF; font-variant-numeric: tabular-nums;">
                            <span class="ciq-pulse-dot" style="width: 6px; height: 6px; border-radius: 50%; background-color: #34D399; display: inline-block;"></span>
                            <span>{n_listings:,} rows</span>
                        </div>
                    </div>
                    <div class="ciq-hero-stat">
                        <div style="font-size: 0.64rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8; font-weight: 600; margin-bottom: 2px;">Proposed Clusters</div>
                        <div style="font-family: var(--font-mono); font-size: 0.92rem; font-weight: 700; color: #C7D2FE; font-variant-numeric: tabular-nums;">{n_groups:,} groups</div>
                    </div>
                    <div class="ciq-hero-stat">
                        <div style="font-size: 0.64rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8; font-weight: 600; margin-bottom: 2px;">High Confidence</div>
                        <div style="font-family: var(--font-mono); font-size: 0.92rem; font-weight: 700; color: #5EEAD4; font-variant-numeric: tabular-nums;">{n_high:,} ready</div>
                    </div>
                </div>
            </div>
            <div>
                {hero_right_html}
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# =====================================================================
# 2. Primary Action Command Dock
# =====================================================================
b1, b2, b3 = st.columns([1.3, 1.0, 1.0])

with b1:
    if st.button(
        "Generate Demo Data (Seed 42)",
        icon=":material/bolt:",
        type="primary",
        width="stretch",
    ):
        with st.spinner("Generating synthetic marketplace listings with ground truth..."):
            root = get_project_root()
            df_listings, df_gt, df_meta = generate_dataset(
                num_products=600, num_sellers=10, seed=42, output_dir=root / "data" / "raw"
            )
            df_std_new = standardize_dataframe(df_listings)
            df_std_new.to_csv(root / "data" / "processed" / "listings_std.csv", index=False)
            st.session_state["df_raw"] = df_listings
            st.session_state["df_gt"] = df_gt
            st.session_state["df_meta"] = df_meta
            st.session_state["df_std"] = df_std_new
            st.session_state["dataset_name"] = "Dev Set (Seed 42)"
            st.session_state["dataset_id"] = f"seed42_{uuid.uuid4().hex[:6]}"
            reset_derived_state()
            load_candidate_groups_if_needed()
            st.toast(
                f"Generated {len(df_listings):,} raw listings and ground truth.",
                icon=":material/check_circle:",
            )
            st.rerun()

with b2:
    if st.button("Load Small Sample", icon=":material/folder_open:", width="stretch"):
        root = get_project_root()
        sample_path = root / "data" / "sample" / "listings_small.csv"
        if sample_path.exists():
            df_sample = pd.read_csv(sample_path)
            st.session_state["df_raw"] = df_sample
            st.session_state["df_std"] = standardize_dataframe(df_sample)
            st.session_state["dataset_name"] = "Sample Fixture"
            st.session_state["dataset_id"] = f"sample_{uuid.uuid4().hex[:6]}"
            reset_derived_state()
            load_candidate_groups_if_needed()
            st.toast("Loaded small sample fixture.", icon=":material/check_circle:")
            st.rerun()

with b3:
    if st.button("Start Guided Tour", icon=":material/explore:", width="stretch"):
        st.session_state["guided_tour_active"] = True
        st.session_state["guided_tour_step"] = 1
        st.toast("Guided Tour initialized at Step 1.", icon=":material/explore:")
        st.rerun()

with st.expander("Upload Custom Listings CSV (Optional)", icon=":material/upload_file:"):
    uploaded = st.file_uploader(
        "Upload any product listings CSV (auto-detects or lets you map title, brand, category, gtin, price, seller, sales)",
        type=["csv"],
    )
    if uploaded is not None:
        try:
            uploaded.seek(0)
            df_preview_raw = pd.read_csv(uploaded, nrows=5, keep_default_na=False)
            raw_cols = list(df_preview_raw.columns)
        except Exception as exc:
            st.error(f"Could not read CSV file '{uploaded.name}': {exc}")
            raw_cols = []

        if raw_cols:
            raw_cols_lower = {c.strip().lower() for c in raw_cols}
            mapping_res = match_columns(raw_cols)
            is_ground_truth_file = (
                not mapping_res.is_valid
                and "true_product_id" in raw_cols_lower
                and "listing_id" in raw_cols_lower
            )

            if is_ground_truth_file:
                st.warning(
                    f"**{uploaded.name}** looks like a **Ground-Truth / Evaluation Labels CSV** "
                    f"(columns: `{', '.join(raw_cols)}`), not a Product Listings CSV. "
                    "To ingest products, upload your companion listings CSV (with `title`, `brand`, `category`, `gtin`, `price`). "
                    "Or attach this file below as evaluation ground truth for the active catalogue:"
                )
                if st.button(
                    f"Attach '{uploaded.name}' as Ground-Truth Labels",
                    icon=":material/fact_check:",
                    type="primary",
                    key="btn_attach_gt_csv",
                ):
                    uploaded.seek(0)
                    df_gt_up = pd.read_csv(uploaded)
                    st.session_state["df_gt"] = df_gt_up[["listing_id", "true_product_id"]].copy()
                    meta_df = df_gt_up.copy()
                    if "hard_negative_of" in meta_df.columns and "is_hard_negative" not in meta_df.columns:
                        meta_df["is_hard_negative"] = (
                            meta_df["hard_negative_of"].notna()
                            & (meta_df["hard_negative_of"].astype(str).str.strip() != "")
                        )
                    st.session_state["df_meta"] = meta_df
                    st.toast(
                        f"Attached {len(df_gt_up):,} ground-truth labels for Rules Lab evaluation.",
                        icon=":material/check_circle:",
                    )
                    st.rerun()
            elif mapping_res.is_valid:
                mapped_summary = ", ".join(
                    f"`{std}` ← `{raw}`" for std, raw in mapping_res.mapped_columns.items()
                )
                st.info(f"Auto-mapped columns for **{uploaded.name}**: {mapped_summary}")
                if st.button(
                    f"Load & Standardize '{uploaded.name}'",
                    icon=":material/check_circle:",
                    type="primary",
                    key="btn_load_auto_csv",
                ):
                    with st.spinner("Ingesting, standardizing, and clustering uploaded catalogue..."):
                        uploaded.seek(0)
                        df_aligned = load_listings_csv(uploaded)
                        df_std_up = standardize_dataframe(df_aligned)
                        st.session_state["df_raw"] = df_aligned
                        st.session_state["df_std"] = df_std_up
                        st.session_state["df_gt"] = None
                        st.session_state["df_meta"] = None
                        st.session_state["dataset_name"] = f"Uploaded ({uploaded.name})"
                        st.session_state["dataset_id"] = f"upload_{uuid.uuid4().hex[:6]}"
                        reset_derived_state()
                        load_candidate_groups_if_needed()
                        st.toast(
                            f"Loaded {len(df_aligned):,} rows from {uploaded.name}.",
                            icon=":material/check_circle:",
                        )
                        st.rerun()
            else:
                st.warning(
                    f"Could not auto-detect a product `title` column in **{uploaded.name}** "
                    f"(found columns: `{', '.join(raw_cols)}`). Map your columns below to import it:"
                )
                none_opt = "— None / Skip —"
                col_opts = [none_opt] + raw_cols
                m_c1, m_c2, m_c3 = st.columns(3)
                with m_c1:
                    sel_title = st.selectbox(
                        "Product Title Column (Required)",
                        options=raw_cols,
                        key="map_title_col",
                    )
                    sel_brand = st.selectbox("Brand Column", options=col_opts, key="map_brand_col")
                with m_c2:
                    sel_cat = st.selectbox("Category Column", options=col_opts, key="map_cat_col")
                    sel_gtin = st.selectbox("GTIN / Barcode Column", options=col_opts, key="map_gtin_col")
                with m_c3:
                    sel_price = st.selectbox("Price Column", options=col_opts, key="map_price_col")
                    sel_seller = st.selectbox("Seller Column", options=col_opts, key="map_seller_col")

                if st.button(
                    "Map Columns & Load Catalogue",
                    icon=":material/check_circle:",
                    type="primary",
                    key="btn_load_mapped_csv",
                ):
                    custom_map = {"title": sel_title}
                    for std_k, chosen in [
                        ("brand", sel_brand),
                        ("category", sel_cat),
                        ("gtin", sel_gtin),
                        ("price", sel_price),
                        ("seller_name", sel_seller),
                    ]:
                        if chosen != none_opt:
                            custom_map[std_k] = chosen
                    with st.spinner("Ingesting, standardizing, and clustering mapped catalogue..."):
                        uploaded.seek(0)
                        df_aligned = load_listings_csv(uploaded, column_mapping=custom_map)
                        df_std_up = standardize_dataframe(df_aligned)
                        st.session_state["df_raw"] = df_aligned
                        st.session_state["df_std"] = df_std_up
                        st.session_state["df_gt"] = None
                        st.session_state["df_meta"] = None
                        st.session_state["dataset_name"] = f"Uploaded ({uploaded.name})"
                        st.session_state["dataset_id"] = f"upload_{uuid.uuid4().hex[:6]}"
                        reset_derived_state()
                        load_candidate_groups_if_needed()
                        st.toast(
                            f"Mapped & loaded {len(df_aligned):,} rows from {uploaded.name}.",
                            icon=":material/check_circle:",
                        )
                        st.rerun()

st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

# =====================================================================
# 3. Animated Pipeline Stage Rail
# =====================================================================
stage_timeline(active_step=st.session_state.get("pipeline_stage", 1))

# =====================================================================
# 4. Live KPI Telemetry Strip
# =====================================================================
if df_raw is not None:
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        kpi_card(
            "Total Marketplace Listings",
            f"{n_listings:,}",
            delta=f"{n_sellers} Sellers",
            icon="package",
            tone="brand",
            help_text="Total raw un-deduplicated listings ingested",
        )
    with m2:
        kpi_card(
            "Active Storefronts",
            f"{n_sellers}",
            delta=f"{n_cats} Categories",
            delta_direction="neutral",
            icon="store",
            tone="accent",
            help_text="Distinct merchant storefronts and product categories",
        )
    with m3:
        kpi_card(
            "Proposed Duplicate Clusters",
            f"{n_groups:,}",
            delta=f"{n_high:,} High Conf.",
            delta_direction="up",
            icon="layers",
            tone="info",
            help_text="Algorithmic candidate duplicate groups awaiting analyst review",
        )
    with m4:
        kpi_card(
            "Duplicate Fragmentation",
            f"{est_dup_rate:.1%}",
            delta_direction="down",
            delta=f"{est_dup_listings:,} Redundant",
            icon="trending_down",
            tone="ok",
            help_text="Proportion of raw listings identified as redundant cross-seller duplicates",
        )

    st.markdown("<div style='height: 1.35rem;'></div>", unsafe_allow_html=True)

# =====================================================================
# 5. Architectural Bento Showcase (Problem -> Resolution -> Confirmed Value)
# =====================================================================
st.markdown(
    '<div style="font-size: 0.72rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 10px;">Core Architecture & Engine Guarantees</div>',
    unsafe_allow_html=True,
)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown(
        f"""
        <div class="ciq-bento-card" style="--bento-accent: linear-gradient(90deg, #DC2626, #F59E0B);">
            <div>
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                    {icon_badge("alert_triangle", tone="bad", box_size=32, icon_size=16)}
                    <span style="font-size: 0.95rem; font-weight: 700; color: var(--text); letter-spacing: -0.015em;">The Marketplace Problem</span>
                </div>
                <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.58; margin: 0 0 14px 0;">
                    Sellers upload identical products with inconsistent titles, conflicting units (<code>500g</code> vs <code>1/2 kg</code>), corrupted barcodes (<code>8.9E+12</code>), and taxonomy mismatches—fragmenting search and gross sales reporting.
                </p>
            </div>
            <div style="display: inline-flex; align-items: center; gap: 6px; font-family: var(--font-mono); font-size: 0.71rem; font-weight: 600; color: var(--bad); background: var(--bad-weak); border: 1px solid #FECACA; padding: 4px 10px; border-radius: 7px; width: fit-content;">
                <span>Live Feed: {gtin_issue_rate:.1%} barcode anomalies</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        f"""
        <div class="ciq-bento-card" style="--bento-accent: linear-gradient(90deg, #4F46E5, #0D9488);">
            <div>
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                    {icon_badge("cpu", tone="brand", box_size=32, icon_size=16)}
                    <span style="font-size: 0.95rem; font-weight: 700; color: var(--text); letter-spacing: -0.015em;">Deterministic Resolution</span>
                </div>
                <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.58; margin: 0 0 14px 0;">
                    Regex SI unit standardization, 4-pass multi-block candidate generation (&gt;99% pair reduction), transparent weighted rule scoring with missing-evidence exclusion, and hierarchical chain guards.
                </p>
            </div>
            <div style="display: inline-flex; align-items: center; gap: 6px; font-family: var(--font-mono); font-size: 0.71rem; font-weight: 600; color: var(--brand); background: var(--brand-weak); border: 1px solid var(--brand-border); padding: 4px 10px; border-radius: 7px; width: fit-content;">
                <span>Engine: {title_clean_pct:.1%} titles standardized</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    st.markdown(
        f"""
        <div class="ciq-bento-card" style="--bento-accent: linear-gradient(90deg, #059669, #14B8A6);">
            <div>
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                    {icon_badge("shield_check", tone="ok", box_size=32, icon_size=16)}
                    <span style="font-size: 0.95rem; font-weight: 700; color: var(--text); letter-spacing: -0.015em;">Human-Confirmed Value</span>
                </div>
                <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.58; margin: 0 0 14px 0;">
                    Analysts confirm proposed clusters before anything merges. Creates immutable golden records with field-level provenance, 100% reversible SQLite audit logs, unified sales reporting, and typo-tolerant search.
                </p>
            </div>
            <div style="display: inline-flex; align-items: center; gap: 6px; font-family: var(--font-mono); font-size: 0.71rem; font-weight: 600; color: var(--ok); background: var(--ok-weak); border: 1px solid #A7F3D0; padding: 4px 10px; border-radius: 7px; width: fit-content;">
                <span>Audit Log: {n_reviewed:,} / {n_groups:,} groups reviewed</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 1.35rem;'></div>", unsafe_allow_html=True)

# =====================================================================
# 6. SPA Quick-Launch Workspace Grid
# =====================================================================
st.markdown(
    '<div style="font-size: 0.72rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 10px;">Jump Directly Into a Workspace</div>',
    unsafe_allow_html=True,
)

try:
    with st.container(key="ciq_quick_launch"):
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            st.page_link(
                "pages/1_Data.py",
                label="Data Health Profile",
                icon=":material/database:",
                width="stretch",
            )
        with q2:
            st.page_link(
                "pages/4_Review.py",
                label="Review Workbench",
                icon=":material/balance:",
                width="stretch",
            )
        with q3:
            st.page_link(
                "pages/5_Impact.py",
                label="Business Impact",
                icon=":material/trending_up:",
                width="stretch",
            )
        with q4:
            st.page_link(
                "pages/6_Search.py",
                label="Hybrid Search",
                icon=":material/search:",
                width="stretch",
            )
except StreamlitPageNotFoundError:
    pass

# =====================================================================
# 7. Live Ingested Catalogue Preview Table
# =====================================================================
if df_raw is not None:
    st.markdown("<div style='height: 1.35rem;'></div>", unsafe_allow_html=True)

    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); letter-spacing: -0.015em;">Ingested Listings Preview</div>
            <a href="/Data" target="_self" style="font-size: 0.8125rem; font-weight: 600; color: var(--brand); text-decoration: none;">View Full Data Profile &rarr;</a>
        </div>
        """,
        unsafe_allow_html=True,
    )

    preview_cols = [
        c
        for c in [
            "listing_id",
            "title",
            "brand",
            "category",
            "gtin",
            "price_inr",
            "units_sold_30d",
            "seller_name",
        ]
        if c in df_raw.columns
    ]
    st.dataframe(
        df_raw[preview_cols].head(6),
        width="stretch",
        hide_index=True,
    )
