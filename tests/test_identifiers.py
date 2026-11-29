"""Unit tests for identifier standardization and checksum validation (src/catalogiq/standardize/identifiers.py).

Verifies all must-have cases specified in docs/05_TEST_AND_EVAL_PLAN.md.
"""

from catalogiq.standardize.identifiers import (
    compute_gs1_checksum,
    standardize_gtin,
    standardize_sku,
)


def test_gtin_checksum_calculation():
    """Verify standard GS1 mod-10 check digit calculation."""
    # EAN-13: 890103038345 -> check digit 8
    assert compute_gs1_checksum("890103038345") == 8
    # GTIN-8: 9638507 -> check digit 4
    assert compute_gs1_checksum("9638507") == 4
    # GTIN-14: 1089010303834 -> check digit 8
    assert compute_gs1_checksum("1089010303834") == 8


def test_valid_gtin_formats_pass():
    """Verify valid GTIN-8, 12, 13, and 14 pass validation."""
    # EAN-13
    gtin, status = standardize_gtin("8901030383458")
    assert status == "valid"
    assert gtin == "8901030383458"

    # GTIN-8
    gtin, status = standardize_gtin("96385074")
    assert status == "valid"
    assert gtin == "96385074"

    # GTIN-12 (UPC) padded with leading zero to 13 digits
    gtin, status = standardize_gtin("012345678905")
    assert status == "valid"
    assert gtin == "0012345678905"


def test_corrupted_gtin_detected():
    """Verify bad checksums and corrupted digits are marked invalid."""
    # Bad check digit: 8 replaced with 7
    gtin, status = standardize_gtin("8901030383457")
    assert status == "invalid"

    # Too short / too long digits
    gtin, status = standardize_gtin("12345")
    assert status == "invalid"


def test_excel_scientific_notation_marked_invalid():
    """Verify Excel corruption (e.g. 8.90E+12) is rejected as invalid."""
    gtin, status = standardize_gtin("8.90E+12")
    assert status == "invalid"

    gtin, status = standardize_gtin("8.90103E+12")
    assert status == "invalid"


def test_gtin_with_whitespace_and_hyphens():
    """Verify formatting artifacts like spaces and dashes are stripped."""
    gtin, status = standardize_gtin("890-1030-38345-8")
    assert status == "valid"
    assert gtin == "8901030383458"

    gtin, status = standardize_gtin("  8901030383458  ")
    assert status == "valid"
    assert gtin == "8901030383458"


def test_missing_gtin_status():
    """Verify empty and null representations map to 'missing'."""
    for empty in [None, "", "   ", "nan", "NaN", "null", "none"]:
        gtin, status = standardize_gtin(empty)
        assert status == "missing"
        assert gtin is None


def test_sku_standardization():
    """Verify SKU is stripped, uppercase, and treated as local."""
    assert standardize_sku("  slr-app-991  ") == "SLR-APP-991"
    assert standardize_sku("") is None
    assert standardize_sku(None) is None
