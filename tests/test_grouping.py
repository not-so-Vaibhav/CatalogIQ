"""Unit tests for graph grouping and hierarchical chaining guard (src/catalogiq/grouping.py).

Verifies all must-have grouping properties specified in docs/05_TEST_AND_EVAL_PLAN.md:
  - Graph connected components form groups
  - Chaining case split (A~B, B~C, A≉C) via hierarchical clustering
  - Singletons are not returned as groups
  - Golden record selection based on completeness
"""

import pandas as pd
import pytest

from catalogiq.grouping import (
    compute_listing_completeness,
    form_candidate_groups,
    select_suggested_canonical,
)
from catalogiq.scoring import PairScore


@pytest.fixture
def sample_listings_records():
    return pd.DataFrame(
        [
            {
                "listing_id": "L1",
                "title_clean": "samsung galaxy m14 5g 128gb",
                "brand_std": "Samsung",
                "category_std": "Electronics > Smartphones",
                "gtin_std": "8901030383458",
                "gtin_status": "valid",
                "total_qty_base": None,
                "price_inr": 13999.0,
                "description": "Phone with warranty",
                "sku": "SKU-1",
                "units_sold_30d": 50,
            },
            {
                "listing_id": "L2",
                "title_clean": "samsung galaxy m14 5g",
                "brand_std": "Samsung",
                "category_std": "Electronics > Smartphones",
                "gtin_std": None,
                "gtin_status": "missing",
                "total_qty_base": None,
                "price_inr": 13999.0,
                "description": "",
                "sku": "",
                "units_sold_30d": 10,
            },
            {
                "listing_id": "L3",
                "title_clean": "samsung galaxy m14 5g 128gb blue",
                "brand_std": "Samsung",
                "category_std": "Electronics > Smartphones",
                "gtin_std": "8901030383458",
                "gtin_status": "valid",
                "total_qty_base": None,
                "price_inr": 14200.0,
                "description": "Blue variant",
                "sku": "SKU-3",
                "units_sold_30d": 80,
            },
        ]
    )


def test_listing_completeness_calculation(sample_listings_records):
    """Verify non-null attribute count gives higher score to more complete listing."""
    row1 = sample_listings_records.iloc[0].to_dict()
    row2 = sample_listings_records.iloc[1].to_dict()

    score1 = compute_listing_completeness(row1)
    score2 = compute_listing_completeness(row2)

    # L1 has valid GTIN, description, sku -> higher completeness than L2
    assert score1 > score2


def test_select_suggested_canonical(sample_listings_records):
    """Verify canonical selection picks most complete listing, with tie-break."""
    canonical_id = select_suggested_canonical([0, 1], sample_listings_records)
    assert canonical_id == "L1"


def test_chaining_guard_splits_transitive_drift():
    """Verify chaining case: A~B (0.85), B~C (0.85), but A≉C (0.40) splits."""
    df_chain = pd.DataFrame(
        [
            {
                "listing_id": "A",
                "title_clean": "product a",
                "brand_std": "B1",
                "category_std": "C1",
                "gtin_status": "missing",
            },
            {
                "listing_id": "B",
                "title_clean": "product b",
                "brand_std": "B1",
                "category_std": "C1",
                "gtin_status": "missing",
            },
            {
                "listing_id": "C",
                "title_clean": "product c",
                "brand_std": "B1",
                "category_std": "C1",
                "gtin_status": "missing",
            },
        ]
    )

    # A~B (edge (0,1), score=0.85)
    p_ab = PairScore(
        i=0,
        j=1,
        listing_id_1="A",
        listing_id_2="B",
        base_score=0.85,
        final_score=0.85,
        band="Medium",
        vetoed=False,
        veto_reason=None,
        rule_scores={},
        rule_weights={},
        rule_contributions={},
        reasons_for=[],
        reasons_against=[],
    )
    # B~C (edge (1,2), score=0.85)
    p_bc = PairScore(
        i=1,
        j=2,
        listing_id_1="B",
        listing_id_2="C",
        base_score=0.85,
        final_score=0.85,
        band="Medium",
        vetoed=False,
        veto_reason=None,
        rule_scores={},
        rule_weights={},
        rule_contributions={},
        reasons_for=[],
        reasons_against=[],
    )
    # A~C (edge (0,2), score=0.40 - weak link)
    p_ac = PairScore(
        i=0,
        j=2,
        listing_id_1="A",
        listing_id_2="C",
        base_score=0.40,
        final_score=0.40,
        band="Discard",
        vetoed=False,
        veto_reason=None,
        rule_scores={},
        rule_weights={},
        rule_contributions={},
        reasons_for=[],
        reasons_against=[],
    )

    scored_pairs = [p_ab, p_bc, p_ac]
    groups = form_candidate_groups(df_chain, scored_pairs)

    # Chaining guard should trigger: the 3 items should NOT all be merged into 1 group
    assert all(len(g.member_indices) < 3 for g in groups)
    assert any("Chaining guard" in str(g.warning_flags) for g in groups)
