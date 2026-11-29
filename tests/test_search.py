"""Unit tests for hybrid search engine, typo tolerance, filters, and token highlighting."""

import pandas as pd
import pytest

from catalogiq.merge import CanonicalRecord
from catalogiq.search import ProductSearchEngine


@pytest.fixture
def sample_search_index() -> ProductSearchEngine:
    """Fixture providing a populated ProductSearchEngine index."""
    products = [
        CanonicalRecord(
            canonical_product_id="CAN-1",
            group_id="GRP-1",
            canonical_title="Samsung Galaxy S23 5G 128GB Black",
            brand="Samsung",
            category="Electronics > Mobiles",
            gtin="8806091234567",
            qty_value=128.0,
            qty_unit="gb",
            base_unit="gb",
            total_qty_base=128.0,
            median_price=64999.0,
            min_price=64000.0,
            max_price=65999.0,
            total_units_sold_30d=50,
            member_count=2,
            member_listing_ids=["L-1A", "L-1B"],
            unique_sellers=["CloudRetail", "MobileHub"],
        ),
        CanonicalRecord(
            canonical_product_id="CAN-2",
            group_id="GRP-2",
            canonical_title="Apple iPhone 14 128GB Midnight",
            brand="Apple",
            category="Electronics > Mobiles",
            gtin="1942530000000",
            qty_value=128.0,
            qty_unit="gb",
            base_unit="gb",
            total_qty_base=128.0,
            median_price=69900.0,
            min_price=69000.0,
            max_price=71000.0,
            total_units_sold_30d=80,
            member_count=3,
            member_listing_ids=["L-2A", "L-2B", "L-2C"],
            unique_sellers=["iStore"],
        ),
        CanonicalRecord(
            canonical_product_id="CAN-3",
            group_id="GRP-3",
            canonical_title="Colgate Total Toothpaste 150g",
            brand="Colgate",
            category="Personal Care > Oral Care",
            gtin="8901030111111",
            qty_value=150.0,
            qty_unit="g",
            base_unit="g",
            total_qty_base=150.0,
            median_price=145.0,
            min_price=140.0,
            max_price=150.0,
            total_units_sold_30d=300,
            member_count=2,
            member_listing_ids=["L-3A", "L-3B"],
            unique_sellers=["SuperMart"],
        ),
    ]

    df_listings = pd.DataFrame(
        [
            {"listing_id": "L-1A", "title": "Samsung Galaxy S23 5G 128GB Black"},
            {"listing_id": "L-1B", "title": "Samsung S23 128GB Phantom Black Phone"},
            {"listing_id": "L-2A", "title": "Apple iPhone 14 (128GB) - Midnight"},
            {"listing_id": "L-2B", "title": "iPhone 14 128 GB Midnight Black"},
            {"listing_id": "L-2C", "title": "Apple iPhone 14 Smartphone 128GB"},
            {"listing_id": "L-3A", "title": "Colgate Total Clean Mint Toothpaste 150g"},
            {"listing_id": "L-3B", "title": "Colgate Total 150 gm Pack"},
        ]
    )

    engine = ProductSearchEngine()
    engine.index_catalogue(products, df_listings=df_listings)
    return engine


def test_empty_search_engine():
    """Test behavior with empty catalogue or empty query."""
    engine = ProductSearchEngine()
    assert engine.search("samsung") == []

    engine.index_catalogue([])
    assert engine.search("samsung") == []
    assert engine.search("") == []
    assert engine.search("   ") == []


def test_exact_match_ranking(sample_search_index: ProductSearchEngine):
    """Test that an exact title query returns the product as top result with high score."""
    results = sample_search_index.search("Samsung Galaxy S23 5G")
    assert len(results) > 0
    top = results[0]
    assert top.canonical_product.canonical_product_id == "CAN-1"
    assert top.hybrid_score > 0.60
    assert "Samsung" in top.canonical_product.canonical_title


def test_typo_tolerance(sample_search_index: ProductSearchEngine):
    """Test that typos (e.g. 'samsng glaxy', 'colgat') still find the correct products."""
    # Typo: samsng glaxy
    res_samsung = sample_search_index.search("samsng glaxy")
    assert len(res_samsung) > 0
    assert res_samsung[0].canonical_product.brand == "Samsung"

    # Typo: colgat tothpaste
    res_colgate = sample_search_index.search("colgat tothpaste")
    assert len(res_colgate) > 0
    assert res_colgate[0].canonical_product.brand == "Colgate"


def test_alias_matching(sample_search_index: ProductSearchEngine):
    """Test searching for terms present in member listings/aliases but not in canonical title."""
    results = sample_search_index.search("Phantom Black Phone")
    assert len(results) > 0
    top = results[0]
    assert top.canonical_product.canonical_product_id == "CAN-1"
    assert top.matched_alias is not None
    assert "Phantom" in top.matched_alias


def test_brand_and_category_filters(sample_search_index: ProductSearchEngine):
    """Test metadata filters for brand and category."""
    # Filter by brand Apple
    apple_results = sample_search_index.search("128GB", brand_filter="Apple")
    assert len(apple_results) == 1
    assert apple_results[0].canonical_product.brand == "Apple"

    # Filter by brand Samsung
    samsung_results = sample_search_index.search("128GB", brand_filter="Samsung")
    assert len(samsung_results) == 1
    assert samsung_results[0].canonical_product.brand == "Samsung"

    # Filter by category
    oral_results = sample_search_index.search("150g", category_filter="Personal Care")
    assert len(oral_results) == 1
    assert oral_results[0].canonical_product.canonical_product_id == "CAN-3"


def test_price_range_filters(sample_search_index: ProductSearchEngine):
    """Test min_price and max_price filtering."""
    # Budget filter < 1000 INR
    budget_results = sample_search_index.search("Total", max_price=500.0)
    assert len(budget_results) == 1
    assert budget_results[0].canonical_product.canonical_product_id == "CAN-3"

    # Premium filter > 50000 INR
    premium_results = sample_search_index.search("128GB", min_price=50000.0)
    assert len(premium_results) == 2
    for r in premium_results:
        assert r.canonical_product.median_price >= 50000.0


def test_token_highlighting(sample_search_index: ProductSearchEngine):
    """Test markdown bolding of matching query tokens."""
    results = sample_search_index.search("Samsung Galaxy")
    assert len(results) > 0
    top = results[0]
    # Check that Samsung and Galaxy are bolded in highlighted_title
    assert "**Samsung**" in top.highlighted_title
    assert "**Galaxy**" in top.highlighted_title


def test_search_result_serialization(sample_search_index: ProductSearchEngine):
    """Test SearchResult to_dict output contains all required fields."""
    results = sample_search_index.search("iPhone")
    assert len(results) > 0
    d = results[0].to_dict()
    assert "canonical_product_id" in d
    assert "hybrid_score" in d
    assert "tfidf_score" in d
    assert "fuzzy_score" in d
    assert "highlighted_title" in d
    assert d["brand"] == "Apple"

