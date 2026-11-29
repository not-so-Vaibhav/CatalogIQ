"""Category standardization, taxonomy alignment, and synonym resolution.

Maps raw category strings and title keywords to a canonical 2-level taxonomy
(Parent > Leaf) defined in config/categories.yaml. Unknown categories map to 'Uncategorised'.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set

from rapidfuzz import fuzz

from catalogiq.config import load_categories_config


class CategoryResolver:
    """Thread-safe category mapper adhering to 2-level canonical taxonomy."""

    def __init__(self, categories_yaml_path: Optional[Path] = None):
        cfg = load_categories_config(categories_yaml_path)
        self.taxonomy: Dict[str, List[str]] = cfg.taxonomy
        self.synonyms: Dict[str, str] = {}

        # Canonical paths: Parent > Leaf
        self.canonical_paths: Set[str] = set()
        self.leaf_to_path: Dict[str, str] = {}

        for parent, leaves in self.taxonomy.items():
            for leaf in leaves:
                full_path = f"{parent} > {leaf}"
                self.canonical_paths.add(full_path)
                self.leaf_to_path[leaf.lower()] = full_path
                self.synonyms[leaf.lower()] = full_path
                self.synonyms[full_path.lower()] = full_path

        # Add synonyms from config
        for raw_syn, target_path in cfg.synonyms.items():
            self.synonyms[raw_syn.strip().lower()] = target_path

    def resolve(
        self,
        raw_category: Optional[str] = None,
        title: Optional[str] = None,
    ) -> str:
        """Resolve raw category string or title keywords to canonical Parent > Leaf taxonomy."""
        # 1. Direct synonym match on raw_category
        if raw_category and isinstance(raw_category, str):
            clean_cat = raw_category.strip().lower()
            if clean_cat in self.synonyms:
                return self.synonyms[clean_cat]

            # Try stripping slashes / arrows
            normalized = re.sub(r"[\/>-]", " ", clean_cat)
            normalized = re.sub(r"\s+", " ", normalized).strip()
            if normalized in self.synonyms:
                return self.synonyms[normalized]

            # Leaf exact match
            for leaf_l, path in self.leaf_to_path.items():
                if leaf_l in clean_cat or clean_cat in leaf_l:
                    return path

            # Fuzzy match against known synonyms
            for syn, path in self.synonyms.items():
                if fuzz.ratio(clean_cat, syn) >= 88:
                    return path

        # 2. Keyword fallback in title
        if title and isinstance(title, str):
            clean_title = title.lower()
            # Check high-specificity keywords in title
            for syn, path in sorted(self.synonyms.items(), key=lambda x: len(x[0]), reverse=True):
                # Only check multi-char words to avoid single letter false positives
                if len(syn) >= 4 and re.search(r"\b" + re.escape(syn) + r"\b", clean_title):
                    return path

        return "Uncategorised"


# Global singleton instance
_GLOBAL_CATEGORY_RESOLVER: Optional[CategoryResolver] = None


def get_category_resolver() -> CategoryResolver:
    """Return shared CategoryResolver instance."""
    global _GLOBAL_CATEGORY_RESOLVER
    if _GLOBAL_CATEGORY_RESOLVER is None:
        _GLOBAL_CATEGORY_RESOLVER = CategoryResolver()
    return _GLOBAL_CATEGORY_RESOLVER


def resolve_category(raw_category: Optional[str] = None, title: Optional[str] = None) -> str:
    """Resolve raw category or title to canonical category path."""
    return get_category_resolver().resolve(raw_category, title)
