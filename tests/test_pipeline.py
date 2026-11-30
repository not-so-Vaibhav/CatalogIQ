"""Unit tests for master standardization pipeline (src/catalogiq/standardize/pipeline.py)."""

import pandas as pd

from catalogiq.standardize.pipeline import (
    generate_standardize_summary,
    standardize_dataframe,
)


def test_standardize_dataframe_end_to_end():
    """Verify standardization pipeline processes raw data, appends *_std, and preserves originals."""
    raw_data = {
        "listing_id": ["L1", "L2", "L3"],
        "seller_id": ["S1", "S2", "S3"],
        "seller_name": ["Seller A", "Seller B", "Seller C"],
        "title": [
            "Samsung Galaxy M14 5G 128GB Blue - Best Deal!!",
            "boAt Rockerz 450 Bold Black",
            "Maggi 2-Minute Instant Noodles 70g",
        ],
        "brand": ["samsung", "", "Nestle Maggi"],
        "category": ["Mobiles & Tablets", "Bluetooth Headphones", "Instant Food"],
        "gtin": ["8901030383458", "", "8.90E+12"],
        "sku": ["sku-01", "sku-02", "sku-03"],
        "price": ["₹12,999", "Rs. 1499/-", "14.00"],
        "unit_text": ["128 GB", "", "70g"],
        "pack_text": ["", "", ""],
        "description": ["desc 1", "desc 2", ""],
        "units_sold_30d": [50, 20, 100],
        "listed_on": ["2026-01-01", "2026-01-02", "2026-01-03"],
    }
    df_raw = pd.DataFrame(raw_data)
    df_std = standardize_dataframe(df_raw)

    # Immutability check: raw columns unchanged
    for col in df_raw.columns:
        assert (df_raw[col] == df_std[col]).all()

    # Standardized columns created
    expected_std_cols = [
        "title_clean",
        "brand_std",
        "category_std",
        "qty_value",
        "qty_unit",
        "pack_count",
        "total_qty_base",
        "base_unit",
        "gtin_std",
        "gtin_status",
        "sku_std",
        "price_inr",
        "model_tokens",
        "variant_tokens",
    ]
    for col in expected_std_cols:
        assert col in df_std.columns, f"Missing standardized column: {col}"

    # Check values
    assert df_std.loc[0, "brand_std"] == "Samsung"
    assert df_std.loc[1, "brand_std"] == "boAt"
    assert df_std.loc[0, "category_std"] == "Electronics > Smartphones"
    assert df_std.loc[1, "category_std"] == "Electronics > Headphones"
    assert df_std.loc[2, "category_std"] == "Grocery > Snacks"
    assert df_std.loc[2, "total_qty_base"] == 70.0
    assert df_std.loc[0, "gtin_status"] == "valid"
    assert df_std.loc[1, "gtin_status"] == "missing"
    assert df_std.loc[2, "gtin_status"] == "invalid"
    assert df_std.loc[0, "price_inr"] == 12999.0
    assert df_std.loc[1, "price_inr"] == 1499.0


def test_generate_standardize_summary():
    """Verify summary metrics and sample extraction."""
    raw_data = {
        "listing_id": ["L1", "L2"],
        "seller_id": ["S1", "S2"],
        "seller_name": ["Seller A", "Seller B"],
        "title": ["Samsung Galaxy M14 - Best Deal!!", "boAt Rockerz 450 Black"],
        "brand": ["samsung", "boat"],
        "category": ["Mobiles", "Headphones"],
        "gtin": ["8901030383458", "bad_gtin"],
        "sku": ["sku1", "sku2"],
        "price": ["₹12,999", "Rs. 1499/-"],
        "unit_text": ["", "1 pc"],
        "pack_text": ["", ""],
        "description": ["", ""],
        "units_sold_30d": [10, 20],
        "listed_on": ["2026-01-01", "2026-01-02"],
    }
    df_raw = pd.DataFrame(raw_data)
    df_std = standardize_dataframe(df_raw)

    summary = generate_standardize_summary(df_raw, df_std)
    assert summary["total_listings"] == 2
    assert "title" in summary["fields"]
    assert "brand" in summary["fields"]
    assert "category" in summary["fields"]
    assert "quantity" in summary["fields"]
    assert "gtin" in summary["fields"]
    assert "price" in summary["fields"]

    title_summary = summary["fields"]["title"]
    assert title_summary["total_rows"] == 2
    assert len(title_summary["sample_diffs"]) > 0


def test_standardize_dataframe_minimal_and_missing_title():
    """Verify standardization handles minimal columns and raises ValueError if title is missing."""
    import io

    import pytest

    from catalogiq.ingest import load_listings_csv

    # 1. Missing 'title' raises descriptive ValueError rather than raw KeyError
    with pytest.raises(ValueError, match="missing required column 'title'"):
        standardize_dataframe(pd.DataFrame({"foo": ["bar"]}))

    # 2. Minimal DataFrame with only 'title' (no sku, price, gtin, brand, category) succeeds
    df_min = pd.DataFrame({"title": ["Tata Salt 500g Pack"]})
    df_std = standardize_dataframe(df_min)
    assert df_std.loc[0, "title_clean"] == "tata salt 500g pack"
    assert df_std.loc[0, "total_qty_base"] == 500.0
    assert df_std.loc[0, "sku_std"] is None

    # 3. Exported/aliased CSV headers (canonical_title, price_inr, total_units_sold_30d) auto-map
    csv_buf = io.StringIO(
        "canonical_title,brand,price_inr,total_units_sold_30d\n"
        "Tata Salt 1kg,Tata,28,120\n"
    )
    df_loaded = load_listings_csv(csv_buf)
    df_loaded_std = standardize_dataframe(df_loaded)
    assert df_loaded_std.loc[0, "title"] == "Tata Salt 1kg"
    assert df_loaded_std.loc[0, "price_inr"] == 28.0
    assert df_loaded_std.loc[0, "units_sold_30d"] == 120
