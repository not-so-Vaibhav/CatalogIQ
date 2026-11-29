"""Merge and survivorship engine for CatalogIQ.

Constructs canonical golden records from approved duplicate clusters with field-level
provenance while guaranteeing the absolute immutability of original listings.
"""

import hashlib
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd

from catalogiq.grouping import CandidateGroup, compute_listing_completeness


@dataclass
class FieldProvenance:
    """Provenance audit metadata for an individual field on a canonical product."""

    field_name: str
    value: Any
    source_listing_id: str
    survivorship_rule: str  # e.g. 'shortest_frequent_title', 'majority_vote', 'first_valid_gtin', 'median_price', 'sum_consolidation'


@dataclass
class CanonicalRecord:
    """Consolidated golden product record referencing original listings."""

    canonical_product_id: str
    group_id: Optional[str]
    canonical_title: str
    brand: Optional[str]
    category: Optional[str]
    gtin: Optional[str]
    qty_value: Optional[float]
    qty_unit: Optional[str]
    base_unit: Optional[str]
    total_qty_base: Optional[float]
    median_price: float
    min_price: float
    max_price: float
    total_units_sold_30d: int
    member_count: int
    member_listing_ids: List[str]
    unique_sellers: List[str]
    field_provenance: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert canonical product to dictionary for storage and UI display."""
        return {
            "canonical_product_id": self.canonical_product_id,
            "group_id": self.group_id,
            "canonical_title": self.canonical_title,
            "brand": self.brand,
            "category": self.category,
            "gtin": self.gtin,
            "qty_value": self.qty_value,
            "qty_unit": self.qty_unit,
            "base_unit": self.base_unit,
            "total_qty_base": self.total_qty_base,
            "median_price": round(self.median_price, 2),
            "min_price": round(self.min_price, 2),
            "max_price": round(self.max_price, 2),
            "total_units_sold_30d": self.total_units_sold_30d,
            "member_count": self.member_count,
            "member_listing_ids": self.member_listing_ids,
            "unique_sellers": self.unique_sellers,
            "field_provenance": self.field_provenance,
        }


def compute_dataframe_hash(df: pd.DataFrame) -> str:
    """Compute deterministic SHA-256 hash of a dataframe to verify immutability."""
    # Serialize to deterministic CSV representation
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.sha256(csv_bytes).hexdigest()


def merge_group(
    member_records: List[Dict[str, Any]],
    group_id: str,
    canonical_product_id: Optional[str] = None,
) -> CanonicalRecord:
    """Construct golden record from a list of member listing dictionaries."""
    if not member_records:
        raise ValueError("Cannot merge empty member records")

    prod_id = canonical_product_id or f"CAN-{group_id}"
    member_lids = [str(r.get("listing_id")) for r in member_records]
    unique_sellers = sorted(
        list({str(r.get("seller_name") or r.get("seller_id")) for r in member_records})
    )

    # Pre-sort members by completeness descending, listing_id ascending for deterministic tie-breaking
    sorted_members = sorted(
        member_records,
        key=lambda r: (-compute_listing_completeness(r), str(r.get("listing_id"))),
    )
    most_complete_record = sorted_members[0]
    provenance: Dict[str, Dict[str, Any]] = {}

    # 1. Canonical Title: Shortest clean title with highest frequency
    titles = [
        str(r.get("title_clean") or r.get("title") or "").strip()
        for r in member_records
        if str(r.get("title_clean") or r.get("title") or "").strip()
    ]
    if titles:
        title_counts = Counter(titles)
        max_freq = max(title_counts.values())
        freq_candidates = [t for t, count in title_counts.items() if count == max_freq]
        # Sort by shortest length, tie-break alphabetically
        freq_candidates.sort(key=lambda x: (len(x), x))
        best_title = freq_candidates[0]

        # Find member that provided this title
        source_r = next(
            (
                r
                for r in sorted_members
                if str(r.get("title_clean") or r.get("title")).strip() == best_title
            ),
            most_complete_record,
        )
        title_source_lid = str(source_r.get("listing_id"))
    else:
        best_title = "Untitled Product"
        title_source_lid = str(most_complete_record.get("listing_id"))

    provenance["canonical_title"] = {
        "value": best_title,
        "source_listing_id": title_source_lid,
        "rule": "shortest_frequent_title",
    }

    # 2. Brand: Majority vote (ties broken by completeness)
    brands = [
        str(r.get("brand_std") or r.get("brand") or "").strip()
        for r in member_records
        if str(r.get("brand_std") or r.get("brand") or "").strip()
    ]
    if brands:
        brand_counts = Counter(brands)
        max_b_freq = max(brand_counts.values())
        b_candidates = [b for b, count in brand_counts.items() if count == max_b_freq]
        # Break ties using highest completeness member
        best_brand = next(
            (
                str(r.get("brand_std") or r.get("brand")).strip()
                for r in sorted_members
                if str(r.get("brand_std") or r.get("brand")).strip() in b_candidates
            ),
            b_candidates[0],
        )
        source_r = next(
            (
                r
                for r in sorted_members
                if str(r.get("brand_std") or r.get("brand")).strip() == best_brand
            ),
            most_complete_record,
        )
        brand_source_lid = str(source_r.get("listing_id"))
    else:
        best_brand = None
        brand_source_lid = str(most_complete_record.get("listing_id"))

    provenance["brand"] = {
        "value": best_brand,
        "source_listing_id": brand_source_lid,
        "rule": "majority_vote",
    }

    # 3. Category: Majority vote (excluding Uncategorised if possible)
    cats = [
        str(r.get("category_std") or r.get("category") or "").strip()
        for r in member_records
        if str(r.get("category_std") or r.get("category") or "").strip()
    ]
    informative_cats = [c for c in cats if c != "Uncategorised"]
    eval_cats = informative_cats if informative_cats else cats
    if eval_cats:
        cat_counts = Counter(eval_cats)
        max_c_freq = max(cat_counts.values())
        c_candidates = [c for c, count in cat_counts.items() if count == max_c_freq]
        best_cat = next(
            (
                str(r.get("category_std") or r.get("category")).strip()
                for r in sorted_members
                if str(r.get("category_std") or r.get("category")).strip() in c_candidates
            ),
            c_candidates[0],
        )
        source_r = next(
            (
                r
                for r in sorted_members
                if str(r.get("category_std") or r.get("category")).strip() == best_cat
            ),
            most_complete_record,
        )
        cat_source_lid = str(source_r.get("listing_id"))
    else:
        best_cat = "Uncategorised"
        cat_source_lid = str(most_complete_record.get("listing_id"))

    provenance["category"] = {
        "value": best_cat,
        "source_listing_id": cat_source_lid,
        "rule": "majority_vote",
    }

    # 4. Valid GTIN: First valid checksummed GTIN; fallback to first non-empty
    valid_gtin_r = next(
        (r for r in sorted_members if r.get("gtin_status") == "valid" and r.get("gtin_std")),
        None,
    )
    if valid_gtin_r:
        best_gtin = str(valid_gtin_r.get("gtin_std"))
        gtin_source_lid = str(valid_gtin_r.get("listing_id"))
        gtin_rule = "first_valid_gtin"
    else:
        non_empty_gtin_r = next(
            (
                r
                for r in sorted_members
                if r.get("gtin_std") or (r.get("gtin") and str(r.get("gtin")).strip() != "nan")
            ),
            None,
        )
        if non_empty_gtin_r:
            best_gtin = str(non_empty_gtin_r.get("gtin_std") or non_empty_gtin_r.get("gtin"))
            gtin_source_lid = str(non_empty_gtin_r.get("listing_id"))
            gtin_rule = "first_non_empty"
        else:
            best_gtin = None
            gtin_source_lid = str(most_complete_record.get("listing_id"))
            gtin_rule = "none_available"

    provenance["gtin"] = {
        "value": best_gtin,
        "source_listing_id": gtin_source_lid,
        "rule": gtin_rule,
    }

    # 5. Quantity / Pack: Majority vote on total_qty_base
    valid_qtys = [
        float(r.get("total_qty_base"))
        for r in member_records
        if pd.notna(r.get("total_qty_base")) and float(r.get("total_qty_base") or 0) > 0
    ]
    if valid_qtys:
        qty_counts = Counter(valid_qtys)
        max_q_freq = max(qty_counts.values())
        top_qtys = [q for q, count in qty_counts.items() if count == max_q_freq]
        best_total_qty = top_qtys[0]

        qty_source_r = next(
            (
                r
                for r in sorted_members
                if pd.notna(r.get("total_qty_base"))
                and abs(float(r.get("total_qty_base")) - best_total_qty) < 0.01
            ),
            most_complete_record,
        )
        best_qty_val = qty_source_r.get("qty_value")
        best_qty_unit = qty_source_r.get("qty_unit")
        best_base_unit = qty_source_r.get("base_unit")
        qty_source_lid = str(qty_source_r.get("listing_id"))
        qty_rule = "majority_vote"
    else:
        best_total_qty = None
        best_qty_val = None
        best_qty_unit = None
        best_base_unit = None
        qty_source_lid = str(most_complete_record.get("listing_id"))
        qty_rule = "none_available"

    provenance["quantity"] = {
        "value": best_total_qty,
        "source_listing_id": qty_source_lid,
        "rule": qty_rule,
    }

    # 6. Price: Median price (also min and max)
    prices = [
        float(r.get("price_inr"))
        for r in member_records
        if pd.notna(r.get("price_inr")) and float(r.get("price_inr") or 0) > 0
    ]
    if prices:
        median_price = float(np.median(prices))
        min_price = float(np.min(prices))
        max_price = float(np.max(prices))
        # Find listing closest to median price
        price_source_r = min(
            sorted_members,
            key=lambda r: (
                abs(float(r.get("price_inr", 0) or 0) - median_price)
                if pd.notna(r.get("price_inr"))
                else 999999.0
            ),
        )
        price_source_lid = str(price_source_r.get("listing_id"))
    else:
        median_price = 0.0
        min_price = 0.0
        max_price = 0.0
        price_source_lid = str(most_complete_record.get("listing_id"))

    provenance["price"] = {
        "value": median_price,
        "min": min_price,
        "max": max_price,
        "source_listing_id": price_source_lid,
        "rule": "median_price",
    }

    # 7. 30-Day Sales: Sum across all members
    total_sales = sum(int(r.get("units_sold_30d", 0) or 0) for r in member_records)
    provenance["units_sold_30d"] = {
        "value": total_sales,
        "source_listing_id": "all_members",
        "rule": "sum_consolidation",
    }

    return CanonicalRecord(
        canonical_product_id=prod_id,
        group_id=group_id,
        canonical_title=best_title,
        brand=best_brand,
        category=best_cat,
        gtin=best_gtin,
        qty_value=best_qty_val,
        qty_unit=best_qty_unit,
        base_unit=best_base_unit,
        total_qty_base=best_total_qty,
        median_price=median_price,
        min_price=min_price,
        max_price=max_price,
        total_units_sold_30d=total_sales,
        member_count=len(member_records),
        member_listing_ids=member_lids,
        unique_sellers=unique_sellers,
        field_provenance=provenance,
    )


def consolidate_catalogue(
    df_listings: pd.DataFrame,
    approved_groups: List[CandidateGroup],
) -> Tuple[List[CanonicalRecord], str]:
    """Merge approved groups into canonical records and preserve singletons.

    Returns the list of all canonical products and the verification SHA-256 hash
    of the original dataframe, proving it was not mutated.
    """
    initial_hash = compute_dataframe_hash(df_listings)
    records = df_listings.to_dict(orient="records")
    id_to_record = {str(r.get("listing_id")): r for r in records}

    merged_canonical_products: List[CanonicalRecord] = []
    claimed_listing_ids: Set[str] = set()

    # 1. Process Approved Duplicate Groups
    for group in approved_groups:
        member_records = [
            id_to_record[lid] for lid in group.member_listing_ids if lid in id_to_record
        ]
        if member_records:
            canonical_rec = merge_group(member_records, group_id=group.group_id)
            merged_canonical_products.append(canonical_rec)
            claimed_listing_ids.update(group.member_listing_ids)

    # 2. Process Remaining Listings as Singleton Canonical Products
    for row in records:
        lid = str(row.get("listing_id"))
        if lid not in claimed_listing_ids:
            singleton_rec = merge_group([row], group_id=f"SNG-{lid}")
            merged_canonical_products.append(singleton_rec)
            claimed_listing_ids.add(lid)

    # Verify original dataframe immutability
    final_hash = compute_dataframe_hash(df_listings)
    if initial_hash != final_hash:
        raise RuntimeError(
            "Integrity violation: input dataframe was modified during merge execution!"
        )

    return merged_canonical_products, initial_hash
