"""Page 5: Business Impact & Sales Consolidation Analytics.

Quantifies pre- vs post-deduplication catalogue health:
  - Catalogue size reduction and duplicate fragmentation drop
  - Sales consolidation across multi-seller listings
  - Rank-shift bump chart of top products (before vs after)
  - Category and seller-level duplication breakdown
Supports toggling between Realized (human-approved) and Projected (all High-confidence) impact.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.ui.components import (
    empty_state,
    kpi_card,
    page_header,
    render_sidebar,
    top_navbar,
)
from app.ui.session import (
    get_active_decisions_map,
    init_session_state,
    load_candidate_groups_if_needed,
)
from app.ui.theme import apply_theme
from catalogiq.impact import compute_impact_report
from catalogiq.merge import consolidate_catalogue

st.set_page_config(
    page_title="CatalogIQ | Business Impact",
    page_icon=":material/trending_up:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="Impact")
top_navbar(active_page="Impact")

page_header(
    title="5. Business Impact & Sales Consolidation",
    subtitle="Measure the commercial impact of catalogue deduplication on reporting accuracy, sales consolidation, and rank integrity.",
    badge="Executive Analytics",
)

df_std = st.session_state.get("df_std")
groups = load_candidate_groups_if_needed()

if df_std is None or groups is None or len(groups) == 0:
    empty_state(
        icon="trending_up",
        title="No Catalogue Data Available",
        message="Please return to the Home page and load or generate catalogue listings first.",
    )
    if st.button("Go to Home Page", icon=":material/arrow_back:", type="primary"):
        st.switch_page("Home.py")
    st.stop()

decisions_map = get_active_decisions_map()
approved_group_ids = {gid for gid, d in decisions_map.items() if d.get("status") == "approved"}
group_map = {g.group_id: g for g in groups}

# 1. Mode Toggle: Realized vs Projected Impact
with st.container(border=True):
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        mode = st.radio(
            "Impact Calculation Mode:",
            [
                "Projected Impact (All High-Confidence Merged)",
                f"Realized Impact ({len(approved_group_ids)} Approved in Workbench)",
            ],
            horizontal=True,
        )
    with col_t2:
        st.markdown(
            f"""
            <div style="font-size: 0.75rem; color: var(--muted); text-align: right; padding-top: 6px;">
                Human Decisions: <b>{len(approved_group_ids)}</b> Approved • <b>{sum(1 for d in decisions_map.values() if d.get("status") == "rejected")}</b> Rejected
            </div>
            """,
            unsafe_allow_html=True,
        )

is_projected = mode.startswith("Projected")

# Select target groups based on mode
if is_projected:
    target_groups = []
    for g in groups:
        dec = decisions_map.get(g.group_id)
        if dec and dec["status"] == "approved":
            target_groups.append(g)
        elif (not dec or dec["status"] == "pending") and g.band == "High":
            target_groups.append(g)
else:
    target_groups = [group_map[gid] for gid in approved_group_ids if gid in group_map]

if not target_groups and not is_projected:
    empty_state(
        icon="scale",
        title="No Groups Approved Yet",
        message="No duplicate candidate groups have been confirmed in the Review Workbench yet. You can approve groups in Page 4 or toggle 'Projected Impact' above.",
    )
    if st.button("Open Review Workbench", icon=":material/fact_check:", type="primary"):
        st.switch_page("pages/4_Review.py")
    st.stop()

# Compute Canonical Consolidation & Impact Report
with st.spinner("Consolidating catalogue and computing impact metrics..."):
    canonical_products, _ = consolidate_catalogue(df_std, target_groups)
    impact = compute_impact_report(df_std, canonical_products, is_projected=is_projected)

# 2. Top KPI Cards Strip
k1, k2, k3, k4 = st.columns(4)
with k1:
    kpi_card(
        "Catalogue Consolidation",
        f"{impact.total_products_after:,}",
        delta=f"-{impact.duplicates_removed:,} Duplicates",
        delta_direction="up",
        icon="package",
        tone="brand",
        help_text=f"Listings reduced from {impact.total_listings_before:,} down to {impact.total_products_after:,} unique products",
    )
with k2:
    kpi_card(
        "Duplicate Fragmentation Rate",
        f"{impact.duplicate_rate:.1%}",
        delta=f"-{impact.duplicates_removed / impact.total_listings_before:.1%}",
        delta_direction="down",
        icon="trending_down",
        tone="ok",
        help_text="Proportion of catalogue listings identified as fragmented redundant duplicates",
    )
with k3:
    kpi_card(
        "Consolidated Sales Entities",
        f"{impact.products_with_consolidated_sales:,}",
        delta="Multi-seller",
        delta_direction="neutral",
        icon="store",
        tone="accent",
        help_text="Number of distinct products whose sales were successfully pooled from 2+ sellers",
    )
with k4:
    kpi_card(
        "Consolidated Sales Units (30d)",
        f"{impact.total_sales_units_consolidated:,}",
        delta=f"₹{impact.total_revenue_consolidated:,.0f}",
        icon="indian_rupee",
        tone="ok",
        help_text="Total unit volume and estimated revenue brought together under unified canonical items",
    )

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# 3. Visualizations Row 1: Catalogue Reduction & Rank Shift Bump Chart
c_left, c_right = st.columns([1, 1.4])

with c_left:
    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 2px;">Catalogue Reduction Comparison</div>
            <div style="font-size: 0.75rem; color: var(--muted); margin-bottom: 8px;">Total raw listings ingested vs canonical deduped product entities</div>
            """,
            unsafe_allow_html=True,
        )

        df_bars = pd.DataFrame(
            [
                {
                    "Stage": "Raw Feed Listings",
                    "Count": impact.total_listings_before,
                    "Color": "#94A3B8",
                },
                {
                    "Stage": "Consolidated Products",
                    "Count": impact.total_products_after,
                    "Color": "#4F46E5",
                },
            ]
        )
        fig_bars = px.bar(
            df_bars,
            x="Stage",
            y="Count",
            text="Count",
            color="Stage",
            color_discrete_map={"Raw Feed Listings": "#94A3B8", "Consolidated Products": "#4F46E5"},
        )
        fig_bars.update_layout(
            margin=dict(l=0, r=20, t=10, b=10),
            height=280,
            showlegend=False,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", size=11),
            yaxis=dict(title="Items Count", showgrid=True, gridcolor="#E6E8F0"),
            xaxis=dict(title=""),
        )
        st.plotly_chart(fig_bars, width="stretch", config={"displayModeBar": False})

