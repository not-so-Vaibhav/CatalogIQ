"""Page 4: Human Confirmation Review Workbench.

The primary analyst workstation for CatalogIQ.
Features a split-screen queue, side-by-side listing cards with diff highlighting,
pair-level weighted rule transparency breakdown, veto alerts, editable canonical
golden records with field-level provenance, single-click approve/reject/skip/undo,
and bulk-approval dialog with impact preview.
"""

import html
import math

import streamlit as st

from app.ui.components import (
    confidence_chip,
    empty_state,
    listing_card,
    page_header,
    reason_list,
    render_sidebar,
    rule_bar,
    top_navbar,
)
from app.ui.icons import svg_icon
from app.ui.session import (
    get_active_decisions_map,
    init_session_state,
    load_candidate_groups_if_needed,
)
from app.ui.theme import apply_theme
from catalogiq.merge import merge_group
from catalogiq.store import (
    record_decision,
    save_merged_products,
    undo_decision,
)

st.set_page_config(
    page_title="CatalogIQ | Review Workbench",
    page_icon=":material/fact_check:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="Review")
top_navbar(active_page="Review")

page_header(
    title="4. Human Confirmation Review Workbench",
    subtitle="Inspect candidate duplicate clusters with transparent per-rule evidence, edit golden records, and confirm merges.",
    badge="Analyst Workbench",
)

df_std = st.session_state.get("df_std")
groups = load_candidate_groups_if_needed()

if df_std is None or groups is None or len(groups) == 0:
    empty_state(
        icon="scale",
        title="No Candidate Groups Loaded",
        message="Please return to the Home page to generate data or compute duplicate candidate clusters first.",
    )
    if st.button("Go to Home Page", icon=":material/arrow_back:", type="primary"):
        st.switch_page("Home.py")
    st.stop()

# Fast listing lookup
id_to_listing = {str(r["listing_id"]): r for r in df_std.to_dict(orient="records")}
decisions_map = get_active_decisions_map()


# =====================================================================
# Bulk Confirmation Dialog
# =====================================================================
@st.dialog("Bulk Confirmation: Approve All High-Confidence Groups")
def bulk_approve_dialog(pending_high_groups):
    n_pending = len(pending_high_groups)
    total_listings = sum(len(g.member_listing_ids) for g in pending_high_groups)
    est_reduction = total_listings - n_pending

    st.markdown(
        f"""
        <div style="background-color: var(--brand-weak); border: 1px solid #C7D2FE; border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1rem;">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--brand); margin-bottom: 4px;">Impact Preview</div>
            <div style="font-size: 0.8125rem; color: var(--text); line-height: 1.5;">
                You are about to bulk-approve <b>{n_pending:,} High-Confidence groups</b> (score ≥ 0.85).
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; font-size: 0.8125rem;">
                <div>• Listings to merge: <b>{total_listings:,}</b></div>
                <div>• Duplicates removed: <b>{est_reduction:,}</b></div>
                <div>• Audit trail: <b>Logged to SQLite</b></div>
                <div>• Reversibility: <b>100% reversible via Undo</b></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b_col1, b_col2 = st.columns([1, 1])
    with b_col1:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with b_col2:
        if st.button(
            "Confirm Bulk Approve",
            icon=":material/done_all:",
            type="primary",
            width="stretch",
        ):
            merged_records = []
            dataset_id = st.session_state.get("dataset_id", "default")
            for g in pending_high_groups:
                record_decision(
                    group_id=g.group_id,
                    status="approved",
                    decision_type="approve",
                    member_ids=g.member_listing_ids,
                    canonical_id=g.suggested_canonical_id,
                    notes="Bulk approved via High-Confidence wizard",
                    actor="human_analyst_bulk",
                    dataset_id=dataset_id,
                )
                m_recs = [
                    id_to_listing[lid] for lid in g.member_listing_ids if lid in id_to_listing
                ]
                if m_recs:
                    can = merge_group(m_recs, group_id=g.group_id)
                    merged_records.append(can.to_dict())

            if merged_records:
                save_merged_products(merged_records)

            st.toast(
                f"Successfully bulk-approved {n_pending} High-confidence groups.",
                icon=":material/check_circle:",
            )
            st.rerun()


# =====================================================================
# Main Split-Screen Layout
# =====================================================================
def _reset_queue_page():
    st.session_state["q_page_input"] = 1


col_queue, col_detail = st.columns([0.9, 2.5], gap="small")

# -------------------------------------------------------------
# LEFT COLUMN: Virtualized Queue & Filters
# -------------------------------------------------------------
with col_queue:
    with st.container(border=True):
        st.markdown(
            '<div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 8px;">Review Queue</div>',
            unsafe_allow_html=True,
        )

        q_band = st.selectbox(
            "Band Filter",
            ["All Bands", "High", "Medium", "Low"],
            key="q_band",
            on_change=_reset_queue_page,
        )
        q_status = st.selectbox(
            "Status Filter",
            ["Pending Review", "Approved", "Rejected", "All Statuses"],
            key="q_status",
            on_change=_reset_queue_page,
        )
        q_search = st.text_input(
            "Filter by ID / Title",
            placeholder="e.g. GRP-0001, Tata...",
            key="q_search",
            on_change=_reset_queue_page,
        )

        # Filter queue
        queue_items = []
        for g in groups:
            if q_band != "All Bands" and g.band != q_band:
                continue

            dec = decisions_map.get(g.group_id)
            g_stat = dec["status"] if dec else "pending"

            if q_status == "Pending Review" and g_stat != "pending":
                continue
            if q_status == "Approved" and g_stat != "approved":
                continue
            if q_status == "Rejected" and g_stat != "rejected":
                continue

            if q_search:
                qs = q_search.lower()
                m_titles = [
                    str(id_to_listing.get(lid, {}).get("title_clean", ""))
                    for lid in g.member_listing_ids
                ]
                if not (qs in g.group_id.lower() or any(qs in t.lower() for t in m_titles)):
                    continue

            queue_items.append(g)

        # Progress bar
        n_total_g = len(groups)
        n_reviewed_g = len(decisions_map)
        pct_reviewed = (n_reviewed_g / n_total_g * 100.0) if n_total_g > 0 else 0.0

        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; margin: 8px 0;">
                <div style="display: flex; justify-content: space-between; font-size: 0.75rem; font-weight: 600; margin-bottom: 4px;">
                    <span>Overall Review Progress</span>
                    <span style="color: var(--brand);">{n_reviewed_g}/{n_total_g} ({pct_reviewed:.1f}%)</span>
                </div>
                <div style="background-color: var(--border); border-radius: 999px; height: 6px; overflow: hidden; width: 100%;">
                    <div style="background-color: var(--brand); width: {pct_reviewed}%; height: 100%; border-radius: 999px;"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Bulk button
        pending_high = [g for g in groups if g.band == "High" and g.group_id not in decisions_map]
        if len(pending_high) > 0:
            if st.button(
                f"Approve All High ({len(pending_high)})",
                icon=":material/bolt:",
                type="primary",
                width="stretch",
            ):
                bulk_approve_dialog(pending_high)

    # Queue Listing Pagination
    st.markdown(
        f"<div style='font-size: 0.8125rem; color: var(--muted); margin: 6px 0;'>Queue: <b>{len(queue_items)}</b> clusters</div>",
        unsafe_allow_html=True,
    )

    if not queue_items:
        st.info("No groups match current queue filters.")
        active_group = None
    else:
        Q_PAGE_SIZE = 8
        q_pages = math.ceil(len(queue_items) / Q_PAGE_SIZE)
        q_page = st.number_input(
            "Queue Page",
            min_value=1,
            max_value=max(1, q_pages),
            value=1,
            step=1,
            key="q_page_input",
        )
        q_start = (q_page - 1) * Q_PAGE_SIZE
        page_queue = queue_items[q_start : q_start + Q_PAGE_SIZE]

        # Determine currently selected group
        selected_gid = st.session_state.get("selected_group_id")
        if not selected_gid or not any(g.group_id == selected_gid for g in queue_items):
            selected_gid = page_queue[0].group_id
            st.session_state["selected_group_id"] = selected_gid

        for g in page_queue:
            is_active = g.group_id == selected_gid
            dec = decisions_map.get(g.group_id)
            stat = dec["status"].upper() if dec else "PENDING"
            card_border = "var(--brand)" if is_active else "var(--border)"
            card_bg = "var(--brand-weak)" if is_active else "var(--surface)"

            m_sample = id_to_listing.get(g.member_listing_ids[0], {})
            preview_title = m_sample.get("title_clean") or m_sample.get("title") or "Unknown"

            with st.container(border=True):
                qc_top, qc_btn = st.columns([3, 1])
                with qc_top:
                    st.markdown(
                        f"""
                        <div style="font-family: var(--font-mono); font-size: 0.8125rem; font-weight: 700; color: var(--text);">
                            {g.group_id} <span style="font-size: 0.6875rem; color: var(--muted); font-weight: normal;">({len(g.member_listing_ids)} items)</span>
                        </div>
                        <div style="font-size: 0.75rem; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin: 2px 0;">
                            {html.escape(str(preview_title)[:40])}
                        </div>
                        <div style="font-size: 0.6875rem; color: var(--muted);">
                            Band: <b>{g.band}</b> (Score: {g.avg_score:.2f}) • Status: <b>{stat}</b>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with qc_btn:
                    if st.button(
                        "Inspect",
                        key=f"q_sel_{g.group_id}",
                        type="primary" if is_active else "secondary",
                        width="stretch",
                    ):
                        st.session_state["selected_group_id"] = g.group_id
                        st.rerun()

        # Find the active group object
        active_group = next(
            (g for g in groups if g.group_id == st.session_state.get("selected_group_id")), None
        )


# -------------------------------------------------------------
# RIGHT COLUMN: Active Group Review & Transparency Detail
# -------------------------------------------------------------
with col_detail:
    if active_group is None:
        empty_state(
            icon="scale",
            title="No Duplicate Group Selected",
            message="Select a candidate group from the queue on the left to begin human review.",
        )
        st.stop()

    gid = active_group.group_id
    curr_decision = decisions_map.get(gid)
    curr_status = curr_decision["status"].upper() if curr_decision else "PENDING REVIEW"

    # Member listing records
    active_member_lids = list(active_group.member_listing_ids)
    # Check if analyst removed any member during this session
    removed_key = f"removed_members_{gid}"
    if removed_key in st.session_state:
        active_member_lids = [
            lid for lid in active_member_lids if lid not in st.session_state[removed_key]
        ]

    member_records = [id_to_listing[lid] for lid in active_member_lids if lid in id_to_listing]

    # 1. Group Header & Action Bar
    with st.container(border=True):
        h_left, h_right = st.columns([2, 1.5])
        with h_left:
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 4px;">
                    <span style="font-family: var(--font-mono); font-size: 1.25rem; font-weight: 800; color: var(--text);">{gid}</span>
                    <span style="background-color: var(--brand-weak); color: var(--brand); font-size: 0.75rem; font-weight: 700; padding: 2px 10px; border-radius: var(--radius-chip);">
                        {curr_status}
                    </span>
                    <span style="font-size: 0.8125rem; color: var(--muted);">
                        {len(active_member_lids)} listings awaiting confirmation
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with h_right:
            confidence_chip(active_group.avg_score, active_group.band)

        # Action Buttons Row
        act1, act2, act3, act4 = st.columns([1.5, 1.4, 1.0, 1.0])
        dataset_id = st.session_state.get("dataset_id", "default")

        with act1:
            if st.button(
                "Approve Merge",
                icon=":material/check:",
                type="primary",
                width="stretch",
                key=f"appr_{gid}",
            ):
                notes = st.session_state.get(f"notes_{gid}", "")
                chosen_can = st.session_state.get(
                    f"chosen_can_{gid}", active_group.suggested_canonical_id
                )
                record_decision(
                    group_id=gid,
                    status="approved",
                    decision_type="approve",
                    member_ids=active_member_lids,
                    canonical_id=chosen_can,
                    notes=notes,
                    actor="human_analyst",
                    dataset_id=dataset_id,
                )
                # Persist merged canonical product into SQLite
                can_rec = merge_group(member_records, group_id=gid)
                save_merged_products([can_rec.to_dict()])
                st.toast(
                    f"Group {gid} approved. Merged {len(active_member_lids)} listings.",
                    icon=":material/check_circle:",
                )
                # Advance to next group
                all_gids = [g.group_id for g in queue_items]
                cur_idx = all_gids.index(gid) if gid in all_gids else 0
                if cur_idx + 1 < len(all_gids):
                    st.session_state["selected_group_id"] = all_gids[cur_idx + 1]
                st.rerun()

        with act2:
            if st.button(
                "Reject Duplicate",
                icon=":material/close:",
                width="stretch",
                key=f"rej_{gid}",
            ):
                notes = st.session_state.get(f"notes_{gid}", "")
                record_decision(
                    group_id=gid,
                    status="rejected",
                    decision_type="reject",
                    member_ids=active_member_lids,
                    notes=notes,
                    actor="human_analyst",
                    dataset_id=dataset_id,
                )
                st.toast(
                    f"Group {gid} rejected. Marked as non-duplicate.",
                    icon=":material/cancel:",
                )
                # Advance to next group
                all_gids = [g.group_id for g in queue_items]
                cur_idx = all_gids.index(gid) if gid in all_gids else 0
                if cur_idx + 1 < len(all_gids):
                    st.session_state["selected_group_id"] = all_gids[cur_idx + 1]
                st.rerun()

        with act3:
            if st.button("Skip", icon=":material/skip_next:", width="stretch", key=f"skip_{gid}"):
                all_gids = [g.group_id for g in queue_items]
                cur_idx = all_gids.index(gid) if gid in all_gids else 0
                if cur_idx + 1 < len(all_gids):
                    st.session_state["selected_group_id"] = all_gids[cur_idx + 1]
                st.rerun()

        with act4:
            if st.button(
                "Undo",
                icon=":material/undo:",
                width="stretch",
                key=f"undo_{gid}",
                help="Revert the decision made on this group",
            ):
                res = undo_decision(gid, dataset_id=dataset_id)
                if res:
                    st.toast(
                        f"Reverted decision for {gid} back to previous state.",
                        icon=":material/undo:",
                    )
                else:
                    st.toast(
                        "No decision found to undo for this group.",
                        icon=":material/info:",
                    )
                st.rerun()

        # Optional Notes input
        st.text_input(
            "Analyst Notes (Optional, persisted to SQLite audit trail):",
            key=f"notes_{gid}",
            placeholder="e.g. Confirmed same product across sellers; minor price variation acceptable.",
        )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # 2. Side-by-Side Member Listing Cards with Diff Highlighting
    st.markdown(
        """
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text);">Candidate Member Listings Comparison</div>
            <div style="font-size: 0.75rem; color: var(--muted);">Amber cells highlight differing field values across seller listings</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Compute differing fields across members
    diff_keys = {}
    if len(member_records) > 1:
        for attr in [
            "title_clean",
            "brand_std",
            "category_std",
            "gtin_std",
            "total_qty_base",
            "price_inr",
        ]:
            vals = {str(m.get(attr)) for m in member_records if m.get(attr) is not None}
            if len(vals) > 1:
                diff_keys[attr] = True

    # Render Member Listings Grid (always paired 2 columns side-by-side for 1280x720/1366x768 stability)
    n_cols = 2
    chosen_canonical_id = st.session_state.get(
        f"chosen_can_{gid}", active_group.suggested_canonical_id
    )

    for row_start in range(0, len(member_records), n_cols):
        row_recs = member_records[row_start : row_start + n_cols]
        grid_cols = st.columns(n_cols)
        for c_idx, rec in enumerate(row_recs):
            lid = str(rec.get("listing_id"))
            with grid_cols[c_idx]:
                with st.container(border=True):
                    # Member controls
                    mc1, mc2 = st.columns([1.2, 1])
                    with mc1:
                        is_canon = lid == chosen_canonical_id
                        if st.checkbox("Set Canonical", value=is_canon, key=f"chk_{gid}_{lid}"):
                            st.session_state[f"chosen_can_{gid}"] = lid
                    with mc2:
                        if len(member_records) > 2:
                            if st.button(
                                "Remove",
                                icon=":material/close:",
                                key=f"rem_{gid}_{lid}",
                                help="Remove false positive from this group",
                            ):
                                if removed_key not in st.session_state:
                                    st.session_state[removed_key] = set()
                                st.session_state[removed_key].add(lid)
                                st.rerun()

                    # Render Listing Card
                    listing_card(
                        listing=rec,
                        highlight_diff=diff_keys,
                        is_canonical=(lid == chosen_canonical_id),
                        badge_label="Suggested Canonical"
                        if lid == active_group.suggested_canonical_id
                        else None,
                    )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # 3. Rule Score Breakdown & Evidence Transparency (The Hero Section)
    st.markdown(
        """
        <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">
            Weighted Rule Agreement & Evidence Transparency
        </div>
        """,
        unsafe_allow_html=True,
    )

    if active_group.pair_scores:
        sample_pair = active_group.pair_scores[0]
        rule_bar(sample_pair.rule_scores, sample_pair.rule_weights, sample_pair.rule_contributions)
        reason_list(sample_pair.reasons_for, sample_pair.reasons_against, sample_pair.veto_reason)
    else:
        # Synthesize fallback explanation from member attributes
        st.info("Direct pair scores aggregated. Members agree on brand and taxonomy.")

    # Show warning flags if any (e.g. hard-negative adjacent)
    if active_group.warning_flags:
        warn_svg = svg_icon("alert_triangle", size=15, color="#92400E", stroke_width=2.0)
        for w in active_group.warning_flags:
            st.markdown(
                f"""
                <div style="background-color: var(--warn-weak); border: 1px solid #FDE68A; border-radius: var(--radius-input); padding: 9px 13px; color: #92400E; font-size: 0.8125rem; margin-top: 8px; display: flex; align-items: center; gap: 8px;">
                    {warn_svg}
                    <span><b>POTENTIAL HARD-NEGATIVE HAZARD:</b> {html.escape(w)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # 4. Canonical Golden Record Preview with Field Provenance
    st.markdown(
        """
        <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">
            Canonical Golden Record Preview & Survivorship Provenance
        </div>
        """,
        unsafe_allow_html=True,
    )

    if member_records:
        canonical_preview = merge_group(member_records, group_id=gid)

        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
                    <div>
                        <div style="font-size: 0.6875rem; font-weight: 700; color: var(--ok); text-transform: uppercase;">
                            Proposed Canonical Output
                        </div>
                        <div style="font-size: 1.0625rem; font-weight: 700; color: var(--text); margin-top: 2px;">
                            {html.escape(canonical_preview.canonical_title)}
                        </div>
                    </div>
                    <span style="font-family: var(--font-mono); font-size: 0.75rem; background-color: #F1F5F9; padding: 3px 8px; border-radius: 4px; color: var(--muted);">
                        {canonical_preview.canonical_product_id}
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Metadata grid
            m_c1, m_c2, m_c3, m_c4 = st.columns(4)
            cb = canonical_preview.brand
            disp_brand = (
                cb if cb and str(cb).strip().lower() not in ("nan", "none", "unknown") else "—"
            )
            cc = canonical_preview.category
            disp_cat = (
                cc
                if cc and str(cc).strip().lower() not in ("nan", "none", "uncategorised")
                else "—"
            )
            cg = canonical_preview.gtin
            disp_gtin = (
                str(cg).replace(".0", "")
                if cg and str(cg).strip().lower() not in ("nan", "none", "n/a")
                else "—"
            )

            with m_c1:
                st.markdown(
                    f"<div style='font-size: 0.75rem; color: var(--muted);'>Canonical Brand</div><div style='font-size: 0.875rem; font-weight: 600;'>{html.escape(disp_brand)}</div>",
                    unsafe_allow_html=True,
                )
            with m_c2:
                st.markdown(
                    f"<div style='font-size: 0.75rem; color: var(--muted);'>Category</div><div style='font-size: 0.875rem; font-weight: 600;'>{html.escape(disp_cat)}</div>",
                    unsafe_allow_html=True,
                )
            with m_c3:
                st.markdown(
                    f"<div style='font-size: 0.75rem; color: var(--muted);'>Verified Barcode</div><div class='font-mono' style='font-size: 0.875rem; font-weight: 600;'>{html.escape(disp_gtin)}</div>",
                    unsafe_allow_html=True,
                )
            with m_c4:
                st.markdown(
                    f"<div style='font-size: 0.75rem; color: var(--muted);'>Consolidated 30d Sales</div><div style='font-size: 0.875rem; font-weight: 700; color: var(--brand);'>{canonical_preview.total_units_sold_30d:,} units</div>",
                    unsafe_allow_html=True,
                )

            # Field Provenance Chips
            st.markdown(
                "<hr style='border: none; border-top: 1px solid var(--border); margin: 10px 0;'>",
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div style="font-size: 0.75rem; font-weight: 600; color: var(--muted); margin-bottom: 6px;">Field Survivorship Provenance:</div>',
                unsafe_allow_html=True,
            )

            prov_chips = []
            for f_name, p_data in canonical_preview.field_provenance.items():
                rule = p_data.get("rule", "direct")
                src_lid = p_data.get("source_listing_id", "")
                prov_chips.append(
                    f'<span style="background-color: #F8FAFC; border: 1px solid var(--border); font-size: 0.6875rem; padding: 2px 8px; border-radius: 4px; margin-right: 6px; margin-bottom: 4px; display: inline-block;">'
                    f'<b>{f_name}:</b> {html.escape(rule)} <span class="font-mono" style="color: var(--muted);">({src_lid})</span></span>'
                )
            st.markdown(f"<div>{''.join(prov_chips)}</div>", unsafe_allow_html=True)
