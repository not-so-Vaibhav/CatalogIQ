"""Unit tests for merge engine, survivorship rules, provenance, and immutability."""

import pandas as pd
import pytest

from catalogiq.grouping import CandidateGroup
from catalogiq.merge import (
    CanonicalRecord,
    compute_dataframe_hash,
    consolidate_catalogue,
    merge_group,
)


def test_compute_dataframe_hash_immutability():
    """Test dataframe hashing is deterministic and sensitive to content modifications."""
    df = pd.DataFrame([{"listing_id": "L1", "title": "Product A", "price": 100}])
    hash1 = compute_dataframe_hash(df)
    hash2 = compute_dataframe_hash(df)
    assert hash1 == hash2

    # Modify cell
    df_mod = df.copy()
    df_mod.loc[0, "price"] = 101
    assert compute_dataframe_hash(df_mod) != hash1


def test_merge_group_empty_raises_error():
    """Test merge_group with empty input raises ValueError."""
    with pytest.raises(ValueError, match="Cannot merge empty member records"):
        merge_group([], group_id="GRP-000")


def test_merge_group_survivorship_rules():
    """Test all field-level survivorship rules in merge_group."""
    member_records = [
        {
            "listing_id": "L-1",
            "title": "Tata Salt 1kg Pack of 1",
            "title_clean": "Tata Salt 1kg Pack of 1",
            "brand": "Tata",
            "brand_std": "Tata",
            "category": "Food & Beverage > Staples",
            "category_std": "Food & Beverage > Staples",
            "gtin": "8901030000000",
            "gtin_std": "8901030000000",
            "gtin_status": "valid",
            "qty_value": 1.0,
            "qty_unit": "kg",
            "base_unit": "g",
            "total_qty_base": 1000.0,
            "price_inr": 28.0,
            "units_sold_30d": 50,
            "seller_name": "RetailerA",
        },
        {
            "listing_id": "L-2",
            "title": "Tata Salt, 1 kg",
            "title_clean": "Tata Salt 1 kg",  # shorter and frequent
            "brand": "Tata",
            "brand_std": "Tata",
            "category": "Uncategorised",  # Should be ignored in favor of informative category
            "category_std": "Uncategorised",
            "gtin": "8901030000000",
            "gtin_std": "8901030000000",
            "gtin_status": "valid",
            "qty_value": 1.0,
            "qty_unit": "kg",
            "base_unit": "g",
            "total_qty_base": 1000.0,
            "price_inr": 26.0,
            "units_sold_30d": 70,
            "seller_name": "RetailerB",
        },
        {
            "listing_id": "L-3",
            "title": "Tata Salt 1 kg",
            "title_clean": "Tata Salt 1 kg",
            "brand": "Tata Tea",  # Minority brand
            "brand_std": "Tata",
            "category": "Food & Beverage > Staples",
            "category_std": "Food & Beverage > Staples",
            "gtin": "INVALID_GTIN",
            "gtin_std": None,
            "gtin_status": "bad_checksum",
            "qty_value": 1.0,
            "qty_unit": "kg",
            "base_unit": "g",
            "total_qty_base": 1000.0,
            "price_inr": 30.0,
            "units_sold_30d": 30,
            "seller_name": "RetailerC",
        },
    ]

    canonical = merge_group(member_records, group_id="GRP-TATA")

    assert isinstance(canonical, CanonicalRecord)
    assert canonical.group_id == "GRP-TATA"
    # Title: "Tata Salt 1 kg" is shortest among the highest frequency ("Tata Salt 1 kg" count=2)
    assert canonical.canonical_title == "Tata Salt 1 kg"
    # Brand: Tata (majority)
    assert canonical.brand == "Tata"
    # Category: Food & Beverage > Staples (excludes Uncategorised)
    assert canonical.category == "Food & Beverage > Staples"
    # GTIN: First valid checksummed
    assert canonical.gtin == "8901030000000"
    # Quantity: 1000.0 g
    assert canonical.total_qty_base == 1000.0
    # Price: median of [26, 28, 30] = 28.0; min=26, max=30
    assert canonical.median_price == 28.0
    assert canonical.min_price == 26.0
    assert canonical.max_price == 30.0
    # Sales: sum = 50 + 70 + 30 = 150
    assert canonical.total_units_sold_30d == 150
    assert canonical.member_count == 3
    assert set(canonical.member_listing_ids) == {"L-1", "L-2", "L-3"}
    assert set(canonical.unique_sellers) == {"RetailerA", "RetailerB", "RetailerC"}

    # Provenance audit
    prov = canonical.field_provenance
    assert prov["canonical_title"]["rule"] == "shortest_frequent_title"
    assert prov["brand"]["rule"] == "majority_vote"
    assert prov["category"]["rule"] == "majority_vote"
    assert prov["gtin"]["rule"] == "first_valid_gtin"
    assert prov["quantity"]["rule"] == "majority_vote"
    assert prov["price"]["rule"] == "median_price"
    assert prov["units_sold_30d"]["rule"] == "sum_consolidation"


