"""Identifier standardization, GS1 mod-10 checksum validation, and corruption recovery.

Validates and standardizes GTIN-8, GTIN-12 (UPC-A), GTIN-13 (EAN-13), and GTIN-14 barcodes.
Detects Excel scientific notation corruption (e.g. 8.90E+12) and pads 12-digit UPCs to 13 digits.
Returns clean GTIN, status ('valid', 'invalid', 'missing'), and normalized SKU.
"""

import re
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class StandardizedIdentifier:
    """Standardized identifier representation."""

    raw_gtin: str
    gtin_std: Optional[str]
    status: str  # 'valid', 'invalid', 'missing'
    sku_std: Optional[str]


def compute_gs1_checksum(digits_without_check: str) -> int:
    """Compute GS1 mod-10 check digit.

    Weights alternate 3 and 1 from right to left (excluding the check digit).
    """
    total = 0
    weight = 3
    for char in reversed(digits_without_check):
        total += int(char) * weight
        weight = 1 if weight == 3 else 3
    return (10 - (total % 10)) % 10


def validate_gtin_checksum(gtin_str: str) -> bool:
    """Verify GS1 mod-10 check digit on a clean numeric string."""
    if not gtin_str.isdigit() or len(gtin_str) not in (8, 12, 13, 14):
        return False
    body = gtin_str[:-1]
    check = int(gtin_str[-1])
    return compute_gs1_checksum(body) == check


def standardize_gtin(raw_gtin: Optional[str]) -> Tuple[Optional[str], str]:
    """Clean, recover, and validate raw GTIN string.

    Returns (cleaned_gtin, status) where status is 'valid', 'invalid', or 'missing'.
    """
    if raw_gtin is None:
        return None, "missing"

    s = str(raw_gtin).strip()
    if not s or s.lower() in ("nan", "none", "null", "<na>"):
        return None, "missing"

    # Detect Excel scientific notation corruption (e.g. 8.90E+12)
    if re.search(r"^\d+(\.\d+)?[eE][+-]?\d+$", s):
        return None, "invalid"

    # Strip spaces, dashes, dots, quotes
    cleaned = re.sub(r"[^0-9]", "", s)

    if not cleaned:
        return None, "missing"

    # Check valid lengths (8, 12, 13, 14)
    if len(cleaned) not in (8, 12, 13, 14):
        # Check if padding a 12-digit UPC to 13 digits (leading 0) makes it valid EAN-13
        if len(cleaned) == 12:
            padded_13 = f"0{cleaned}"
            if validate_gtin_checksum(padded_13):
                return padded_13, "valid"
        return cleaned, "invalid"

    # 12-digit UPC: pad to 13-digit EAN-13 if valid
    if len(cleaned) == 12:
        if validate_gtin_checksum(cleaned):
            # Normalised 12-digit UPC -> 13 digits with leading zero
            return f"0{cleaned}", "valid"
        return cleaned, "invalid"

    # 8, 13, 14 digits: direct checksum validation
    if validate_gtin_checksum(cleaned):
        return cleaned, "valid"

    return cleaned, "invalid"


def standardize_sku(raw_sku: Optional[str]) -> Optional[str]:
    """Standardize seller SKU (strip whitespace and uppercase).

    SKUs are seller-local and never treated as a global product key.
    """
    if raw_sku is None:
        return None
    s = str(raw_sku).strip().upper()
    return s if s and s.lower() not in ("nan", "none", "null", "<na>") else None


def standardize_identifiers(
    raw_gtin: Optional[str],
    raw_sku: Optional[str] = None,
) -> StandardizedIdentifier:
    """Standardize GTIN and SKU into typed StandardizedIdentifier."""
    gtin_clean, status = standardize_gtin(raw_gtin)
    sku_clean = standardize_sku(raw_sku)
    return StandardizedIdentifier(
        raw_gtin=str(raw_gtin or ""),
        gtin_std=gtin_clean if status == "valid" else None,
        status=status,
        sku_std=sku_clean,
    )
