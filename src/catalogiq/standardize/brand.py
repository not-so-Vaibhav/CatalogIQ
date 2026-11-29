"""Brand extraction, alias normalization, and fuzzy dictionary resolution.

Resolves free-text and messy brand inputs against canonical directory (config/brands.yaml).
Falls back to title tokens with fuzzy matching (threshold >= 90) but strictly returns
None if unknown (never guesses).
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from rapidfuzz import fuzz

from catalogiq.config import load_brands_config


class BrandResolver:
    """Thread-safe, cached resolver for canonical brands."""

    def __init__(self, brands_yaml_path: Optional[Path] = None):
        cfg = load_brands_config(brands_yaml_path)
        self.canonical_brands: Set[str] = set()
        self.alias_to_canonical: Dict[str, str] = {}
        self.brand_lookup_list: List[Tuple[str, str]] = []  # (alias_lower, canonical)

        for canonical, entry in cfg.brands.items():
            self.canonical_brands.add(canonical)
            # Add self as alias
            self.alias_to_canonical[canonical.lower()] = canonical
            self.brand_lookup_list.append((canonical.lower(), canonical))
            for alias in entry.aliases:
                clean_alias = alias.strip().lower()
                if clean_alias:
                    self.alias_to_canonical[clean_alias] = canonical
                    self.brand_lookup_list.append((clean_alias, canonical))

        # Sort aliases by descending length so multi-word brands match first
        self.brand_lookup_list.sort(key=lambda x: len(x[0]), reverse=True)

    def resolve(
        self,
        raw_brand: Optional[str] = None,
        title: Optional[str] = None,
        fuzzy_threshold: float = 90.0,
    ) -> Optional[str]:
        """Resolve raw brand field or title into a canonical brand name.

        Returns None if no canonical brand can be identified with high confidence.
        """
        # Step 1: Check brand field exact/alias match
        if raw_brand and isinstance(raw_brand, str):
            clean_b = re.sub(r"[^\w\s-]", "", raw_brand.strip().lower())
            if clean_b in self.alias_to_canonical:
                return self.alias_to_canonical[clean_b]

            # Direct check against lookup list
            for alias_l, canonical in self.brand_lookup_list:
                if clean_b == alias_l:
                    return canonical

            # Fuzzy match against known brand aliases
            best_canonical = None
            best_score = 0.0
            for alias_l, canonical in self.brand_lookup_list:
                # Use WRatio for case/punctuation insensitivity
                score = fuzz.WRatio(clean_b, alias_l)
                if score > best_score and score >= fuzzy_threshold:
                    best_score = score
                    best_canonical = canonical
            if best_canonical:
                return best_canonical

        # Step 2: Search title for known brand aliases
        if title and isinstance(title, str):
            clean_title = re.sub(r"[^\w\s-]", " ", title.lower())
            # Check multi-word brand aliases first
            for alias_l, canonical in self.brand_lookup_list:
                pattern = r"\b" + re.escape(alias_l) + r"\b"
                if re.search(pattern, clean_title):
                    return canonical

            # Title prefix check with fuzzy match
            title_prefix = " ".join(clean_title.split()[:3])
            best_canonical = None
            best_score = 0.0
            for alias_l, canonical in self.brand_lookup_list:
                score = fuzz.token_set_ratio(alias_l, title_prefix)
                if score > best_score and score >= fuzzy_threshold:
                    best_score = score
                    best_canonical = canonical
            if best_canonical:
                return best_canonical

        # Unknown -> None (never guess)
        return None


# Global singleton instance
_GLOBAL_RESOLVER: Optional[BrandResolver] = None


def get_brand_resolver() -> BrandResolver:
    """Return shared BrandResolver instance."""
    global _GLOBAL_RESOLVER
    if _GLOBAL_RESOLVER is None:
        _GLOBAL_RESOLVER = BrandResolver()
    return _GLOBAL_RESOLVER


def resolve_brand(
    raw_brand: Optional[str] = None,
    title: Optional[str] = None,
    fuzzy_threshold: float = 90.0,
) -> Optional[str]:
    """Resolve raw brand or title string to canonical brand name."""
    return get_brand_resolver().resolve(raw_brand, title, fuzzy_threshold=fuzzy_threshold)
