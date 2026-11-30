"""Page 3: Candidate Duplicate Groups.

Filterable list of algorithmic duplicate clusters awaiting human confirmation.
Allows sorting by confidence, size, and category with both visual card and dense table views.
"""

import html
import math

import pandas as pd
import streamlit as st

from app.ui.components import (
    confidence_chip,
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

st.set_page_config(
    page_title="CatalogIQ | Duplicate Groups",
    page_icon=":material/layers:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="Groups")
top_navbar(active_page="Groups")

page_header(
    title="3. Candidate Duplicate Groups",
    subtitle="Clustered multi-seller listings proposing duplicate product entities, partitioned by confidence bands.",
    badge="Clustered Feed",
)

df_std = st.session_state.get("df_std")
groups = load_candidate_groups_if_needed()

if df_std is None or groups is None or len(groups) == 0:
    empty_state(
        icon="layers",
        title="No Candidate Groups Found",
        message="Please return to the Home page and generate data or run the duplicate clustering engine.",
    )
    if st.button("Go to Home Page", icon=":material/arrow_back:", type="primary"):
        st.switch_page("Home.py")
    st.stop()

# 1. High-Level KPI Metric Strip
n_total_groups = len(groups)
n_high = sum(1 for g in groups if g.band == "High")
n_med = sum(1 for g in groups if g.band == "Medium")
n_low = sum(1 for g in groups if g.band == "Low")
total_listings_in_groups = sum(len(g.member_listing_ids) for g in groups)

decisions_map = get_active_decisions_map()
n_approved = sum(1 for d in decisions_map.values() if d.get("status") == "approved")
n_rejected = sum(1 for d in decisions_map.values() if d.get("status") == "rejected")
n_reviewed = len(decisions_map)

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    kpi_card(
        "Candidate Groups",
        f"{n_total_groups:,}",
        delta=f"{total_listings_in_groups:,} Listings",
        icon="layers",
        tone="brand",
    )
with k2:
    kpi_card("High Confidence", f"{n_high:,}", delta=f"{n_high / n_total_groups:.1%}", icon="check_circle", tone="ok")
with k3:
    kpi_card("Medium Confidence", f"{n_med:,}", delta=f"{n_med / n_total_groups:.1%}", delta_direction="neutral", icon="alert_triangle", tone="warn")
with k4:
    kpi_card("Low Confidence", f"{n_low:,}", delta=f"{n_low / n_total_groups:.1%}", delta_direction="down", icon="shield_alert", tone="bad")
with k5:
    kpi_card(
        "Reviewed Decisions",
        f"{n_reviewed:,}",
        delta=f"{n_approved} Appr / {n_rejected} Rej",
        delta_direction="neutral",
        icon="scale",
        tone="accent",
    )

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# Build fast listing metadata lookup
id_to_listing = {str(r["listing_id"]): r for r in df_std.to_dict(orient="records")}

# 2. Filters & View Controls
with st.container(border=True):
    fc1, fc2, fc3, fc4 = st.columns([1.5, 1.5, 2, 2.5])

    with fc1:
        band_options = ["All Bands", "High", "Medium", "Low"]
        selected_band = st.selectbox("Confidence Band", band_options)

    with fc2:
        status_options = ["All Statuses", "Pending Review", "Approved", "Rejected"]
        selected_status = st.selectbox("Review Status", status_options)

    with fc3:
        all_cats = ["All Categories"] + sorted(
            list({str(r.get("category_std") or "Uncategorised") for r in id_to_listing.values()})
        )
        selected_cat = st.selectbox("Filter Category", all_cats)

    with fc4:
        search_query = st.text_input(
            "Search Group ID, Listing ID or Title", placeholder="e.g. GRP-0001, Tata Salt, LST-..."
        )

    sc1, sc2 = st.columns([2, 1])
    with sc1:
        sort_by = st.selectbox(
            "Sort Order",
            [
                "Confidence Score (High to Low)",
                "Confidence Score (Low to High)",
                "Cluster Size (Largest First)",
                "Group ID (Ascending)",
            ],
        )
    with sc2:
        view_mode = st.radio("Display View", ["Cards View", "Dense Table View"], horizontal=True)

# 3. Filter Candidates
filtered_groups = []
for g in groups:
    # Band filter
    if selected_band != "All Bands" and g.band != selected_band:
        continue

    # Status filter
    dec = decisions_map.get(g.group_id)
    g_status = dec["status"] if dec else "pending"
    if selected_status == "Pending Review" and g_status != "pending":
        continue
    if selected_status == "Approved" and g_status != "approved":
        continue
    if selected_status == "Rejected" and g_status != "rejected":
        continue

    # Category filter
    members = [id_to_listing.get(lid) for lid in g.member_listing_ids if lid in id_to_listing]
    cats = {str(m.get("category_std")) for m in members if m}
    if selected_cat != "All Categories" and selected_cat not in cats:
        continue

    # Search filter
    if search_query:
        sq = search_query.lower()
        match_id = sq in g.group_id.lower() or any(
            sq in lid.lower() for lid in g.member_listing_ids
        )
        match_title = any(sq in str(m.get("title_clean", "")).lower() for m in members if m)
        match_brand = any(sq in str(m.get("brand_std", "")).lower() for m in members if m)
        if not (match_id or match_title or match_brand):
            continue

    filtered_groups.append(g)

# Sorting
if sort_by == "Confidence Score (High to Low)":
    filtered_groups.sort(key=lambda x: -x.avg_score)
elif sort_by == "Confidence Score (Low to High)":
    filtered_groups.sort(key=lambda x: x.avg_score)
elif sort_by == "Cluster Size (Largest First)":
    filtered_groups.sort(key=lambda x: -len(x.member_listing_ids))
else:
    filtered_groups.sort(key=lambda x: x.group_id)

st.markdown(
    f"<div style='font-size: 0.875rem; color: var(--muted); margin: 0.5rem 0 1rem 0;'>Showing <b>{len(filtered_groups):,}</b> of {n_total_groups:,} duplicate clusters</div>",
    unsafe_allow_html=True,
)

if not filtered_groups:
    empty_state(
        icon="search",
        title="No Groups Match Current Filters",
        message="Try adjusting your band, status, or search filters to view candidate clusters.",
    )
    st.stop()

# 4. Render Views
if view_mode == "Dense Table View":
    table_rows = []
    for g in filtered_groups:
        dec = decisions_map.get(g.group_id)
        stat = dec["status"].capitalize() if dec else "Pending"
        members = [id_to_listing.get(lid) for lid in g.member_listing_ids if lid in id_to_listing]
        rep_title = members[0].get("title_clean") if members else "N/A"
        rep_brand = members[0].get("brand_std") if members else "N/A"
        rep_cat = members[0].get("category_std") if members else "N/A"
        n_sellers = len({m.get("seller_name") or m.get("seller_id") for m in members if m})

        table_rows.append(
            {
                "Group ID": g.group_id,
                "Band": g.band,
                "Score": f"{g.avg_score:.2f}",
                "Members": len(g.member_listing_ids),
                "Sellers": n_sellers,
                "Brand": rep_brand,
                "Category": rep_cat,
                "Status": stat,
                "Title Preview": rep_title,
            }
        )
    df_table = pd.DataFrame(table_rows)
    st.dataframe(df_table, width="stretch", hide_index=True, height=450)

    # Direct action selector
    st.markdown("##### Open Group in Review Workbench")
    g_pick_col, btn_pick_col = st.columns([3, 1])
    with g_pick_col:
        selected_gid = st.selectbox(
            "Select Group to Review",
            options=[g.group_id for g in filtered_groups],
            format_func=lambda gid: (
                f"{gid} - {next((r['Title Preview'] for r in table_rows if r['Group ID'] == gid), '')[:60]}"
            ),
        )
    with btn_pick_col:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Review Group", icon=":material/fact_check:", type="primary", width="stretch"):
            st.session_state["selected_group_id"] = selected_gid
            st.switch_page("pages/4_Review.py")

else:
    # Cards View with Pagination
    PAGE_SIZE = 8
    total_pages = math.ceil(len(filtered_groups) / PAGE_SIZE)
    curr_page = st.number_input("Page", min_value=1, max_value=max(1, total_pages), value=1, step=1)
    start_idx = (curr_page - 1) * PAGE_SIZE
    page_groups = filtered_groups[start_idx : start_idx + PAGE_SIZE]

    for g in page_groups:
        dec = decisions_map.get(g.group_id)
        status_label = dec["status"].upper() if dec else "PENDING"
        if status_label == "APPROVED":
            status_style = "background-color: var(--ok-weak); color: var(--ok);"
        elif status_label == "REJECTED":
            status_style = "background-color: var(--bad-weak); color: var(--bad);"
        else:
            status_style = "background-color: #F1F5F9; color: var(--muted);"

        members = [id_to_listing.get(lid) for lid in g.member_listing_ids if lid in id_to_listing]
        sellers = list({str(m.get("seller_name") or m.get("seller_id")) for m in members if m})
        total_sales = sum(int(m.get("units_sold_30d", 0) or 0) for m in members if m)

        with st.container(border=True):
            hdr_left, hdr_right = st.columns([3, 1])
            with hdr_left:
                st.markdown(
                    f"""
                    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 4px;">
                        <span style="font-family: var(--font-mono); font-weight: 700; font-size: 1rem; color: var(--text);">{g.group_id}</span>
                        <span style="font-size: 0.6875rem; font-weight: 700; padding: 2px 8px; border-radius: var(--radius-chip); {status_style}">{status_label}</span>
                        <span style="background-color: var(--brand-weak); color: var(--brand); font-size: 0.75rem; font-weight: 600; padding: 2px 8px; border-radius: var(--radius-chip);">
                            {len(g.member_listing_ids)} Listings • {len(sellers)} Sellers
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with hdr_right:
                c_chip_col, btn_rev_col = st.columns([1, 1])
                with c_chip_col:
                    confidence_chip(g.avg_score, g.band)
                with btn_rev_col:
                    if st.button(
                        "Review →", key=f"btn_{g.group_id}", type="primary", width="stretch"
                    ):
                        st.session_state["selected_group_id"] = g.group_id
                        st.switch_page("pages/4_Review.py")

            # Listing previews list
            st.markdown(
                '<div style="font-size: 0.75rem; font-weight: 600; color: var(--muted); text-transform: uppercase; margin: 6px 0 4px 0;">Cluster Member Listings</div>',
                unsafe_allow_html=True,
            )
            for m in members:
                if not m:
                    continue
                lid = m.get("listing_id")
                raw_t = m.get("title_clean") or m.get("title")
                s_name = m.get("seller_name") or m.get("seller_id")
                p = m.get("price_inr")
                p_str = f"₹{p:,.2f}" if p else "N/A"
                gtin_str = m.get("gtin_std") or m.get("gtin") or "No Barcode"

                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; background-color: #F8FAFC; border-radius: 6px; padding: 6px 10px; margin-bottom: 4px; font-size: 0.8125rem;">
                        <div style="display: flex; align-items: center; gap: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                            <span style="font-family: var(--font-mono); color: var(--muted); font-size: 0.75rem;">{lid}</span>
                            <span style="font-weight: 500; color: var(--text);">{html.escape(str(raw_t)[:65])}</span>
                            <span style="color: var(--muted); font-size: 0.75rem;">({html.escape(str(s_name))})</span>
                        </div>
                        <div style="display: flex; align-items: center; gap: 12px; font-size: 0.75rem;">
                            <span class="font-mono" style="color: var(--muted);">{gtin_str}</span>
                            <span style="font-weight: 600; color: var(--text);">{p_str}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
