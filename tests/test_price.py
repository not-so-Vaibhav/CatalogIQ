"""Unit tests for price string parsing (src/catalogiq/standardize/price.py).

Verifies all must-have cases specified in docs/05_TEST_AND_EVAL_PLAN.md.
"""

import numpy as np

from catalogiq.standardize.price import parse_price


def test_standard_indian_currency_formats():
    """Verify ₹1,299, Rs.1299/-, Rs. 1299, INR 1299.00, 1299.00."""
    test_cases = [
        ("₹1,299", 1299.0),
        ("₹ 1,299.00", 1299.0),
        ("Rs.1299/-", 1299.0),
        ("Rs. 1299", 1299.0),
        ("INR 1299.00", 1299.0),
        ("1299.00", 1299.0),
        ("1299", 1299.0),
        ("₹14", 14.0),
        ("Rs. 45.50/-", 45.50),
    ]
    for raw_str, expected in test_cases:
        val = parse_price(raw_str)
        assert val == expected, f"Failed for '{raw_str}': got {val}, expected {expected}"


def test_invalid_or_garbage_price_returns_nan():
    """Verify unparseable and garbage price strings return np.nan."""
    invalid_cases = [
        "Free",
        "N/A",
        "Price on request",
        "abc",
        "",
        "   ",
        None,
        "-150",
    ]
    for inv in invalid_cases:
        val = parse_price(inv)
        assert np.isnan(val), f"Expected NaN for '{inv}', got {val}"
