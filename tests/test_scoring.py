"""Unit tests for explainable rule-based scoring and veto logic (src/catalogiq/scoring.py).

Verifies all must-have scoring cases specified in docs/05_TEST_AND_EVAL_PLAN.md:
  - Identical records -> score >= 0.97
  - Same GTIN floor -> score >= 0.97
  - GTIN conflict -> VETO (score = 0.0)
  - Quantity conflict -> VETO (score = 0.0)
  - Variant conflict -> capped at <= 0.55
  - Brand conflict -> capped at <= 0.50
  - Missing evidence exclusion (missing attributes excluded from denominator)
  - Symmetry: score(A, B) == score(B, A)
"""

import numpy as np
import pytest

from catalogiq.scoring import score_pair


@pytest.fixture
def base_listing():
    return {
        "listing_id": "LST-001",
        "title_clean": "samsung galaxy m14 5g 128gb blue",
        "brand_std": "Samsung",
        "category_std": "Electronics > Smartphones",
        "gtin_std": "8901030383458",
        "gtin_status": "valid",
        "total_qty_base": None,
        "base_unit": None,
        "price_inr": 13999.0,
        "model_tokens": "m14,5g",
        "variant_tokens": "128gb,blue",
    }


def test_identical_records_score_high(base_listing):
    """Verify identical records score >= 0.97."""
    res = score_pair(base_listing, base_listing)
    assert res.final_score >= 0.97
    assert res.band == "High"
    assert res.vetoed is False


def test_gtin_match_floor(base_listing):
    """Verify matching valid GTIN floors score at 0.97 even with lower title similarity."""
    listing_mod = dict(base_listing)
    listing_mod["title_clean"] = "galaxy phone samsung 128gb blue"
    res = score_pair(base_listing, listing_mod)
    assert res.final_score >= 0.97
    assert any("Identical valid GTIN" in r for r in res.reasons_for)


def test_gtin_conflict_veto(base_listing):
    """Verify conflicting valid GTINs trigger an immediate VETO (score = 0.0)."""
    listing_diff_gtin = dict(base_listing)
    listing_diff_gtin["gtin_std"] = "8901030383465"  # Different valid GTIN
    listing_diff_gtin["gtin_status"] = "valid"

    res = score_pair(base_listing, listing_diff_gtin)
    assert res.vetoed is True
    assert res.final_score == 0.0
    assert res.band == "Discard"
    assert "Conflicting valid GTINs" in (res.veto_reason or "")


def test_quantity_conflict_veto():
    """Verify pack size mismatch (> 2%) triggers an immediate VETO."""
    item1 = {
        "listing_id": "L1",
        "title_clean": "maggi 2-minute instant noodles 70g",
        "brand_std": "Maggi",
        "category_std": "Grocery > Snacks",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": 70.0,
        "base_unit": "g",
        "price_inr": 14.0,
        "model_tokens": "",
        "variant_tokens": "70g",
    }
    item2 = dict(item1)
    item2["listing_id"] = "L2"
    item2["title_clean"] = "maggi 2-minute instant noodles 140g"
    item2["total_qty_base"] = 140.0
    item2["variant_tokens"] = "140g"

    res = score_pair(item1, item2)
    assert res.vetoed is True
    assert res.final_score == 0.0
    assert "Different pack size" in (res.veto_reason or "")


def test_variant_conflict_cap():
    """Verify conflicting variant tokens (e.g. 128GB vs 256GB) cap score at <= 0.55."""
    item1 = {
        "listing_id": "L1",
        "title_clean": "samsung galaxy m14 5g 128gb",
        "brand_std": "Samsung",
        "category_std": "Electronics > Smartphones",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": None,
        "base_unit": None,
        "price_inr": 13999.0,
        "model_tokens": "m14,5g",
        "variant_tokens": "128gb",
    }
    item2 = dict(item1)
    item2["listing_id"] = "L2"
    item2["title_clean"] = "samsung galaxy m14 5g 256gb"
    item2["variant_tokens"] = "256gb"

    res = score_pair(item1, item2)
    assert res.final_score <= 0.55
    assert res.band in ("Low", "Discard")


def test_brand_conflict_cap():
    """Verify conflicting brands cap score at <= 0.50."""
    item1 = {
        "listing_id": "L1",
        "title_clean": "wireless bluetooth earbuds anc",
        "brand_std": "boAt",
        "category_std": "Electronics > Headphones",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": None,
        "base_unit": None,
        "price_inr": 1999.0,
        "model_tokens": "",
        "variant_tokens": "",
    }
    item2 = dict(item1)
    item2["listing_id"] = "L2"
    item2["brand_std"] = "Noise"

    res = score_pair(item1, item2)
    assert res.final_score <= 0.50


def test_missing_evidence_exclusion():
    """Verify missing fields are excluded from denominator rather than penalized."""
    item_full = {
        "listing_id": "L1",
        "title_clean": "maggi noodles 70g",
        "brand_std": "Maggi",
        "category_std": "Grocery > Snacks",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": 70.0,
        "base_unit": "g",
        "price_inr": 14.0,
        "model_tokens": "",
        "variant_tokens": "",
    }
    item_missing_price = dict(item_full)
    item_missing_price["price_inr"] = np.nan

    res = score_pair(item_full, item_missing_price)
    # Price proximity rule should be excluded from active weights
    assert "price_prox" not in res.rule_weights or res.rule_scores["price_prox"] is None
    # Score should remain high because all present fields agree
    assert res.final_score >= 0.90


def test_scoring_symmetry(base_listing):
    """Verify score_pair(A, B) == score_pair(B, A)."""
    item2 = {
        "listing_id": "L2",
        "title_clean": "samsung galaxy m14 5g phone 128gb",
        "brand_std": "Samsung",
        "category_std": "Electronics > Smartphones",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": None,
        "base_unit": None,
        "price_inr": 14500.0,
        "model_tokens": "m14,5g",
        "variant_tokens": "128gb",
    }
    score_ab = score_pair(base_listing, item2)
    score_ba = score_pair(item2, base_listing)

    assert score_ab.final_score == score_ba.final_score
    assert score_ab.base_score == score_ba.base_score
    assert score_ab.vetoed == score_ba.vetoed
    assert score_ab.band == score_ba.band


def test_discriminative_residual_token_conflict_cap():
    """Verify differing residual tokens (e.g. Midnight vs Starlight) cap score at <= 0.55."""
    item1 = {
        "listing_id": "L1",
        "title_clean": "apple iphone 13 midnight",
        "brand_std": "Apple",
        "category_std": "Electronics > Smartphones",
        "gtin_std": None,
        "gtin_status": "missing",
        "total_qty_base": None,
        "base_unit": None,
        "price_inr": 59999.0,
        "model_tokens": "iphone,13",
        "variant_tokens": "",
    }
    item2 = dict(item1)
    item2["listing_id"] = "L2"
    item2["title_clean"] = "apple iphone 13 starlight"

    res = score_pair(item1, item2)
    assert res.final_score <= 0.55
    assert res.band in ("Low", "Discard")
    assert any("Distinctive residual tokens" in r for r in res.reasons_against)

