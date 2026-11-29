"""Impact analytics engine for CatalogIQ.

Computes pre- vs post-deduplication marketplace health metrics:
  - Catalogue size reduction and duplicate rate
  - Sales and revenue consolidation across fragmented seller listings
  - Top product rank shifts (listings before vs canonical products after)
  - Category and seller-level duplication breakdown
Supports both actual approved impact and projected (High-confidence) impact.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from catalogiq.merge import CanonicalRecord


@dataclass
class RankShiftItem:
    """Pre- vs post-merge rank comparison for a product."""

    canonical_product_id: str
    canonical_title: str
    brand: Optional[str]
    category: Optional[str]
    rank_after: int
    units_after: int
    best_original_listing_id: str
    best_original_title: str
    rank_before: int
    units_before: int
    rank_delta: int  # positive = climbed up in sales rank


@dataclass
class SellerImpactItem:
    """Duplication statistics per seller."""

    seller_id: str
    seller_name: str
    total_listings: int
    duplicate_listings: int
    duplicate_rate: float
    total_sales_units: int


@dataclass
class CategoryImpactItem:
    """Duplication and reduction statistics per category."""

    category: str
    listings_before: int
    products_after: int
    duplicates_removed: int
    reduction_pct: float


@dataclass
class ImpactReport:
    """Consolidated business impact report."""

    total_listings_before: int
    total_products_after: int
    duplicates_removed: int
    duplicate_rate: float
    products_with_consolidated_sales: int
    total_sales_units_consolidated: int
    total_revenue_consolidated: float
    top_rank_shifts: List[RankShiftItem]
    seller_breakdown: List[SellerImpactItem]
    category_breakdown: List[CategoryImpactItem]
    is_projected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to serializable format for Streamlit display."""
        return {
            "total_listings_before": self.total_listings_before,
            "total_products_after": self.total_products_after,
            "duplicates_removed": self.duplicates_removed,
            "duplicate_rate": round(self.duplicate_rate, 4),
            "products_with_consolidated_sales": self.products_with_consolidated_sales,
            "total_sales_units_consolidated": self.total_sales_units_consolidated,
            "total_revenue_consolidated": round(self.total_revenue_consolidated, 2),
            "top_rank_shifts": [vars(r) for r in self.top_rank_shifts],
            "seller_breakdown": [vars(s) for s in self.seller_breakdown],
            "category_breakdown": [vars(c) for c in self.category_breakdown],
            "is_projected": self.is_projected,
        }


