"""Tests for data ingestion and profiling (src/catalogiq/ingest.py)."""

import io

import pandas as pd

from catalogiq.ingest import (
    load_listings_csv,
    match_columns,
    profile_listings,
)


def test_match_columns_fuzzy():
    """Verify fuzzy column matching recognizes aliases and synonyms."""
    raw_headers = ["Item_Title", "Vendor_Name", "Barcode", "MRP", "Net_Quantity"]
    result = match_columns(raw_headers)
    assert result.is_valid is True
    assert result.mapped_columns["title"] == "Item_Title"
    assert result.mapped_columns["seller_name"] == "Vendor_Name"
    assert result.mapped_columns["gtin"] == "Barcode"
    assert result.mapped_columns["price"] == "MRP"
    assert result.mapped_columns["unit_text"] == "Net_Quantity"


def test_match_columns_missing_required():
    """Verify missing required 'title' column fails validation."""
    raw_headers = ["price", "seller", "sku"]
    result = match_columns(raw_headers)
    assert result.is_valid is False
    assert "Missing required column 'title'" in result.error_message


def test_load_listings_csv_from_buffer():
    """Verify loading from CSV buffer applies schema and defaults."""
    csv_data = """title,price,brand
Samsung Galaxy M14,13999,Samsung
boAt Rockerz 450,1499,boAt
"""
    df = load_listings_csv(io.StringIO(csv_data))
    assert len(df) == 2
    assert "listing_id" in df.columns
    assert "seller_id" in df.columns
    assert df["title"].tolist() == ["Samsung Galaxy M14", "boAt Rockerz 450"]
    # Auto-generated listing IDs
    assert df["listing_id"].iloc[0].startswith("LST-AUTO-")
    assert df["seller_id"].iloc[0] == "SLR-UNKNOWN"


def test_profile_listings_metrics():
    """Verify data profile computes correct summary statistics and issue buckets."""
    data = {
        "listing_id": ["L1", "L2", "L3", "L4"],
        "seller_id": ["S1", "S1", "S2", "S2"],
        "seller_name": ["Seller A", "Seller A", "Seller B", "Seller B"],
        "title": [
            "Samsung Galaxy M14 - Best Deal!!",
            "Samsung Galaxy M14",
            "Maggi Noodles 70g",
            "Maggi Noodles 70g",  # duplicate title
        ],
        "brand": ["Samsung", "Samsung", "Maggi", ""],
        "category": ["Smartphones", "Smartphones", "Snacks", "Snacks"],
        "gtin": ["8901030383458", "8.90E+12", "12345", ""],
        "sku": ["SKU1", "SKU2", "SKU3", "SKU4"],
        "price": ["₹12,999", "Rs. 12999/-", "14.00", "invalid"],
        "unit_text": ["", "", "70g", "70g"],
        "pack_text": ["", "", "", ""],
        "description": ["desc", "", "desc", ""],
        "units_sold_30d": [50, 20, 100, 30],
        "listed_on": ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"],
    }
    df = pd.DataFrame(data)
    profile = profile_listings(df)

    assert profile.total_rows == 4
    assert profile.unique_sellers == 2
    assert profile.exact_duplicate_titles == 2  # Maggi Noodles 70g twice
    assert profile.fluff_title_count == 1  # Best Deal!!
    assert profile.gtin_stats["valid"] == 1
    assert profile.gtin_stats["scientific_notation"] == 1
    assert profile.gtin_stats["invalid"] == 1
    assert profile.gtin_stats["missing"] == 1
    assert profile.price_stats["min"] == 14.0
    assert profile.price_stats["max"] == 12999.0
    assert profile.sales_stats["total"] == 200
