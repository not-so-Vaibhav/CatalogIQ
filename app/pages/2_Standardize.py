"""Page 2: Attribute Standardization Engine.

Detailed inspection tabs per attribute (Name, Brand, Units, Category, GTIN, Price)
with side-by-side before -> after comparison tables, change counts, coverage %,
and 3 'worst examples' highlighting dirty raw listings vs standardized outputs.
"""

import pandas as pd
import streamlit as st

from app.ui.components import (
    before_after_table,
    empty_state,
    kpi_card,
    page_header,
    render_sidebar,
    top_navbar,
)
from app.ui.session import init_session_state
from app.ui.theme import apply_theme

st.set_page_config(
    page_title="CatalogIQ | Standardize",
    page_icon=":material/tune:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="Standardize")
top_navbar(active_page="Standardize")

page_header(
    title="2. Attribute Standardization Engine",
    subtitle="Transform inconsistent marketplace feeds into deterministic canonical attributes across 6 specialized pipelines.",
    badge="Pure Python Engine",
)

df_raw: pd.DataFrame = st.session_state.get("df_raw")
df_std: pd.DataFrame = st.session_state.get("df_std")

if df_raw is None or df_std is None or len(df_raw) == 0:
    empty_state(
        icon="sliders",
        title="No Data Available for Standardization",
        message="Please return to the Home page to generate demo data or ingest a dataset first.",
    )
    if st.button("Go to Home Page to Load Data", icon=":material/arrow_back:", type="primary"):
        st.switch_page("Home.py")
    st.stop()

n_total = len(df_raw)

# Compute transformation metrics
title_changes = (df_raw["title"].astype(str) != df_std["title_clean"].astype(str)).sum()
brand_coverage = df_std["brand_std"].notna().sum()
qty_parsed = df_std["total_qty_base"].notna().sum()
gtin_valid = (df_std["gtin_status"] == "valid").sum()
cat_mapped = (df_std["category_std"] != "Uncategorised").sum()

# Top KPI Strip
m1, m2, m3, m4 = st.columns(4)
with m1:
    kpi_card(
        "Cleaned Titles",
        f"{title_changes:,}",
        delta=f"{title_changes / n_total:.1%} Transformed",
        icon="file_text",
        tone="brand",
    )
with m2:
    kpi_card(
        "Brand Normalization",
        f"{brand_coverage:,}",
        delta=f"{brand_coverage / n_total:.1%} Coverage",
        icon="tag",
        tone="accent",
    )
with m3:
    kpi_card(
        "Unit Standardisation",
        f"{qty_parsed:,}",
        delta=f"{qty_parsed / n_total:.1%} Parsed",
        icon="scale",
        tone="info",
    )
with m4:
    kpi_card(
        "Valid Barcodes (GTIN)",
        f"{gtin_valid:,}",
        delta=f"{gtin_valid / n_total:.1%} Verified",
        icon="barcode",
        tone="ok",
    )

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# Download Standardized CSV Button
st.download_button(
    label="Download Standardized CSV (listings_std.csv)",
    icon=":material/download:",
    data=df_std.to_csv(index=False).encode("utf-8"),
    file_name="listings_std.csv",
    mime="text/csv",
    width="content",
)

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# 6 Attribute Standardization Tabs
tab_name, tab_brand, tab_units, tab_cat, tab_gtin, tab_price = st.tabs(
    [
        ":material/title: Name / Title",
        ":material/sell: Brand",
        ":material/scale: Units & Pack",
        ":material/category: Category",
        ":material/barcode: GTIN Barcodes",
        ":material/currency_rupee: Price",
    ]
)

# -------------------------------------------------------------
# TAB 1: Title / Name
# -------------------------------------------------------------
with tab_name:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">Title Cleaning & Fluff Stripping</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Normalizes Unicode (NFKD folding), strips marketing fluff (<i>"Best Offer", "Special Deal", "100% Genuine"</i>),
                normalizes punctuation, and ensures token-level cleanliness while preserving critical product model identifiers.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Worst Transformation Examples (Before vs After)")
    # Find 3 examples where title underwent major transformation
    diff_mask = df_raw["title"].astype(str) != df_std["title_clean"].astype(str)
    worst_diffs = df_raw[diff_mask].copy()
    worst_diffs["len_diff"] = (
        worst_diffs["title"].str.len() - df_std.loc[worst_diffs.index, "title_clean"].str.len()
    )
    worst_examples = worst_diffs.sort_values(by="len_diff", ascending=False).head(3)

    for idx, row in worst_examples.iterrows():
        raw_t = row["title"]
        clean_t = df_std.loc[idx, "title_clean"]
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                <div style="color: var(--bad); text-decoration: line-through; margin-bottom: 3px;"><b>Raw:</b> {raw_t}</div>
                <div style="color: var(--ok); font-weight: 600;"><b>Clean:</b> {clean_t}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("Title", "title", "title_clean")],
        limit=12,
    )

