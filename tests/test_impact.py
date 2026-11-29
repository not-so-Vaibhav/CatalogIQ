"""Unit tests for impact analytics, sales consolidation, rank shifts, and breakdowns."""

import pandas as pd
import pytest

from catalogiq.impact import (
    compute_impact_report,
)
from catalogiq.merge import CanonicalRecord


def test_hand_computed_impact_fixture():
    """Test impact report with hand-calculated sales consolidation and revenue numbers."""
    df_listings = pd.DataFrame(
        [
            {
                "listing_id": "L1",
                "title": "Tata Salt 1 kg",
                "title_clean": "Tata Salt 1 kg",
                "brand_std": "Tata",
                "category_std": "Food & Beverage > Staples",
                "seller_id": "S1",
                "seller_name": "Seller 1",
                "price_inr": 100.0,
                "units_sold_30d": 40,
            },
            {
                "listing_id": "L2",
                "title": "Tata Salt, 1kg",
                "title_clean": "Tata Salt 1 kg",
                "brand_std": "Tata",
                "category_std": "Food & Beverage > Staples",
                "seller_id": "S1",
                "seller_name": "Seller 1",
                "price_inr": 120.0,
                "units_sold_30d": 60,
            },
            {
                "listing_id": "L3",
                "title": "Aashirvaad Atta 5 kg",
                "title_clean": "Aashirvaad Atta 5 kg",
                "brand_std": "Aashirvaad",
                "category_std": "Food & Beverage > Staples",
                "seller_id": "S2",
                "seller_name": "Seller 2",
                "price_inr": 50.0,
                "units_sold_30d": 80,
            },
        ]
    )

    # 1 merged product (L1 + L2) and 1 singleton (L3)
    canonical_products = [
        CanonicalRecord(
            canonical_product_id="CAN-TATA",
            group_id="GRP-TATA",
            canonical_title="Tata Salt 1 kg",
            brand="Tata",
            category="Food & Beverage > Staples",
            gtin="8901030000000",
            qty_value=1.0,
            qty_unit="kg",
            base_unit="g",
            total_qty_base=1000.0,
            median_price=110.0,
            min_price=100.0,
            max_price=120.0,
            total_units_sold_30d=100,  # 40 + 60
            member_count=2,
            member_listing_ids=["L1", "L2"],
            unique_sellers=["Seller 1"],
        ),
        CanonicalRecord(
            canonical_product_id="CAN-ATTA",
            group_id="SNG-L3",
            canonical_title="Aashirvaad Atta 5 kg",
            brand="Aashirvaad",
            category="Food & Beverage > Staples",
            gtin="8901030000001",
            qty_value=5.0,
            qty_unit="kg",
            base_unit="g",
            total_qty_base=5000.0,
            median_price=50.0,
            min_price=50.0,
            max_price=50.0,
            total_units_sold_30d=80,
            member_count=1,
            member_listing_ids=["L3"],
            unique_sellers=["Seller 2"],
        ),
    ]

    report = compute_impact_report(df_listings, canonical_products, is_projected=False)

    assert report.total_listings_before == 3
    assert report.total_products_after == 2
    assert report.duplicates_removed == 1
    assert pytest.approx(report.duplicate_rate, rel=1e-3) == 1 / 3
    assert report.products_with_consolidated_sales == 1
    assert report.total_sales_units_consolidated == 100
    # Revenue = (40 * 100.0) + (60 * 120.0) = 4000 + 7200 = 11200.0
    assert report.total_revenue_consolidated == 11200.0
    assert not report.is_projected


