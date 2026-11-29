"""Price string parsing, currency cleaning, and conversion to standard float INR values.

Handles currency formats such as:
  ₹1,299, Rs. 1299/-, Rs.1299, INR 1299.00, 1299.00
Malformed or unparseable inputs return np.nan.
"""

import re
from typing import Optional, Union

import numpy as np


def parse_price(raw_price: Union[str, float, int, None]) -> Optional[float]:
    """Parse raw price representation into a float in INR.

    Returns None / np.nan if unparseable.
    """
    if raw_price is None or (isinstance(raw_price, float) and np.isnan(raw_price)):
        return np.nan

    if isinstance(raw_price, (int, float)):
        val = float(raw_price)
        return val if val >= 0 else np.nan

    s = str(raw_price).strip()
    if not s or s.lower() in ("nan", "none", "null", "<na>", "free"):
        return np.nan

    # Negative prices are invalid
    if "-" in s and not s.endswith("/-"):
        return np.nan

    # 1. Clean prefixes and symbols
    # Strip ₹, Rs, Rs., INR, /-
    cleaned = re.sub(r"(?i)\brs\.?\s*", "", s)
    cleaned = re.sub(r"[₹,]", "", cleaned)
    cleaned = re.sub(r"(?i)\binr\s*", "", cleaned)
    cleaned = re.sub(r"/-\s*$", "", cleaned)
    cleaned = cleaned.strip()

    # 2. Extract numeric pattern (digits with optional single decimal point)
    m = re.search(r"^\d+(?:\.\d+)?$", cleaned)
    if m:
        try:
            val = float(m.group(0))
            return val if val >= 0 else np.nan
        except ValueError:
            return np.nan

    # Fallback search for any embedded price number
    m_sub = re.search(r"(\d+(?:\.\d{1,2})?)", cleaned)
    if m_sub:
        try:
            return float(m_sub.group(1))
        except ValueError:
            pass

    return np.nan