def compute_impact_report(
    df_listings: pd.DataFrame,
    canonical_products: List[CanonicalRecord],
    is_projected: bool = False,
) -> ImpactReport:
    """Calculate empirical before-and-after business metrics from merged records."""
    n_listings_before = len(df_listings)
    n_products_after = len(canonical_products)
    duplicates_removed = max(0, n_listings_before - n_products_after)
    dup_rate = duplicates_removed / n_listings_before if n_listings_before > 0 else 0.0

    records = df_listings.to_dict(orient="records")
    id_to_row = {str(r.get("listing_id")): r for r in records}

    # 1. Sales & Revenue Consolidation
    # Find canonical products formed by 2 or more listings
    multi_member_prods = [p for p in canonical_products if p.member_count > 1]
    products_with_consolidated_sales = 0
    total_sales_units_consolidated = 0
    total_revenue_consolidated = 0.0

    for prod in multi_member_prods:
        # Check how many members had sales > 0
        member_rows = [id_to_row[lid] for lid in prod.member_listing_ids if lid in id_to_row]
        active_sales_members = [r for r in member_rows if int(r.get("units_sold_30d", 0) or 0) > 0]
        if len(active_sales_members) >= 2:
            products_with_consolidated_sales += 1

        total_sales_units_consolidated += prod.total_units_sold_30d

        # Compute revenue across all member listings
        for r in member_rows:
            units = int(r.get("units_sold_30d", 0) or 0)
            p_raw = r.get("price_inr") if pd.notna(r.get("price_inr")) else r.get("price")
            p_val = float(p_raw) if (p_raw is not None and pd.notna(p_raw)) else 0.0
            total_revenue_consolidated += units * p_val

    # 2. Rank Shifts: Pre-merge listing ranks vs Post-merge product ranks
    # Pre-merge ranks (sorted descending by units_sold_30d, tie-break listing_id)
    sorted_listings_before = sorted(
        records,
        key=lambda r: (-int(r.get("units_sold_30d", 0) or 0), str(r.get("listing_id"))),
    )
    lid_to_rank_before = {
        str(r.get("listing_id")): rank for rank, r in enumerate(sorted_listings_before, start=1)
    }

    # Post-merge ranks (sorted descending by total_units_sold_30d, tie-break canonical_product_id)
    sorted_prods_after = sorted(
        canonical_products,
        key=lambda p: (-p.total_units_sold_30d, p.canonical_product_id),
    )

    rank_shifts: List[RankShiftItem] = []
    for rank_after, prod in enumerate(sorted_prods_after, start=1):
        if prod.member_count > 1:
            member_rows = [id_to_row[lid] for lid in prod.member_listing_ids if lid in id_to_row]
            # Find the best original listing among the members
            best_r = max(
                member_rows,
                key=lambda r: (
                    int(r.get("units_sold_30d", 0) or 0),
                    -lid_to_rank_before[str(r.get("listing_id"))],
                ),
            )
            best_lid = str(best_r.get("listing_id"))
            best_title = str(best_r.get("title_clean") or best_r.get("title") or "")
            best_units = int(best_r.get("units_sold_30d", 0) or 0)
            rank_before = lid_to_rank_before[best_lid]
            rank_delta = rank_before - rank_after  # positive indicates climbed up

            rank_shifts.append(
                RankShiftItem(
                    canonical_product_id=prod.canonical_product_id,
                    canonical_title=prod.canonical_title,
                    brand=prod.brand,
                    category=prod.category,
                    rank_after=rank_after,
                    units_after=prod.total_units_sold_30d,
                    best_original_listing_id=best_lid,
                    best_original_title=best_title,
                    rank_before=rank_before,
                    units_before=best_units,
                    rank_delta=rank_delta,
                )
            )

    # Sort rank shifts by biggest rank climb descending
    rank_shifts.sort(key=lambda x: -x.rank_delta)
    top_rank_shifts = rank_shifts[:20]

    # 3. Seller-level Breakdown
    # Group membership: listing_id -> is_duplicate (in a group with member_count > 1)
    dup_listing_ids = set()
    for p in canonical_products:
        if p.member_count > 1:
            dup_listing_ids.update(p.member_listing_ids)

    seller_stats: Dict[str, Dict[str, Any]] = {}
    for r in records:
        sid = str(r.get("seller_id") or "UNKNOWN")
        sname = str(r.get("seller_name") or sid)
        lid = str(r.get("listing_id"))
        units = int(r.get("units_sold_30d", 0) or 0)

        if sid not in seller_stats:
            seller_stats[sid] = {
                "seller_id": sid,
                "seller_name": sname,
                "total_listings": 0,
                "duplicate_listings": 0,
                "total_sales_units": 0,
            }

        seller_stats[sid]["total_listings"] += 1
        seller_stats[sid]["total_sales_units"] += units
        if lid in dup_listing_ids:
            seller_stats[sid]["duplicate_listings"] += 1

    seller_breakdown = []
    for sid, s in seller_stats.items():
        tot = s["total_listings"]
        dups = s["duplicate_listings"]
        rate = dups / tot if tot > 0 else 0.0
        seller_breakdown.append(
            SellerImpactItem(
                seller_id=s["seller_id"],
                seller_name=s["seller_name"],
                total_listings=tot,
                duplicate_listings=dups,
                duplicate_rate=round(rate, 4),
                total_sales_units=s["total_sales_units"],
            )
        )
    seller_breakdown.sort(key=lambda s: -s.duplicate_listings)

    # 4. Category-level Reduction Breakdown
    cat_before_counts = Counter(
        str(r.get("category_std") or r.get("category") or "Uncategorised") for r in records
    )
    cat_after_counts = Counter(p.category or "Uncategorised" for p in canonical_products)

    category_breakdown = []
    for cat, b_cnt in cat_before_counts.items():
        a_cnt = cat_after_counts.get(cat, 0)
        dups_rem = max(0, b_cnt - a_cnt)
        pct = dups_rem / b_cnt if b_cnt > 0 else 0.0
        category_breakdown.append(
            CategoryImpactItem(
                category=cat,
                listings_before=b_cnt,
                products_after=a_cnt,
                duplicates_removed=dups_rem,
                reduction_pct=round(pct, 4),
            )
        )
    category_breakdown.sort(key=lambda c: -c.duplicates_removed)

    return ImpactReport(
        total_listings_before=n_listings_before,
        total_products_after=n_products_after,
        duplicates_removed=duplicates_removed,
        duplicate_rate=dup_rate,
        products_with_consolidated_sales=products_with_consolidated_sales,
        total_sales_units_consolidated=total_sales_units_consolidated,
        total_revenue_consolidated=total_revenue_consolidated,
        top_rank_shifts=top_rank_shifts,
        seller_breakdown=seller_breakdown,
        category_breakdown=category_breakdown,
        is_projected=is_projected,
    )
