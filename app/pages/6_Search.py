"""Page 6: Hybrid Typo-Tolerant Search Engine.

Enables instant semantic and typo-tolerant search across the consolidated catalogue.
Displays canonical golden product cards, merged seller listing badges,
expandable source listings with provenance, and match score explanations.
"""

import html
import time

import pandas as pd
import streamlit as st

from app.ui.components import (
    empty_state,
    page_header,
    render_sidebar,
    top_navbar,
)
from app.ui.icons import svg_icon
from app.ui.session import (
    get_search_engine,
    init_session_state,
)
from app.ui.theme import apply_theme

st.set_page_config(
    page_title="CatalogIQ | Hybrid Search",
    page_icon=":material/search:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="Search")
top_navbar(active_page="Search")

page_header(
    title="6. Hybrid Typo-Tolerant Search Engine",
    subtitle="Query canonical deduplicated products with token highlighting, typo tolerance, and source seller breakdown.",
    badge="Consolidated Search",
)

df_std = st.session_state.get("df_std")
if df_std is None or len(df_std) == 0:
    empty_state(
        icon="search",
        title="No Catalogue Available for Search",
        message="Please return to the Home page and load or generate catalogue listings first.",
    )
    if st.button("Go to Home Page", icon=":material/arrow_back:", type="primary"):
        st.switch_page("Home.py")
    st.stop()

# Fast listing lookup
id_to_listing = {str(r["listing_id"]): r for r in df_std.to_dict(orient="records")}

# Initialize Search Engine over Consolidated Catalogue
with st.spinner("Initializing hybrid search index..."):
    engine = get_search_engine(projected=True)
    canonical_prods = engine.products

total_can = len(canonical_prods)
total_merged_listings = sum(p.member_count for p in canonical_prods if p.member_count > 1)
n_merged_prods = sum(1 for p in canonical_prods if p.member_count > 1)

# Index Status Header Pill
st.markdown(
    f"""
    <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 0.75rem 1.25rem; margin-bottom: 1.25rem; display: flex; justify-content: space-between; align-items: center; box-shadow: var(--shadow-sm);">
        <div style="display: flex; align-items: center; gap: 9px;">
            <span class="ciq-pulse-dot" style="width: 8px; height: 8px; border-radius: 50%; background-color: var(--ok); display: inline-block;"></span>
            <span style="font-size: 0.8125rem; font-weight: 600; color: var(--text);">Hybrid Search Index Active</span>
            <span style="font-size: 0.75rem; color: var(--muted);">(TF-IDF Cosine Similarity w=0.60 + RapidFuzz WRatio w=0.40)</span>
        </div>
        <div style="font-size: 0.8125rem; color: var(--muted); font-variant-numeric: tabular-nums;">
            <b>{total_can:,}</b> Canonical Products &middot; <b>{n_merged_prods:,}</b> Merged Entities ({total_merged_listings:,} Listings)
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 1. Viva Demo Queries Strip
st.markdown(
    '<div style="font-size: 0.75rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px;">Try Demo Queries (Testing Typo Tolerance & Multi-Seller Merging):</div>',
    unsafe_allow_html=True,
)

demo_queries = [
    "tat salt",
    "cadbury sillk",
    "surf matic powder",
    "galaxy 5g",
    "dettol original",
    "frooti mango",
]

cols_demo = st.columns(len(demo_queries))
for i, dq in enumerate(demo_queries):
    with cols_demo[i]:
        if st.button(dq, key=f"demo_q_{i}", width="stretch"):
            st.session_state["search_main_input"] = dq
            st.rerun()

# Main Search Input
query_input = st.text_input(
    "Search Products by Name, Brand, Taxonomy or Barcode",
    placeholder="e.g. tat salt, cadbury sillk, samsung, 500g powder...",
    key="search_main_input",
)

# 2. Search Filters Expander
with st.expander("Search Filters & Thresholds", icon=":material/tune:", expanded=False):
    f_col1, f_col2, f_col3, f_col4 = st.columns(4)

    all_brands = ["All Brands"] + sorted(list({str(p.brand) for p in canonical_prods if p.brand}))
    with f_col1:
        sel_brand = st.selectbox("Filter Brand", all_brands)

    all_cats = ["All Categories"] + sorted(
        list({str(p.category) for p in canonical_prods if p.category})
    )
    with f_col2:
        sel_cat = st.selectbox("Filter Category", all_cats)

    with f_col3:
        price_limit = st.slider(
            "Max Price (INR)", min_value=10, max_value=100000, value=100000, step=50
        )

    with f_col4:
        only_merged = st.checkbox("Only Show Merged Products (2+ Sellers)", value=False)

st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

# 3. Execute Search
brand_arg = None if sel_brand == "All Brands" else sel_brand
cat_arg = None if sel_cat == "All Categories" else sel_cat
max_p_arg = float(price_limit) if price_limit < 100000 else None

if not query_input.strip():
    # If no query, show top products by sales
    st.markdown(
        '<div style="font-size: 0.875rem; font-weight: 700; color: var(--text); margin-bottom: 10px;">Top Consolidated Products by Marketplace Sales Volume</div>',
        unsafe_allow_html=True,
    )
    top_products = sorted(canonical_prods, key=lambda p: -p.total_units_sold_30d)[:10]
    display_results = [
        type(
            "DummyResult",
            (),
            {
                "canonical_product": p,
                "hybrid_score": 1.0,
                "tfidf_score": 1.0,
                "fuzzy_score": 1.0,
                "highlighted_title": p.canonical_title,
                "matched_alias": None,
            },
        )()
        for p in top_products
    ]
else:
    t0 = time.perf_counter()
    raw_results = engine.search(
        query=query_input,
        brand_filter=brand_arg,
        category_filter=cat_arg,
        max_price=max_p_arg,
        limit=20,
    )
    t_elapsed = (time.perf_counter() - t0) * 1000.0

    if only_merged:
        display_results = [r for r in raw_results if r.canonical_product.member_count > 1]
    else:
        display_results = raw_results

    st.markdown(
        f"<div style='font-size: 0.8125rem; color: var(--muted); margin-bottom: 12px;'>Found <b>{len(display_results)}</b> results in <b>{t_elapsed:.1f}ms</b></div>",
        unsafe_allow_html=True,
    )

if not display_results:
    empty_state(
        icon="search",
        title="No Products Match Your Query",
        message=f"No results found for '{query_input}'. Try a broader query or clearing filters.",
    )
    st.stop()

# 4. Render Search Result Cards
merge_svg = svg_icon("git_merge", size=12, color="var(--ok)", stroke_width=2.1)
for res in display_results:
    prod = res.canonical_product
    is_merged = prod.member_count > 1

    if is_merged:
        merged_badge = (
            f'<span class="ciq-pop" style="background-color: var(--ok-weak); color: var(--ok); border: 1px solid #A7F3D0; '
            f'font-size: 0.6875rem; font-weight: 700; padding: 3px 9px; border-radius: var(--radius-chip); '
            f'display: inline-flex; align-items: center; gap: 4px;">{merge_svg}{prod.member_count} Listings Merged</span>'
        )
    else:
        merged_badge = '<span style="background-color: var(--bg-subtle); color: var(--muted); border: 1px solid var(--border); font-size: 0.6875rem; font-weight: 500; padding: 3px 9px; border-radius: var(--radius-chip);">Single Listing</span>'

    with st.container(border=True):
        # Top Row: Title, Merged Badge, Score
        r_top_l, r_top_r = st.columns([3, 1.2])
        with r_top_l:
            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                    {merged_badge}
                    <span style="font-family: var(--font-mono); font-size: 0.75rem; color: var(--muted);">{prod.canonical_product_id}</span>
                    <span style="font-size: 0.75rem; color: var(--muted);">({len(prod.unique_sellers)} Sellers)</span>
                </div>
                <div style="font-size: 1.0625rem; font-weight: 700; color: var(--text); line-height: 1.35; margin-bottom: 6px;">
                    {res.highlighted_title}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with r_top_r:
            st.markdown(
                f"""
                <div style="text-align: right;">
                    <div style="font-size: 1.125rem; font-weight: 800; color: var(--brand);">₹{prod.median_price:,.2f}</div>
                    <div style="font-size: 0.75rem; color: var(--muted);">Consolidated Sales: <b>{prod.total_units_sold_30d:,} units</b></div>
                    <div style="font-size: 0.6875rem; color: var(--muted); margin-top: 2px;">
                        Hybrid Score: <b style="color: var(--brand);">{res.hybrid_score:.2f}</b> (TF-IDF: {res.tfidf_score:.2f}, Fuzzy: {res.fuzzy_score:.2f})
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Second Row: Brand, Category, Barcode, Matched Alias
        m_parts = []
        if prod.brand:
            m_parts.append(f"<b>Brand:</b> {html.escape(str(prod.brand))}")
        if prod.category:
            m_parts.append(f"<b>Category:</b> {html.escape(str(prod.category))}")
        if prod.gtin:
            m_parts.append(
                f"<b>GTIN:</b> <span class='font-mono'>{html.escape(str(prod.gtin))}</span>"
            )
        if res.matched_alias:
            m_parts.append(
                f'<span style="color: var(--brand);">Matched via seller alias: "{html.escape(str(res.matched_alias)[:45])}"</span>'
            )

        st.markdown(
            f"""
            <div style="font-size: 0.8125rem; color: var(--muted); border-top: 1px solid var(--border); padding-top: 6px; margin-bottom: 6px;">
                {" • ".join(m_parts)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Expandable Underlying Source Listings
        with st.expander(
            f"View {prod.member_count} Original Marketplace Listings",
            icon=":material/inventory_2:",
        ):
            source_rows = []
            for lid in prod.member_listing_ids:
                s_rec = id_to_listing.get(lid, {})
                source_rows.append(
                    {
                        "Listing ID": lid,
                        "Seller": s_rec.get("seller_name") or s_rec.get("seller_id", "Unknown"),
                        "Original Feed Title": s_rec.get("title", "N/A"),
                        "Price": f"₹{s_rec.get('price_inr', 0):,.2f}",
                        "Units Sold (30d)": s_rec.get("units_sold_30d", 0),
                        "Barcode": s_rec.get("gtin", "None"),
                    }
                )
            st.dataframe(pd.DataFrame(source_rows), width="stretch", hide_index=True)
