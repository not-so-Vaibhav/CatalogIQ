"""Unit parsing, composite pack detection, fractional conversion, and base-unit normalization.

Handles e-commerce quantity expressions such as:
  500g, 0.5 kg, 1/2 kg, ½kg, 500 GMS, 6 x 200 ml, pack of 6, 2*500g, 1.5L, 750 ml
Converts to standard SI base units (g, ml, pc) and calculates total net quantity.
"""

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

import pandas as pd


@dataclass
class ParsedQuantity:
    """Standardized representation of product quantity and pack configuration."""

    qty_value: Optional[float]  # Single item quantity in specified unit (e.g. 200.0)
    qty_unit: Optional[str]  # Canonical unit name (e.g. 'ml', 'g', 'pc')
    pack_count: int  # Multipack count (default 1)
    total_qty_base: Optional[float]  # Total net quantity converted to base unit (e.g. 1200.0)
    base_unit: Optional[str]  # Canonical base unit ('g', 'ml', 'pc')


# Standard fraction lookup
FRACTIONS_MAP = {
    "½": 0.5,
    "¼": 0.25,
    "¾": 0.75,
    "1/2": 0.5,
    "1/4": 0.25,
    "3/4": 0.75,
    "1/3": 0.333,
    "2/3": 0.667,
}

# Unit alias mapping with multipliers to base units
UNIT_FACTORS = {
    # Mass -> base: g
    "g": ("g", 1.0),
    "gm": ("g", 1.0),
    "gms": ("g", 1.0),
    "gram": ("g", 1.0),
    "grams": ("g", 1.0),
    "kg": ("g", 1000.0),
    "kgs": ("g", 1000.0),
    "kilo": ("g", 1000.0),
    "kilogram": ("g", 1000.0),
    "kilograms": ("g", 1000.0),
    "mg": ("g", 0.001),
    "mgs": ("g", 0.001),
    "oz": ("g", 28.3495),
    "lb": ("g", 453.592),
    "lbs": ("g", 453.592),
    # Volume -> base: ml
    "ml": ("ml", 1.0),
    "mls": ("ml", 1.0),
    "millilitre": ("ml", 1.0),
    "millilitres": ("ml", 1.0),
    "milliliter": ("ml", 1.0),
    "milliliters": ("ml", 1.0),
    "l": ("ml", 1000.0),
    "lt": ("ml", 1000.0),
    "ltr": ("ml", 1000.0),
    "ltrs": ("ml", 1000.0),
    "litre": ("ml", 1000.0),
    "litres": ("ml", 1000.0),
    "liter": ("ml", 1000.0),
    "liters": ("ml", 1000.0),
    # Count -> base: pc
    "pc": ("pc", 1.0),
    "pcs": ("pc", 1.0),
    "piece": ("pc", 1.0),
    "pieces": ("pc", 1.0),
    "count": ("pc", 1.0),
    "ct": ("pc", 1.0),
    "unit": ("pc", 1.0),
    "units": ("pc", 1.0),
    "tablet": ("pc", 1.0),
    "tablets": ("pc", 1.0),
    "capsule": ("pc", 1.0),
    "capsules": ("pc", 1.0),
    "sachet": ("pc", 1.0),
    "sachets": ("pc", 1.0),
    "pack": ("pc", 1.0),
    "pk": ("pc", 1.0),
}


def _parse_numeric_value(val_str: str) -> Optional[float]:
    """Parse numeric string including floats, integers, and fractions."""
    val_str = val_str.strip()
    if val_str in FRACTIONS_MAP:
        return FRACTIONS_MAP[val_str]
    if "/" in val_str:
        try:
            return float(Fraction(val_str))
        except (ValueError, ZeroDivisionError):
            return None
    try:
        return float(val_str)
    except ValueError:
        return None


# Compiled Regex Patterns
UNITS_REGEX_STR = (
    r"(?:kg|kgs|kilo|kilogram|kilograms|g|gm|gms|gram|grams|mg|mgs|oz|lb|lbs|"
    r"ml|mls|millilitre|millilitres|milliliter|milliliters|l|lt|ltr|ltrs|litre|litres|liter|liters|"
    r"pc|pcs|piece|pieces|count|ct|unit|units|tablet|tablets|capsule|capsules|sachet|sachets|pack|pk)"
)

# Pattern 1: Multi-pack with multiplier before or after (e.g. 6 x 200 ml, 6x200ml, 2*500g, 4 * 75g)
RE_MULTIPACK_1 = re.compile(
    rf"\b(\d+)\s*(?:x|\*)\s*(\d+(?:\.\d+)?|\d+/\d+|[½¼¾])\s*({UNITS_REGEX_STR})\b",
    re.IGNORECASE,
)

# Pattern 2: Unit followed by pack notation (e.g. 200 ml (Pack Of 6), 200ml x 6, 75g pack of 4)
RE_MULTIPACK_2 = re.compile(
    rf"\b(\d+(?:\.\d+)?|\d+/\d+|[½¼¾])\s*({UNITS_REGEX_STR})\s*(?:x|\*|\(pack\s+of|pack\s+of|set\s+of)\s*(\d+)\)?",
    re.IGNORECASE,
)

# Pattern 3: Standalone "Pack of N" or "N pk" (e.g. Pack of 6, 6pk)
RE_PACK_OF_N = re.compile(
    r"\b(?:pack\s+of|combo\s+of|set\s+of)\s*(\d+)\b|\b(\d+)\s*(?:pk|pack|pcs|pieces)\b",
    re.IGNORECASE,
)