with c_right:
    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 2px;">Sales Rank Shift (Pre- vs Post-Consolidation)</div>
            <div style="font-size: 0.75rem; color: var(--muted); margin-bottom: 8px;">Top products whose rank jumped after multi-seller sales consolidation</div>
            """,
            unsafe_allow_html=True,
        )

        shifts = impact.top_rank_shifts[:8]
        if shifts:
            fig_bump = go.Figure()

            for s in shifts:
                # Rank 1 is top, so invert or show before vs after
                label = f"{s.canonical_title[:28]}..."
                fig_bump.add_trace(
                    go.Scatter(
                        x=["Fragmented (Before)", "Consolidated (After)"],
                        y=[s.rank_before, s.rank_after],
                        mode="lines+markers+text",
                        name=label,
                        text=[f"#{s.rank_before}", f"#{s.rank_after}"],
                        textposition=["middle left", "middle right"],
                        line=dict(width=2.5),
                        marker=dict(size=8),
                    )
                )

            fig_bump.update_layout(
                margin=dict(l=10, r=40, t=10, b=10),
                height=280,
                showlegend=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", size=11),
                yaxis=dict(
                    title="Sales Rank (Lower is Higher)",
                    autorange="reversed",
                    showgrid=True,
                    gridcolor="#E6E8F0",
                ),
            )
            st.plotly_chart(fig_bump, width="stretch", config={"displayModeBar": False})
        else:
            st.info("No multi-seller sales rank shifts recorded yet.")

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# 4. Visualizations Row 2: Seller & Category Breakdown
c_sec1, c_sec2 = st.columns(2)

with c_sec1:
    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 2px;">Duplicate Proportions by Seller Storefront</div>
            <div style="font-size: 0.75rem; color: var(--muted); margin-bottom: 8px;">Percentage of listings identified as duplicates across competing sellers</div>
            """,
            unsafe_allow_html=True,
        )

        seller_df = pd.DataFrame([vars(s) for s in impact.seller_breakdown])
        if not seller_df.empty:
            seller_df["Duplicate %"] = seller_df["duplicate_rate"] * 100.0
            fig_seller = px.bar(
                seller_df.sort_values(by="Duplicate %", ascending=True),
                x="Duplicate %",
                y="seller_name",
                orientation="h",
                color="Duplicate %",
                color_continuous_scale="Tealgrn",
                text=seller_df.sort_values(by="Duplicate %", ascending=True)["Duplicate %"].apply(
                    lambda x: f"{x:.1f}%"
                ),
            )
            fig_seller.update_layout(
                margin=dict(l=0, r=20, t=10, b=10),
                height=280,
                coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", size=11),
                xaxis=dict(title="% Duplicate Listings", showgrid=True, gridcolor="#E6E8F0"),
                yaxis=dict(title=""),
            )
            st.plotly_chart(fig_seller, width="stretch", config={"displayModeBar": False})