def test_rank_shifts_calculation():
    """Test rank shift tracking before and after catalogue consolidation."""
    df_listings = pd.DataFrame(
        [
            {
                "listing_id": "L1",
                "title": "Tata Salt A",
                "units_sold_30d": 40,
                "price_inr": 25.0,
                "seller_id": "S1",
            },
            {
                "listing_id": "L2",
                "title": "Tata Salt B",
                "units_sold_30d": 60,
                "price_inr": 25.0,
                "seller_id": "S1",
            },
            {
                "listing_id": "L3",
                "title": "Top Selling Rice",
                "units_sold_30d": 80,
                "price_inr": 100.0,
                "seller_id": "S2",
            },
        ]
    )

    # Pre-merge:
    # L3: 80 units -> Rank 1
    # L2: 60 units -> Rank 2
    # L1: 40 units -> Rank 3

    # Post-merge:
    # CAN-TATA (L1 + L2): 100 units -> Rank 1
    # CAN-RICE (L3): 80 units -> Rank 2
    canonical_products = [
        CanonicalRecord(
            canonical_product_id="CAN-TATA",
            group_id="GRP-1",
            canonical_title="Tata Salt",
            brand="Tata",
            category="Food",
            gtin=None,
            qty_value=None,
            qty_unit=None,
            base_unit=None,
            total_qty_base=None,
            median_price=25.0,
            min_price=25.0,
            max_price=25.0,
            total_units_sold_30d=100,
            member_count=2,
            member_listing_ids=["L1", "L2"],
            unique_sellers=["S1"],
        ),
        CanonicalRecord(
            canonical_product_id="CAN-RICE",
            group_id="SNG-L3",
            canonical_title="Rice",
            brand="Daawat",
            category="Food",
            gtin=None,
            qty_value=None,
            qty_unit=None,
            base_unit=None,
            total_qty_base=None,
            median_price=100.0,
            min_price=100.0,
            max_price=100.0,
            total_units_sold_30d=80,
            member_count=1,
            member_listing_ids=["L3"],
            unique_sellers=["S2"],
        ),
    ]

    report = compute_impact_report(df_listings, canonical_products)
    assert len(report.top_rank_shifts) == 1
    shift = report.top_rank_shifts[0]
    assert shift.canonical_product_id == "CAN-TATA"
    assert shift.rank_after == 1
    assert shift.units_after == 100
    assert shift.best_original_listing_id == "L2"
    assert shift.rank_before == 2  # L2 was rank 2 before
    assert shift.units_before == 60
    assert shift.rank_delta == 1  # 2 - 1 = +1 spot climbed


def test_seller_and_category_breakdowns():
    """Test per-seller and per-category duplicate breakdown aggregation."""
    df_listings = pd.DataFrame(
        [
            {
                "listing_id": "L1",
                "category_std": "Electronics",
                "seller_id": "SEL-A",
                "seller_name": "Alpha Traders",
                "units_sold_30d": 10,
                "price_inr": 100.0,
            },
            {
                "listing_id": "L2",
                "category_std": "Electronics",
                "seller_id": "SEL-A",
                "seller_name": "Alpha Traders",
                "units_sold_30d": 20,
                "price_inr": 100.0,
            },
            {
                "listing_id": "L3",
                "category_std": "Apparel",
                "seller_id": "SEL-B",
                "seller_name": "Beta Fashions",
                "units_sold_30d": 30,
                "price_inr": 200.0,
            },
        ]
    )

    canonical_products = [
        CanonicalRecord(
            canonical_product_id="CAN-ELEC",
            group_id="GRP-ELEC",
            canonical_title="Smart Speaker",
            brand="Amazon",
            category="Electronics",
            gtin=None,
            qty_value=None,
            qty_unit=None,
            base_unit=None,
            total_qty_base=None,
            median_price=100.0,
            min_price=100.0,
            max_price=100.0,
            total_units_sold_30d=30,
            member_count=2,
            member_listing_ids=["L1", "L2"],
            unique_sellers=["Alpha Traders"],
        ),
        CanonicalRecord(
            canonical_product_id="CAN-APP",
            group_id="SNG-L3",
            canonical_title="Cotton Shirt",
            brand="Levis",
            category="Apparel",
            gtin=None,
            qty_value=None,
            qty_unit=None,
            base_unit=None,
            total_qty_base=None,
            median_price=200.0,
            min_price=200.0,
            max_price=200.0,
            total_units_sold_30d=30,
            member_count=1,
            member_listing_ids=["L3"],
            unique_sellers=["Beta Fashions"],
        ),
    ]

    report = compute_impact_report(df_listings, canonical_products, is_projected=True)
    assert report.is_projected is True

    # Check seller breakdown
    s_alpha = next(s for s in report.seller_breakdown if s.seller_id == "SEL-A")
    assert s_alpha.total_listings == 2
    assert s_alpha.duplicate_listings == 2
    assert s_alpha.duplicate_rate == 1.0
    assert s_alpha.total_sales_units == 30

    s_beta = next(s for s in report.seller_breakdown if s.seller_id == "SEL-B")
    assert s_beta.total_listings == 1
    assert s_beta.duplicate_listings == 0
    assert s_beta.duplicate_rate == 0.0

    # Check category breakdown
    c_elec = next(c for c in report.category_breakdown if c.category == "Electronics")
    assert c_elec.listings_before == 2
    assert c_elec.products_after == 1
    assert c_elec.duplicates_removed == 1
    assert c_elec.reduction_pct == 0.5

    # Test serialization
    d = report.to_dict()
    assert d["duplicates_removed"] == 1
    assert d["is_projected"] is True
    assert len(d["seller_breakdown"]) == 2
    assert len(d["category_breakdown"]) == 2

