"""Configuration loading, schema validation, and typed settings for CatalogIQ."""

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, model_validator


def get_project_root() -> Path:
    """Return the absolute path to the project root directory."""
    # This file is located at <root>/src/catalogiq/config.py
    return Path(__file__).resolve().parent.parent.parent


def get_config_dir() -> Path:
    """Return the absolute path to the config/ directory."""
    return get_project_root() / "config"


class WeightsConfig(BaseModel):
    name_sim: float = Field(0.30, ge=0.0, le=1.0)
    tfidf_cos: float = Field(0.15, ge=0.0, le=1.0)
    brand: float = Field(0.15, ge=0.0, le=1.0)
    quantity: float = Field(0.15, ge=0.0, le=1.0)
    model_token: float = Field(0.10, ge=0.0, le=1.0)
    category: float = Field(0.05, ge=0.0, le=1.0)
    price_prox: float = Field(0.10, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_weights_sum(self) -> "WeightsConfig":
        total = (
            self.name_sim
            + self.tfidf_cos
            + self.brand
            + self.quantity
            + self.model_token
            + self.category
            + self.price_prox
        )
        if not (0.99 <= total <= 1.01):
            raise ValueError(f"Rule weights must sum to 1.0 (got {total:.4f})")
        return self


class OverridesConfig(BaseModel):
    gtin_match_floor: float = Field(0.97, ge=0.0, le=1.0)
    quantity_tolerance_pct: float = Field(2.0, ge=0.0, le=100.0)
    variant_conflict_cap: float = Field(0.55, ge=0.0, le=1.0)
    brand_conflict_cap: float = Field(0.50, ge=0.0, le=1.0)


class BandsConfig(BaseModel):
    high: float = Field(0.90, ge=0.0, le=1.0)
    medium: float = Field(0.75, ge=0.0, le=1.0)
    low: float = Field(0.60, ge=0.0, le=1.0)


class GroupingConfig(BaseModel):
    chain_min_pair_score: float = Field(0.55, ge=0.0, le=1.0)
    max_group_size: int = Field(20, ge=2)


class BlockingConfig(BaseModel):
    knn_k: int = Field(10, ge=1)
    ngram_range: List[int] = Field(default_factory=lambda: [3, 5])
    prefix_tokens: int = Field(2, ge=1)


class SearchConfig(BaseModel):
    w_tfidf: float = Field(0.6, ge=0.0, le=1.0)
    w_fuzzy: float = Field(0.4, ge=0.0, le=1.0)


class VariantLexiconConfig(BaseModel):
    colors: List[str] = Field(default_factory=list)
    sizes: List[str] = Field(default_factory=list)


class ResidualRuleConfig(BaseModel):
    enabled: bool = True
    idf_threshold: float = Field(4.0, ge=1.0)
    fuzzy_typo_ratio: float = Field(80.0, ge=50.0, le=100.0)


class RulesConfig(BaseModel):
    seed: int = 42
    weights: WeightsConfig = Field(default_factory=WeightsConfig)
    overrides: OverridesConfig = Field(default_factory=OverridesConfig)
    price_tolerance_ratio: float = Field(0.25, ge=0.01)
    bands: BandsConfig = Field(default_factory=BandsConfig)
    grouping: GroupingConfig = Field(default_factory=GroupingConfig)
    blocking: BlockingConfig = Field(default_factory=BlockingConfig)
    search: SearchConfig = Field(default_factory=SearchConfig)
    variant_lexicon: VariantLexiconConfig = Field(default_factory=VariantLexiconConfig)
    residual_rule: ResidualRuleConfig = Field(default_factory=ResidualRuleConfig)


class BrandEntry(BaseModel):
    aliases: List[str] = Field(default_factory=list)
    category_hint: Optional[str] = None


class BrandsConfig(BaseModel):
    brands: Dict[str, BrandEntry] = Field(default_factory=dict)


class CategoriesConfig(BaseModel):
    taxonomy: Dict[str, List[str]] = Field(default_factory=dict)
    synonyms: Dict[str, str] = Field(default_factory=dict)


class UnitFactor(BaseModel):
    base: str
    factor: float


class UnitsConfig(BaseModel):
    base_units: Dict[str, str] = Field(default_factory=dict)
    fractions: Dict[str, float] = Field(default_factory=dict)
    unit_aliases: Dict[str, UnitFactor] = Field(default_factory=dict)


class StopwordsConfig(BaseModel):
    marketing_fluff: List[str] = Field(default_factory=list)


def load_yaml(path: Path) -> Dict[str, Any]:
    """Safely load a YAML file."""
    if not path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def load_rules_config(path: Optional[Path] = None) -> RulesConfig:
    """Load and validate rules.yaml."""
    cfg_path = path or (get_config_dir() / "rules.yaml")
    data = load_yaml(cfg_path)
    return RulesConfig.model_validate(data)


def load_brands_config(path: Optional[Path] = None) -> BrandsConfig:
    """Load and validate brands.yaml."""
    cfg_path = path or (get_config_dir() / "brands.yaml")
    data = load_yaml(cfg_path)
    return BrandsConfig.model_validate(data)


def load_categories_config(path: Optional[Path] = None) -> CategoriesConfig:
    """Load and validate categories.yaml."""
    cfg_path = path or (get_config_dir() / "categories.yaml")
    data = load_yaml(cfg_path)
    return CategoriesConfig.model_validate(data)


def load_units_config(path: Optional[Path] = None) -> UnitsConfig:
    """Load and validate units.yaml."""
    cfg_path = path or (get_config_dir() / "units.yaml")
    data = load_yaml(cfg_path)
    return UnitsConfig.model_validate(data)


def load_stopwords_config(path: Optional[Path] = None) -> StopwordsConfig:
    """Load and validate stopwords.yaml."""
    cfg_path = path or (get_config_dir() / "stopwords.yaml")
    data = load_yaml(cfg_path)
    return StopwordsConfig.model_validate(data)
