"""Data ingestion, schema validation, fuzzy column mapping, and data profiling.

Ensures raw listings CSVs are safely loaded, validated against expected schema,
profiled for quality anomalies (null rates, corrupted GTINs, unit syntax variants),
and converted to immutable DataFrame structures.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd
from rapidfuzz import fuzz

# Standard column schema definitions
REQUIRED_COLUMNS = ["title"]
STANDARD_COLUMNS = [
    "listing_id",
    "seller_id",
    "seller_name",
    "title",
    "brand",
    "category",
    "gtin",
    "sku",
    "price",
    "unit_text",
    "pack_text",
    "description",
    "units_sold_30d",
    "listed_on",
]

# Aliases for fuzzy column header matching
COLUMN_ALIASES: Dict[str, List[str]] = {
    "listing_id": ["listing_id", "id", "item_id", "product_id", "listingid", "sku_id", "asin"],
    "seller_id": ["seller_id", "vendor_id", "merchant_id", "sellerid"],
    "seller_name": [
        "seller_name",
        "vendor_name",
        "merchant_name",
        "seller",
        "vendor",
        "merchant",
        "store_name",
    ],
    "title": [
        "title",
        "product_title",
        "item_title",
        "listing_title",
        "canonical_title",
        "original_title",
        "name",
        "product_name",
        "item_name",
        "product",
        "sku_name",
    ],
    "brand": ["brand", "brand_name", "manufacturer", "make"],
    "category": ["category", "category_name", "product_category", "department", "taxonomy"],
    "gtin": ["gtin", "ean", "upc", "barcode", "gtin13", "gtin14", "isbn"],
    "sku": ["sku", "seller_sku", "vendor_sku", "model_number", "mpn"],
    "price": [
        "price",
        "price_inr",
        "median_price",
        "selling_price",
        "sale_price",
        "unit_price",
        "mrp",
        "offer_price",
        "listing_price",
        "amount",
    ],
    "unit_text": ["unit_text", "unit", "quantity", "net_quantity", "weight", "volume", "size"],
    "pack_text": ["pack_text", "pack", "pack_size", "pack_count", "multipack"],
    "description": ["description", "product_description", "desc", "details", "features"],
    "units_sold_30d": [
        "units_sold_30d",
        "total_units_sold_30d",
        "sales",
        "units_sold",
        "monthly_sales",
        "volume_30d",
    ],
    "listed_on": ["listed_on", "date_listed", "created_at", "listing_date", "date"],
}


@dataclass
class ColumnMappingResult:
    """Outcome of mapping raw CSV headers to standard schema."""

    mapped_columns: Dict[str, str]  # standard_col -> raw_col
    unmapped_raw_columns: List[str]
    missing_standard_columns: List[str]
    is_valid: bool
    error_message: Optional[str] = None


@dataclass
class DataProfile:
    """Comprehensive data quality and profiling metrics for a catalogue."""

    total_rows: int
    total_columns: int
    unique_sellers: int
    seller_counts: Dict[str, int]
    null_rates: Dict[str, float]
    exact_duplicate_titles: int
    gtin_stats: Dict[str, int]  # valid, invalid, scientific_notation, missing
    price_stats: Dict[str, Optional[float]]  # min, max, median, null_pct
    sales_stats: Dict[str, Optional[float]]  # total, median, max
    fluff_title_count: int
    category_counts: Dict[str, int]
    top_brands: Dict[str, int]

    def to_dict(self) -> Dict[str, Any]:
        """Convert profile to serializable dictionary."""
        return {
            "total_rows": self.total_rows,
            "total_columns": self.total_columns,
            "unique_sellers": self.unique_sellers,
            "seller_counts": self.seller_counts,
            "null_rates": self.null_rates,
            "exact_duplicate_titles": self.exact_duplicate_titles,
            "gtin_stats": self.gtin_stats,
            "price_stats": self.price_stats,
            "sales_stats": self.sales_stats,
            "fluff_title_count": self.fluff_title_count,
            "category_counts": self.category_counts,
            "top_brands": self.top_brands,
        }


def match_columns(raw_columns: List[str]) -> ColumnMappingResult:
    """Fuzzy map raw CSV headers to standard CatalogIQ columns."""
    mapped: Dict[str, str] = {}
    unmapped: List[str] = list(raw_columns)

    raw_clean_map = {col: re.sub(r"[^a-z0-9]", "", col.lower()) for col in raw_columns}

    # Step 1: Exact and alias matching
    for std_col, aliases in COLUMN_ALIASES.items():
        clean_aliases = [re.sub(r"[^a-z0-9]", "", a.lower()) for a in aliases]
        for raw_col, raw_clean in raw_clean_map.items():
            if raw_col in unmapped and raw_clean in clean_aliases:
                mapped[std_col] = raw_col
                unmapped.remove(raw_col)
                break

    # Step 2: Fuzzy fallback for remaining columns
    for std_col, aliases in COLUMN_ALIASES.items():
        if std_col in mapped:
            continue
        best_match = None
        best_score = 0.0
        for raw_col in unmapped:
            raw_clean = raw_clean_map[raw_col]
            for alias in aliases:
                score = fuzz.ratio(raw_clean, re.sub(r"[^a-z0-9]", "", alias.lower()))
                if score > best_score and score >= 85:
                    best_score = score
                    best_match = raw_col
        if best_match:
            mapped[std_col] = best_match
            unmapped.remove(best_match)

    missing = [col for col in STANDARD_COLUMNS if col not in mapped]
    has_required = all(req in mapped for req in REQUIRED_COLUMNS)

    error = None
    if not has_required:
        error = f"Missing required column 'title'. Available columns: {raw_columns}"

    return ColumnMappingResult(
        mapped_columns=mapped,
        unmapped_raw_columns=unmapped,
        missing_standard_columns=missing,
        is_valid=has_required,
        error_message=error,
    )


def load_listings_csv(
    file_path_or_buffer: Union[str, Path, Any],
    column_mapping: Optional[Dict[str, str]] = None,
) -> pd.DataFrame:
    """Safely load and align listings CSV into standard CatalogIQ format.

    Guarantees raw data immutability and enforces standard string/numeric types.
    """
    # Read all textual/identifier columns as string to prevent GTIN float casting
    str_dtype_cols = [
        "listing_id",
        "seller_id",
        "seller_name",
        "title",
        "brand",
        "category",
        "gtin",
        "sku",
        "price",
        "unit_text",
        "pack_text",
        "description",
        "listed_on",
    ]
    dtype_dict = {col: str for col in str_dtype_cols}

    try:
        df_raw = pd.read_csv(file_path_or_buffer, dtype=dtype_dict, keep_default_na=False)
    except Exception:
        # Fallback without explicit dtype
        df_raw = pd.read_csv(file_path_or_buffer, keep_default_na=False)

    raw_cols = list(df_raw.columns)

    if column_mapping is None:
        mapping_res = match_columns(raw_cols)
        if not mapping_res.is_valid:
            raise ValueError(mapping_res.error_message)
        mapping = mapping_res.mapped_columns
    else:
        mapping = column_mapping

    # Create aligned dataframe
    aligned_data = {}
    n_rows = len(df_raw)

    for std_col in STANDARD_COLUMNS:
        if std_col in mapping and mapping[std_col] in df_raw.columns:
            aligned_data[std_col] = df_raw[mapping[std_col]].astype(str).str.strip()
            # Replace empty strings with empty or NaN where appropriate
        else:
            # Graceful defaults for missing optional columns
            if std_col == "listing_id":
                aligned_data[std_col] = [f"LST-AUTO-{i + 1:07d}" for i in range(n_rows)]
            elif std_col == "seller_id":
                aligned_data[std_col] = ["SLR-UNKNOWN"] * n_rows
            elif std_col == "seller_name":
                aligned_data[std_col] = ["Unknown Seller"] * n_rows
            elif std_col == "units_sold_30d":
                aligned_data[std_col] = [0] * n_rows
            else:
                aligned_data[std_col] = [""] * n_rows

    df = pd.DataFrame(aligned_data)

    # Clean missing representations: convert 'nan', 'none', 'null' strings to empty string
    for col in df.columns:
        if df[col].dtype == object:
            mask = df[col].str.lower().isin(["nan", "none", "null", "<na>"])
            df.loc[mask, col] = ""

    # Ensure units_sold_30d is numeric
    df["units_sold_30d"] = (
        pd.to_numeric(df["units_sold_30d"], errors="coerce").fillna(0).astype(int)
    )

    return df


def _check_gtin_status(val: str) -> str:
    """Inspect raw GTIN string and classify into quality bucket."""
    val = str(val).strip()
    if not val or val.lower() in ("", "nan", "none", "null"):
        return "missing"
    if re.search(r"^\d+(\.\d+)?[eE][+-]?\d+$", val):
        return "scientific_notation"
    cleaned = re.sub(r"[^0-9]", "", val)
    if len(cleaned) not in (8, 12, 13, 14):
        return "invalid"
    # Mod-10 checksum validation
    body = cleaned[:-1]
    total = 0
    weight = 3
    for char in reversed(body):
        total += int(char) * weight
        weight = 1 if weight == 3 else 3
    expected_check = (10 - (total % 10)) % 10
    if int(cleaned[-1]) == expected_check:
        return "valid"
    return "invalid"


def profile_listings(df: pd.DataFrame) -> DataProfile:
    """Compute rich profiling and anomaly metrics over a listings catalogue."""
    total_rows = len(df)
    total_cols = len(df.columns)

    # 1. Null rates
    null_rates = {}
    for col in df.columns:
        if df[col].dtype == object:
            empty_count = (df[col] == "").sum() + df[col].isna().sum()
        else:
            empty_count = df[col].isna().sum()
        null_rates[col] = round(float(empty_count / total_rows) if total_rows > 0 else 0.0, 4)

    # 2. Seller distribution
    seller_counts = df["seller_name"].value_counts().head(10).to_dict()
    unique_sellers = int(df["seller_id"].nunique())

    # 3. Duplicate titles
    clean_titles = df["title"].astype(str).str.strip().str.lower()
    exact_duplicates = int(clean_titles.duplicated(keep=False).sum())

    # 4. GTIN statistics
    gtin_statuses = df["gtin"].apply(_check_gtin_status).value_counts().to_dict()
    gtin_stats = {
        "valid": int(gtin_statuses.get("valid", 0)),
        "invalid": int(gtin_statuses.get("invalid", 0)),
        "scientific_notation": int(gtin_statuses.get("scientific_notation", 0)),
        "missing": int(gtin_statuses.get("missing", 0)),
    }

    # 5. Price statistics
    # Clean currency prefixes like Rs., ₹, INR, /-, and commas before numeric conversion
    raw_prices = df["price"].astype(str)
    cleaned_prices = (
        raw_prices.str.replace(r"(?i)\brs\.?\s*", "", regex=True)
        .str.replace(r"[₹,]", "", regex=True)
        .str.replace(r"(?i)\binr\s*", "", regex=True)
        .str.replace(r"/-\s*$", "", regex=True)
        .str.strip()
    )
    parsed_prices = pd.to_numeric(cleaned_prices, errors="coerce").dropna()
    if not parsed_prices.empty:
        price_stats = {
            "min": round(float(parsed_prices.min()), 2),
            "max": round(float(parsed_prices.max()), 2),
            "median": round(float(parsed_prices.median()), 2),
            "null_pct": round(float((total_rows - len(parsed_prices)) / total_rows), 4),
        }
    else:
        price_stats = {"min": None, "max": None, "median": None, "null_pct": 1.0}

    # 6. Sales stats
    sales_col = df["units_sold_30d"]
    sales_stats = {
        "total": int(sales_col.sum()),
        "median": float(sales_col.median()) if not sales_col.empty else 0.0,
        "max": int(sales_col.max()) if not sales_col.empty else 0,
    }

    # 7. Fluff and buzzword detection
    fluff_pattern = r"(?:best deal|100% genuine|100% original|free shipping|special offer|new arrival|limited edition|top rated)"
    fluff_title_count = int(
        df["title"].astype(str).str.contains(fluff_pattern, regex=True, case=False).sum()
    )

    # 8. Category & Brand distribution
    category_counts = df["category"].replace("", "Uncategorised").value_counts().head(8).to_dict()
    top_brands = df["brand"].replace("", "Unknown").value_counts().head(8).to_dict()

    return DataProfile(
        total_rows=total_rows,
        total_columns=total_cols,
        unique_sellers=unique_sellers,
        seller_counts=seller_counts,
        null_rates=null_rates,
        exact_duplicate_titles=exact_duplicates,
        gtin_stats=gtin_stats,
        price_stats=price_stats,
        sales_stats=sales_stats,
        fluff_title_count=fluff_title_count,
        category_counts=category_counts,
        top_brands=top_brands,
    )