def test_merge_group_fallbacks():
    """Test fallback survivorship rules when fields are missing or unstandardized."""
    member_records = [
        {
            "listing_id": "L-FALLBACK",
            "title": "",
            "title_clean": "",
            "brand": None,
            "brand_std": None,
            "category": None,
            "category_std": None,
            "gtin": "123456",  # unchecksummed non-empty
            "gtin_std": None,
            "gtin_status": "unrecognized",
            "qty_value": None,
            "qty_unit": None,
            "base_unit": None,
            "total_qty_base": None,
            "price_inr": None,
            "units_sold_30d": 0,
            "seller_name": "SellerX",
        }
    ]

    canonical = merge_group(member_records, group_id="GRP-FALLBACK")
    assert canonical.canonical_title == "Untitled Product"
    assert canonical.brand is None
    assert canonical.category == "Uncategorised"
    assert canonical.gtin == "123456"  # first_non_empty fallback
    assert canonical.field_provenance["gtin"]["rule"] == "first_non_empty"
    assert canonical.total_qty_base is None
    assert canonical.median_price == 0.0


def test_consolidate_catalogue_and_immutability():
    """Test catalogue consolidation with approved groups and singletons while verifying immutability."""
    df_listings = pd.DataFrame(
        [
            {
                "listing_id": "L1",
                "title": "Nike Air Max 270",
                "title_clean": "Nike Air Max 270",
                "brand_std": "Nike",
                "category_std": "Footwear > Sneakers",
                "price_inr": 10000.0,
                "units_sold_30d": 20,
            },
            {
                "listing_id": "L2",
                "title": "Nike Air Max 270 Black",
                "title_clean": "Nike Air Max 270 Black",
                "brand_std": "Nike",
                "category_std": "Footwear > Sneakers",
                "price_inr": 9800.0,
                "units_sold_30d": 30,
            },
            {
                "listing_id": "L3",
                "title": "Adidas Ultraboost Light",
                "title_clean": "Adidas Ultraboost Light",
                "brand_std": "Adidas",
                "category_std": "Footwear > Running",
                "price_inr": 14000.0,
                "units_sold_30d": 15,
            },
        ]
    )

    original_hash = compute_dataframe_hash(df_listings)

    # Approved group with L1 and L2
    approved_group = CandidateGroup(
        group_id="GRP-NIKE",
        member_listing_ids=["L1", "L2"],
        member_indices=[0, 1],
        avg_score=0.95,
        min_pair_score=0.95,
        band="High",
        suggested_canonical_id="L1",
    )

    canonical_products, verified_hash = consolidate_catalogue(
        df_listings, approved_groups=[approved_group]
    )

    # 1 consolidated group + 1 singleton = 2 canonical products
    assert len(canonical_products) == 2
    assert verified_hash == original_hash
    assert compute_dataframe_hash(df_listings) == original_hash

    canon_ids = {p.canonical_product_id for p in canonical_products}
    assert "CAN-GRP-NIKE" in canon_ids
    assert "CAN-SNG-L3" in canon_ids

    # Find the merged group
    merged_nike = next(p for p in canonical_products if p.group_id == "GRP-NIKE")
    assert merged_nike.member_count == 2
    assert merged_nike.total_units_sold_30d == 50
    assert merged_nike.median_price == 9900.0

    # Find the singleton
    sng_adidas = next(p for p in canonical_products if p.group_id == "SNG-L3")
    assert sng_adidas.member_count == 1
    assert sng_adidas.total_units_sold_30d == 15
    assert sng_adidas.median_price == 14000.0


def test_consolidate_catalogue_raises_on_mutation(monkeypatch):
    """Test that if the input dataframe were mutated, consolidate_catalogue raises a RuntimeError."""
    df_listings = pd.DataFrame(
        [
            {"listing_id": "L1", "title": "Test Product", "price_inr": 500.0, "units_sold_30d": 10}
        ]
    )

    # Simulate an accidental in-place mutation inside the function
    original_compute_hash = compute_dataframe_hash
    call_count = [0]

    def faulty_compute_hash(df):
        call_count[0] += 1
        if call_count[0] == 2:
            return "tampered_hash_value"
        return original_compute_hash(df)

    import catalogiq.merge as merge_mod

    monkeypatch.setattr(merge_mod, "compute_dataframe_hash", faulty_compute_hash)

    with pytest.raises(RuntimeError, match="Integrity violation: input dataframe was modified"):
        consolidate_catalogue(df_listings, approved_groups=[])
