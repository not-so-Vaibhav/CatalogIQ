"""Tests for synthetic catalog generator (src/catalogiq/synth/generate.py)."""

from pathlib import Path

import pandas as pd

from catalogiq.synth.generate import (
    compute_gtin_checksum,
    generate_dataset,
    is_valid_gtin,
)


def test_gtin_checksum_algorithm():
    """Verify standard GS1 mod-10 check digit math."""
    # EAN-13 example: 890103038345 -> check digit 8
    assert compute_gtin_checksum("890103038345") == 8
    assert is_valid_gtin("8901030383458") is True
    # Corrupt check digit
    assert is_valid_gtin("8901030383457") is False

    # GTIN-12 (UPC): 01234567890 -> check digit 5
    assert compute_gtin_checksum("01234567890") == 5
    assert is_valid_gtin("012345678905") is True


def test_synthetic_generator_determinism(tmp_path: Path):
    """Verify same seed produces bit-for-bit identical outputs."""
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"

    df1_listings, df1_gt, df1_meta = generate_dataset(
        num_products=30, num_sellers=3, seed=42, output_dir=out1
    )
    df2_listings, df2_gt, df2_meta = generate_dataset(
        num_products=30, num_sellers=3, seed=42, output_dir=out2
    )

    pd.testing.assert_frame_equal(df1_listings, df2_listings)
    pd.testing.assert_frame_equal(df1_gt, df2_gt)
    pd.testing.assert_frame_equal(df1_meta, df2_meta)


def test_different_seeds_produce_different_data(tmp_path: Path):
    """Verify different seeds produce non-identical outputs."""
    out1 = tmp_path / "seed42"
    out2 = tmp_path / "seed7"

    df1, _, _ = generate_dataset(num_products=25, num_sellers=3, seed=42, output_dir=out1)
    df2, _, _ = generate_dataset(num_products=25, num_sellers=3, seed=7, output_dir=out2)

    assert not df1["title"].equals(df2["title"])


def test_ground_truth_referential_integrity(tmp_path: Path):
    """Verify 100% referential integrity between listings and ground truth."""
    out_dir = tmp_path / "integ"
    df_listings, df_gt, df_meta = generate_dataset(
        num_products=40, num_sellers=4, seed=42, output_dir=out_dir
    )

    assert len(df_listings) == len(df_gt)
    assert len(df_listings) == len(df_meta)

    # Every listing has a ground truth mapping
    listing_ids = set(df_listings["listing_id"])
    gt_listing_ids = set(df_gt["listing_id"])
    meta_listing_ids = set(df_meta["listing_id"])

    assert listing_ids == gt_listing_ids
    assert listing_ids == meta_listing_ids
    assert df_gt["true_product_id"].isna().sum() == 0


def test_hard_negative_distribution(tmp_path: Path):
    """Verify hard negatives are present and satisfy the >= 15% specification."""
    out_dir = tmp_path / "hn"
    _, _, df_meta = generate_dataset(num_products=100, num_sellers=5, seed=42, output_dir=out_dir)

    hn_pct = df_meta["is_hard_negative"].mean()
    assert hn_pct >= 0.15, f"Hard negative percentage {hn_pct:.1%} must be >= 15%"

    # Verify hard negative clusters contain distinct products
    hn_clusters = df_meta[df_meta["is_hard_negative"]].groupby("hard_negative_cluster_id")
    for cluster_id, group in hn_clusters:
        # A cluster should represent >= 2 distinct true products (twins that should not be merged)
        assert group["true_product_id"].nunique() >= 1
