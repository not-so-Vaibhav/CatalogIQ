"""Standardization pipeline orchestrator and before/after audit summarizer.

Applies text cleaning, unit parsing, brand resolution, category taxonomy mapping,
GTIN validation, and price parsing across listings. Original raw columns remain
immutable, and standardized attributes are appended alongside (*_std).
"""

from dataclasses import dataclass
from typing import Any, Dict, List

import pandas as pd

from .brand import resolve_brand
from .category import resolve_category
from .identifiers import standardize_gtin, standardize_sku
from .price import parse_price
from .text import extract_tokens
from .units import parse_quantity


@dataclass
class AttributeDiffSummary:
    """Audit summary for a single standardized field."""

    field_name: str
    raw_col: str
    std_col: str
    total_rows: int
    changed_count: int
    change_pct: float
    coverage_count: int
    coverage_pct: float
    sample_diffs: List[Dict[str, Any]]


def standardize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize a listings DataFrame.

    Guarantees raw columns are preserved unchanged.
    Appends normalized *_std columns alongside raw columns.
    """
    df_out = df.copy()

    if "title" not in df_out.columns:
        raise ValueError(
            "Input DataFrame is missing required column 'title'. "
            f"Found columns: {list(df_out.columns)}. "
            "Use catalogiq.ingest.load_listings_csv() to map custom CSV headers."
        )

    # 1. Text & Token Standardization
    raw_titles = df_out["title"].fillna("").astype(str)
    tokens_series = raw_titles.apply(extract_tokens)

    df_out["title_clean"] = tokens_series.apply(lambda t: t.clean_title)
    df_out["model_tokens"] = tokens_series.apply(lambda t: ",".join(t.model_tokens))
    df_out["variant_tokens"] = tokens_series.apply(lambda t: ",".join(t.variant_tokens))

    # 2. Brand Resolution
    def _resolve_brand_row(row):
        return resolve_brand(row.get("brand"), row.get("title"))

    df_out["brand_std"] = df_out.apply(_resolve_brand_row, axis=1)

    # 3. Category Taxonomy Resolution
    def _resolve_cat_row(row):
        return resolve_category(row.get("category"), row.get("title"))

    df_out["category_std"] = df_out.apply(_resolve_cat_row, axis=1)

    # 4. Quantity and Unit Standardization
    def _parse_qty_row(row):
        return parse_quantity(
            row.get("title"),
            unit_hint=row.get("unit_text"),
            pack_hint=row.get("pack_text"),
        )

    parsed_qtys = df_out.apply(_parse_qty_row, axis=1)
    df_out["qty_value"] = parsed_qtys.apply(lambda q: q.qty_value)
    df_out["qty_unit"] = parsed_qtys.apply(lambda q: q.qty_unit)
    df_out["pack_count"] = parsed_qtys.apply(lambda q: q.pack_count)
    df_out["total_qty_base"] = parsed_qtys.apply(lambda q: q.total_qty_base)
    df_out["base_unit"] = parsed_qtys.apply(lambda q: q.base_unit)

    # 5. Identifier (GTIN & SKU) Standardization
    def _standardize_gtin_row(row):
        clean_g, status = standardize_gtin(row.get("gtin"))
        return pd.Series([clean_g, status], index=["gtin_std", "gtin_status"])

    gtin_df = df_out.apply(_standardize_gtin_row, axis=1)
    df_out["gtin_std"] = gtin_df["gtin_std"]
    df_out["gtin_status"] = gtin_df["gtin_status"]
    if "sku" in df_out.columns:
        df_out["sku_std"] = df_out["sku"].apply(standardize_sku)
    else:
        df_out["sku_std"] = None

    # 6. Price Standardization
    if "price" in df_out.columns:
        df_out["price_inr"] = df_out["price"].apply(parse_price)
    elif "price_inr" in df_out.columns:
        df_out["price_inr"] = df_out["price_inr"].apply(parse_price)
    else:
        df_out["price_inr"] = None

    return df_out


def generate_standardize_summary(df_raw: pd.DataFrame, df_std: pd.DataFrame) -> Dict[str, Any]:
    """Generate comprehensive before/after metrics and notable change examples."""
    total_rows = len(df_raw)
    field_summaries = {}

    # Define tracked fields: (name, raw_col, std_col)
    tracked_fields = [
        ("title", "title", "title_clean"),
        ("brand", "brand", "brand_std"),
        ("category", "category", "category_std"),
        ("quantity", "unit_text", "total_qty_base"),
        ("gtin", "gtin", "gtin_std"),
        ("price", "price", "price_inr"),
    ]

    for field_name, raw_col, std_col in tracked_fields:
        raw_vals = df_raw[raw_col].fillna("").astype(str).str.strip()
        std_vals = df_std[std_col]

        # Calculate coverage (non-null / valid standardized value)
        if field_name == "quantity":
            coverage_mask = std_vals.notna()
        elif field_name == "gtin":
            coverage_mask = df_std["gtin_status"] == "valid"
        elif field_name == "category":
            coverage_mask = std_vals != "Uncategorised"
        elif field_name == "price":
            coverage_mask = std_vals.notna()
        else:
            coverage_mask = std_vals.notna() & (std_vals != "")

        coverage_count = int(coverage_mask.sum())
        coverage_pct = round(coverage_count / total_rows, 4) if total_rows > 0 else 0.0

        # Calculate changes between raw and standardized representations
        # For strings, compare normalized raw vs std
        if field_name == "title":
            changed_mask = raw_vals != std_vals.astype(str)
        elif field_name == "brand":
            changed_mask = raw_vals.str.lower() != std_vals.fillna("").astype(str).str.lower()
        elif field_name == "category":
            changed_mask = raw_vals != std_vals.astype(str)
        elif field_name == "price":
            # Changed if formatted string had symbols or format variances
            changed_mask = df_raw["price"].astype(str) != std_vals.astype(str)
        elif field_name == "gtin":
            changed_mask = (df_raw["gtin"].astype(str) != std_vals.fillna("").astype(str)) | (
                df_std["gtin_status"] != "valid"
            )
        else:
            changed_mask = coverage_mask

        changed_count = int(changed_mask.sum())
        change_pct = round(changed_count / total_rows, 4) if total_rows > 0 else 0.0

        # Extract 3 notable sample before/after pairs
        diff_indices = df_raw[changed_mask].index[:3]
        samples = []
        for idx in diff_indices:
            samples.append(
                {
                    "listing_id": df_raw.loc[idx, "listing_id"],
                    "raw": df_raw.loc[idx, raw_col],
                    "std": df_std.loc[idx, std_col],
                }
            )

        field_summaries[field_name] = AttributeDiffSummary(
            field_name=field_name,
            raw_col=raw_col,
            std_col=std_col,
            total_rows=total_rows,
            changed_count=changed_count,
            change_pct=change_pct,
            coverage_count=coverage_count,
            coverage_pct=coverage_pct,
            sample_diffs=samples,
        )

    return {
        "total_listings": total_rows,
        "fields": {k: v.__dict__ for k, v in field_summaries.items()},
    }