# Pattern 4: Standard single unit (e.g. 500g, 0.5 kg, 1/2 kg, ½kg, 1.5L)
RE_SINGLE_UNIT = re.compile(
    rf"\b(\d+(?:\.\d+)?|\d+/\d+|[½¼¾])\s*({UNITS_REGEX_STR})\b",
    re.IGNORECASE,
)


def parse_quantity(
    text: Optional[str],
    unit_hint: Optional[str] = None,
    pack_hint: Optional[str] = None,
) -> ParsedQuantity:
    """Parse quantity, unit, pack count, and compute base unit equivalent.

    Examines text (title, unit_text, pack_text) and returns a normalized ParsedQuantity.
    If no unit is found, returns all nulls with pack_count=1.
    """
    candidates = []
    if unit_hint is not None and pd.notna(unit_hint) and str(unit_hint).strip():
        candidates.append(str(unit_hint).strip())
    if pack_hint is not None and pd.notna(pack_hint) and str(pack_hint).strip():
        candidates.append(str(pack_hint).strip())
    if text is not None and pd.notna(text) and str(text).strip():
        candidates.append(str(text).strip())

    # Use delimiter ' | ' so hints across columns never fuse into spurious multipack regex patterns
    raw_search = " | ".join(candidates)
    if not raw_search.strip():
        return ParsedQuantity(None, None, 1, None, None)

    # Preprocessing:
    # 1. Mask cellular networks (2G, 3G, 4G, 5G) so they don't trigger 'g' (grams)
    clean_search = re.sub(r"(?i)\b[2345]g\b", " ", raw_search)

    # 2. Mask digital storage (GB, TB, MB) so they don't trigger 'g'
    clean_search = re.sub(r"(?i)\b\d+\s*(?:gb|tb|mb)\b", " ", clean_search)

    # 3. Handle hyphenated unit notations e.g. 1.5-L -> 1.5 L, 500-g -> 500 g
    clean_search = re.sub(r"(\d+(?:\.\d+)?)-([a-zA-Z]+)", r"\1 \2", clean_search)

    # 1. Check Multi-pack Pattern 1 (e.g. 6 x 200 ml, 2*500g)
    m1 = RE_MULTIPACK_1.search(clean_search)
    if m1:
        pack_cnt = int(m1.group(1))
        val = _parse_numeric_value(m1.group(2))
        raw_unit = m1.group(3).lower()
        if val is not None and raw_unit in UNIT_FACTORS:
            base_u, factor = UNIT_FACTORS[raw_unit]
            total_base = round(pack_cnt * val * factor, 4)
            return ParsedQuantity(
                qty_value=val,
                qty_unit=base_u,
                pack_count=pack_cnt,
                total_qty_base=total_base,
                base_unit=base_u,
            )

    # 2. Check Multi-pack Pattern 2 (e.g. 200ml (Pack of 6), 75g pack of 4)
    m2 = RE_MULTIPACK_2.search(clean_search)
    if m2:
        val = _parse_numeric_value(m2.group(1))
        raw_unit = m2.group(2).lower()
        pack_cnt = int(m2.group(3))
        if val is not None and raw_unit in UNIT_FACTORS:
            base_u, factor = UNIT_FACTORS[raw_unit]
            total_base = round(pack_cnt * val * factor, 4)
            return ParsedQuantity(
                qty_value=val,
                qty_unit=base_u,
                pack_count=pack_cnt,
                total_qty_base=total_base,
                base_unit=base_u,
            )

    # 3. Check Standard Single Unit (e.g. 500g, 0.5 kg, 1/2 kg, 1.5L, 750 ml)
    m4 = RE_SINGLE_UNIT.search(clean_search)
    if m4:
        val = _parse_numeric_value(m4.group(1))
        raw_unit = m4.group(2).lower()
        if val is not None and raw_unit in UNIT_FACTORS:
            base_u, factor = UNIT_FACTORS[raw_unit]
            total_base = round(val * factor, 4)

            # Check if there is also an auxiliary pack count (e.g. "Pack of 4 300g")
            pack_cnt = 1
            mp = RE_PACK_OF_N.search(clean_search)
            if mp:
                cnt_str = mp.group(1) or mp.group(2)
                if cnt_str:
                    pack_cnt = int(cnt_str)
                    # If total_base is already large (e.g. 300g) and pack_cnt is 4,
                    # the stated weight is the total pack weight
                    item_val = round(val / pack_cnt, 2)
                    return ParsedQuantity(
                        qty_value=item_val,
                        qty_unit=base_u,
                        pack_count=pack_cnt,
                        total_qty_base=total_base,
                        base_unit=base_u,
                    )

            return ParsedQuantity(
                qty_value=val,
                qty_unit=base_u,
                pack_count=pack_cnt,
                total_qty_base=total_base,
                base_unit=base_u,
            )

    # 4. Check Standalone Pack of N (e.g. "Pack of 6")
    m3 = RE_PACK_OF_N.search(clean_search)
    if m3:
        cnt_str = m3.group(1) or m3.group(2)
        if cnt_str:
            pack_cnt = int(cnt_str)
            return ParsedQuantity(
                qty_value=float(pack_cnt),
                qty_unit="pc",
                pack_count=pack_cnt,
                total_qty_base=float(pack_cnt),
                base_unit="pc",
            )

    # No unit detected
    return ParsedQuantity(None, None, 1, None, None)