with c_sec2:
    with st.container(border=True):
        st.markdown(
            """
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 2px;">Duplicate Consolidation by Category</div>
            <div style="font-size: 0.75rem; color: var(--muted); margin-bottom: 8px;">Redundant product reduction percentage by marketplace category</div>
            """,
            unsafe_allow_html=True,
        )

        cat_df = pd.DataFrame([vars(c) for c in impact.category_breakdown])
        if not cat_df.empty:
            cat_df["Clean Category"] = cat_df["category"].apply(
                lambda x: str(x).split(">")[-1].strip()
            )
            fig_cat = px.bar(
                cat_df.sort_values(by="reduction_pct", ascending=True),
                x="reduction_pct",
                y="Clean Category",
                orientation="h",
                color="reduction_pct",
                color_continuous_scale="Purples",
                text=cat_df.sort_values(by="reduction_pct", ascending=True)["reduction_pct"].apply(
                    lambda x: f"{x:.1f}%"
                ),
            )
            fig_cat.update_layout(
                margin=dict(l=0, r=20, t=10, b=10),
                height=280,
                coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", size=11),
                xaxis=dict(
                    title="% Redundant Listings Removed", showgrid=True, gridcolor="#E6E8F0"
                ),
                yaxis=dict(title=""),
            )
            st.plotly_chart(fig_cat, width="stretch", config={"displayModeBar": False})

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# 5. Export Actions
st.markdown("##### Export Consolidated Reports")
exp1, exp2 = st.columns(2)

# Build mapping dataframe
mapping_rows = []
for p in canonical_products:
    for lid in p.member_listing_ids:
        mapping_rows.append(
            {
                "listing_id": lid,
                "canonical_product_id": p.canonical_product_id,
                "group_id": p.group_id,
                "canonical_title": p.canonical_title,
                "brand": p.brand,
                "category": p.category,
                "total_units_sold_30d": p.total_units_sold_30d,
            }
        )
df_map = pd.DataFrame(mapping_rows)

with exp1:
    st.download_button(
        label="Download Listing-to-Product Mapping CSV",
        icon=":material/download:",
        data=df_map.to_csv(index=False).encode("utf-8"),
        file_name="listing_product_mapping.csv",
        mime="text/csv",
        width="stretch",
    )

with exp2:
    # Summary JSON / CSV
    summary_data = pd.DataFrame([impact.to_dict()])
    st.download_button(
        label="Download Executive Impact Metrics JSON",
        icon=":material/download:",
        data=summary_data.to_json(orient="records", indent=2).encode("utf-8"),
        file_name="catalogue_impact_summary.json",
        mime="application/json",
        width="stretch",
    )