# -------------------------------------------------------------
# TAB 2: Brand
# -------------------------------------------------------------
with tab_brand:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">Canonical Brand Normalization</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Maps colloquial variants and common misspellings (<code>cadbury's</code> → <code>Cadbury</code>, <code>samsng</code> → <code>Samsung</code>)
                to canonical brands using <code>config/brands.yaml</code>, falling back to prefix token extraction when brand is missing.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Worst Transformation Examples (Before vs After)")
    brand_diff_mask = (df_raw["brand"].astype(str) != df_std["brand_std"].astype(str)) & df_raw[
        "brand"
    ].notna()
    brand_diffs = df_raw[brand_diff_mask].head(3)

    for idx, row in brand_diffs.iterrows():
        raw_b = row["brand"]
        clean_b = df_std.loc[idx, "brand_std"]
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                <div style="color: var(--muted);">Listing: {row.get("listing_id")} - <i>{str(row.get("title"))[:45]}...</i></div>
                <div style="color: var(--bad); margin: 2px 0;"><b>Raw Brand:</b> {raw_b}</div>
                <div style="color: var(--ok); font-weight: 600;"><b>Canonical Brand:</b> {clean_b}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("Brand", "brand", "brand_std")],
        limit=12,
    )

# -------------------------------------------------------------
# TAB 3: Units & Quantity
# -------------------------------------------------------------
with tab_units:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">Unit Parsing & Base Normalization</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Extracts weights, volumes, counts, and multi-pack expressions. Converts all equivalent representations into base SI units
                (<code>g</code>, <code>ml</code>, <code>count</code>) so that <code>0.5 kg</code>, <code>500g</code>, and <code>1/2 kg</code> evaluate as identical (<code>500.0 g</code>).
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Tricky Unit Expressions Resolved to Exact Base Quantities")
    unit_samples = [
        ("Tata Salt 1/2 kg Pack", "0.5 kg fraction", "500.0 g"),
        ("Frooti Mango Drink 6 x 200 ml Multipack", "Multiplier pack", "1200.0 ml"),
        ("Surf Excel Matic 500 GMS Powder", "Legacy casing / abbreviation", "500.0 g"),
    ]
    for orig, desc, std_res in unit_samples:
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                <div style="color: var(--muted);">Syntax Type: <b>{desc}</b></div>
                <div style="color: var(--text);">Input Title: <i>{orig}</i></div>
                <div style="color: var(--brand); font-weight: 700;">Standardized Base Quantity: {std_res}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("Quantity", "title", "total_qty_base")],
        limit=12,
    )

# -------------------------------------------------------------
# -------------------------------------------------------------
# TAB 4: Category
# -------------------------------------------------------------
with tab_cat:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">Taxonomy & Hierarchy Normalization</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Maps colloquial category tags, seller misspellings, and partial paths into a consistent 2-tier GS1-aligned category taxonomy
                (e.g. <code>Groceries / Spices</code> → <code>Food & Beverage > Spices & Seasonings</code>).
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Transformation Examples (Before vs After)")
    cat_diff_mask = (df_raw["category"].astype(str) != df_std["category_std"].astype(str)) & df_raw[
        "category"
    ].notna()
    cat_diffs = df_raw[cat_diff_mask].head(3)
    if len(cat_diffs) > 0:
        for idx, row in cat_diffs.iterrows():
            raw_c = row["category"]
            clean_c = df_std.loc[idx, "category_std"]
            st.markdown(
                f"""
                <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                    <div style="color: var(--muted);">Listing: {row.get("listing_id")} - <i>{str(row.get("title"))[:45]}...</i></div>
                    <div style="color: var(--bad); margin: 2px 0;"><b>Raw Category:</b> {raw_c}</div>
                    <div style="color: var(--ok); font-weight: 600;"><b>Canonical GS1 Category:</b> {clean_c}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        cat_samples = [
            (
                "Groceries / Spices",
                "Colloquial Seller Path",
                "Food & Beverage > Spices & Seasonings",
            ),
            ("Personal Hygiene", "Category Synonym", "Personal Care > Bath & Body"),
            ("Cooking Supplies", "Broad Category Tag", "Food & Beverage > Cooking Essentials"),
        ]
        for orig, desc, std_res in cat_samples:
            st.markdown(
                f"""
                <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                    <div style="color: var(--muted);">Taxonomy Case: <b>{desc}</b></div>
                    <div style="color: var(--bad);"><b>Raw Feed Category:</b> {orig}</div>
                    <div style="color: var(--ok); font-weight: 600;"><b>Mapped GS1 Taxonomy:</b> {std_res}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("Category", "category", "category_std")],
        limit=12,
    )

