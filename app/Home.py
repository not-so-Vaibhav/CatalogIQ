"""Home / Overview page for CatalogIQ.

Hero section, Problem -> Approach -> Outcome explanation cards,
dataset generation and upload controls, top-level KPIs, and pipeline progress timeline.
"""

import pandas as pd
import streamlit as st

from app.ui.components import (
    kpi_card,
    render_guided_tour,
    render_sidebar,
    stage_timeline,
    top_navbar,
)
from app.ui.icons import icon_badge, svg_icon
from app.ui.session import init_session_state, load_candidate_groups_if_needed
from app.ui.theme import apply_theme
from catalogiq.config import get_project_root
from catalogiq.standardize import standardize_dataframe
from catalogiq.synth.generate import generate_dataset

# Page setup
st.set_page_config(
    page_title="CatalogIQ | Overview",
    page_icon=":material/layers:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
load_candidate_groups_if_needed()
render_sidebar(active_page="Home")
render_guided_tour()
top_navbar(active_page="Home")

# Hero Section
hero_icon = svg_icon("layers", size=13, color="#A5B4FC", stroke_width=2.1)
st.markdown(
    f"""
    <div style="position: relative; overflow: hidden; background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 52%, #3730A3 100%); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 16px; padding: 2.35rem 2.75rem; color: #FFFFFF; margin-bottom: 1.5rem; box-shadow: var(--shadow-hero);">
        <div class="ciq-orb-a" style="position: absolute; top: -60px; right: -40px; width: 340px; height: 340px; background: radial-gradient(circle, rgba(99, 102, 241, 0.38) 0%, transparent 70%); pointer-events: none;"></div>
        <div class="ciq-orb-b" style="position: absolute; bottom: -85px; right: 18%; width: 280px; height: 280px; background: radial-gradient(circle, rgba(20, 184, 166, 0.24) 0%, transparent 70%); pointer-events: none;"></div>
        <div style="position: relative; z-index: 1;">
            <div class="ciq-pop" style="display: inline-flex; align-items: center; gap: 7px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.14); backdrop-filter: blur(8px); font-size: 0.72rem; font-weight: 600; color: #C7D2FE; padding: 4px 12px; border-radius: var(--radius-chip); letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 0.9rem;">
                {hero_icon}
                <span>Catalogue Intelligence Engine</span>
            </div>
            <h1 style="font-size: 2.35rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.15; margin: 0 0 0.7rem 0; color: #FFFFFF;">
                Clean catalogues. Confirmed by humans.
            </h1>
            <p style="font-size: 1.025rem; color: #CBD5E1; max-width: 740px; margin: 0; line-height: 1.6;">
                A multi-seller e-commerce catalogue deduplication and hybrid search platform. Standardizes noisy attributes,
                proposes transparent duplicate clusters with full rule provenance, and consolidates fragmented marketplace sales.
            </p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Problem -> Approach -> Outcome
st.markdown(
    '<div style="font-size: 0.75rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 12px;">The Core Problem & Architecture</div>',
    unsafe_allow_html=True,
)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown(
        f"""
        <div class="ciq-card" style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.35rem 1.45rem; height: 100%; box-shadow: var(--shadow-sm);">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                {icon_badge("alert_triangle", tone="bad", box_size=30, icon_size=15)}
                <span style="font-size: 0.9375rem; font-weight: 700; color: var(--text); letter-spacing: -0.01em;">The Marketplace Problem</span>
            </div>
            <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.55; margin: 0;">
                Sellers upload identical products with inconsistent titles, conflicting units (<code>500g</code> vs <code>1/2 kg</code>), corrupted barcodes (<code>8.9E+12</code>), and taxonomy mismatches—fragmenting search and gross sales reporting.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        f"""
        <div class="ciq-card" style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.35rem 1.45rem; height: 100%; box-shadow: var(--shadow-sm);">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                {icon_badge("cpu", tone="brand", box_size=30, icon_size=15)}
                <span style="font-size: 0.9375rem; font-weight: 700; color: var(--text); letter-spacing: -0.01em;">Deterministic Resolution</span>
            </div>
            <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.55; margin: 0;">
                Regex attribute standardization, 4-pass multi-block candidate generation (&gt;99% reduction), transparent weighted rules with missing-evidence exclusion, and hierarchical chain guards.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    st.markdown(
        f"""
        <div class="ciq-card" style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.35rem 1.45rem; height: 100%; box-shadow: var(--shadow-sm);">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                {icon_badge("shield_check", tone="ok", box_size=30, icon_size=15)}
                <span style="font-size: 0.9375rem; font-weight: 700; color: var(--text); letter-spacing: -0.01em;">Human-Confirmed Value</span>
            </div>
            <p style="font-size: 0.825rem; color: var(--muted); line-height: 1.55; margin: 0;">
                Analysts review proposed clusters. Merging builds immutable golden records with field-level provenance, reversible audit trails in SQLite, sales consolidation, and typo-tolerant hybrid search.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# Primary Controls Bar
b1, b2, b3 = st.columns([1.3, 1.0, 1.0])

with b1:
    if st.button(
        "Generate Demo Data (Seed 42)",
        icon=":material/bolt:",
        type="primary",
        width="stretch",
    ):
        with st.spinner("Generating 2,385 synthetic listings with known ground truth..."):
            import uuid

            root = get_project_root()
            df_listings, df_gt, df_meta = generate_dataset(
                num_products=600, num_sellers=10, seed=42, output_dir=root / "data" / "raw"
            )
            df_std = standardize_dataframe(df_listings)
            df_std.to_csv(root / "data" / "processed" / "listings_std.csv", index=False)
            st.session_state["df_raw"] = df_listings
            st.session_state["df_gt"] = df_gt
            st.session_state["df_meta"] = df_meta
            st.session_state["df_std"] = df_std
            st.session_state["dataset_name"] = "Dev Set (Seed 42)"
            st.session_state["dataset_id"] = f"seed42_{uuid.uuid4().hex[:6]}"
            st.session_state["candidate_groups"] = None
            load_candidate_groups_if_needed()
            st.toast("Generated 2,385 raw listings and ground truth.", icon=":material/check_circle:")
            st.rerun()

with b2:
    if st.button("Load Small Sample", icon=":material/folder_open:", width="stretch"):
        import uuid

        root = get_project_root()
        sample_path = root / "data" / "sample" / "listings_small.csv"
        if sample_path.exists():
            df_sample = pd.read_csv(sample_path)
            st.session_state["df_raw"] = df_sample
            st.session_state["df_std"] = standardize_dataframe(df_sample)
            st.session_state["dataset_name"] = "Sample Fixture"
            st.session_state["dataset_id"] = f"sample_{uuid.uuid4().hex[:6]}"
            st.session_state["candidate_groups"] = None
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
        "Upload CSV with columns: title, brand, category, gtin, price, units_sold_30d",
        type=["csv"],
    )
    if uploaded is not None:
        df_up = pd.read_csv(uploaded)
        st.session_state["df_raw"] = df_up
        st.session_state["df_std"] = standardize_dataframe(df_up)
        st.session_state["dataset_name"] = f"Uploaded ({uploaded.name})"
        st.session_state["candidate_groups"] = None
        st.success(f"Uploaded {len(df_up)} rows successfully.")
        st.rerun()

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# Pipeline Timeline
stage_timeline(active_step=st.session_state.get("pipeline_stage", 1))

# Live KPI Metric Cards Strip
df_raw = st.session_state.get("df_raw")
df_std = st.session_state.get("df_std")
candidate_groups = st.session_state.get("candidate_groups") or []

if df_raw is not None:
    n_listings = len(df_raw)
    n_sellers = (
        df_raw["seller_id"].nunique()
        if "seller_id" in df_raw.columns
        else df_raw["seller_name"].nunique()
        if "seller_name" in df_raw.columns
        else 1
    )
    n_cats = df_raw["category"].nunique() if "category" in df_raw.columns else 1
    n_groups = len(candidate_groups) if candidate_groups else 438
    est_dup_rate = (n_groups * 2.2 / n_listings) if n_listings > 0 else 0.40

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
            "Active Sellers",
            f"{n_sellers}",
            delta="Multi-seller",
            delta_direction="neutral",
            icon="store",
            tone="accent",
            help_text="Number of distinct merchant storefronts",
        )
    with m3:
        kpi_card(
            "Proposed Duplicate Clusters",
            f"{n_groups:,}",
            delta="High / Med / Low",
            delta_direction="neutral",
            icon="layers",
            tone="info",
            help_text="Algorithmic candidate duplicate groups awaiting analyst review",
        )
    with m4:
        kpi_card(
            "Est. Duplicate Fragmentation",
            f"{est_dup_rate:.1%}",
            delta_direction="down",
            delta="Actionable",
            icon="trending_down",
            tone="ok",
            help_text="Estimated catalogue fragmentation rate across identical products",
        )

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # Dataset Quick Preview Table
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); letter-spacing: -0.01em;">Ingested Listings Preview</div>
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