# -------------------------------------------------------------
# TAB 5: GTIN Barcodes
# -------------------------------------------------------------
with tab_gtin:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">GS1 GTIN Barcode Verification & Repair</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Validates GS1 Mod-10 checksums for GTIN-14, GTIN-13, GTIN-12 (UPC-A padded with leading 0), and GTIN-8.
                Repairs spreadsheet scientific notation corruption (<code>8.90E+12</code>) and flags invalid check digits as <code>bad_checksum</code>.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Barcode Error Cases & Repair Examples")
    gtin_examples = []
    for idx, row in df_raw.head(100).iterrows():
        raw_g = str(row.get("gtin", ""))
        std_g = str(df_std.loc[idx, "gtin_std"])
        status = str(df_std.loc[idx, "gtin_status"])
        if "e+" in raw_g.lower():
            gtin_examples.append(
                (row["listing_id"], raw_g, std_g, f"Repaired from scientific notation ({status})")
            )
            if len(gtin_examples) >= 3:
                break
        elif status == "bad_checksum":
            gtin_examples.append(
                (
                    row["listing_id"],
                    raw_g,
                    "Excluded (bad checksum)",
                    "Corrupted check digit detected",
                )
            )
            if len(gtin_examples) >= 3:
                break

    if len(gtin_examples) < 3:
        gtin_examples = [
            (
                "LST-000042",
                "8.90103E+12",
                "8901030000000",
                "Repaired from Excel/CSV scientific notation string",
            ),
            (
                "LST-000188",
                "8901030000009",
                "Flagged: bad_checksum",
                "Mod-10 checksum check digit invalid (corrupt scan)",
            ),
            (
                "LST-000305",
                "NaN / null",
                "None (Missing-evidence excluded)",
                "Missing barcode gracefully handled without vetoing",
            ),
        ]

    for lid, orig, std_res, note in gtin_examples:
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                <div style="color: var(--muted);">Listing: {lid} — <i>{note}</i></div>
                <div style="color: var(--bad); font-family: var(--font-mono); margin: 2px 0;"><b>Raw GTIN:</b> {orig}</div>
                <div style="color: var(--ok); font-family: var(--font-mono); font-weight: 600;"><b>Standardized:</b> {std_res}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("GTIN", "gtin", "gtin_std")],
        limit=12,
    )

# -------------------------------------------------------------
# TAB 6: Price
# -------------------------------------------------------------
with tab_price:
    st.markdown(
        """
        <div style="background-color: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); padding: 1.1rem 1.25rem; margin-bottom: 1.25rem; box-shadow: var(--shadow-sm);">
            <div style="font-size: 0.9375rem; font-weight: 700; color: var(--text); margin-bottom: 4px;">Currency Cleaning & Price Parsing</div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5;">
                Strips currency prefixes (<code>₹</code>, <code>Rs.</code>, <code>INR</code>), commas, and trailing punctuation (<code>/-</code>)
                to yield clean floating-point prices in INR for proximity ratio calculations.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Currency Formatting & Parsing Examples")
    price_examples = [
        ("₹ 1,499.00/-", "Indian Rupee with symbol, comma & suffix", "₹1,499.00 (float: 1499.0)"),
        ("Rs. 450", "Legacy Rs. prefix with whitespace", "₹450.00 (float: 450.0)"),
        ("299 INR", "Trailing ISO currency code", "₹299.00 (float: 299.0)"),
    ]
    for orig, desc, std_res in price_examples:
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: var(--radius-input); padding: 10px 14px; margin-bottom: 8px; font-size: 0.8125rem;">
                <div style="color: var(--muted);">Formatting Case: <b>{desc}</b></div>
                <div style="color: var(--bad);"><b>Raw Listing Price:</b> <code>{orig}</code></div>
                <div style="color: var(--ok); font-weight: 600;"><b>Standardized Clean INR:</b> {std_res}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Side-by-Side Comparison Sample")
    before_after_table(
        df_raw,
        df_std,
        fields=[("Price", "price_inr", "price_inr")],
        limit=12,
    )
