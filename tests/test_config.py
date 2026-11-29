"""Unit tests for configuration loaders and validation models (src/catalogiq/config.py)."""

import pytest

from catalogiq.config import (
    WeightsConfig,
    get_config_dir,
    get_project_root,
    load_brands_config,
    load_categories_config,
    load_rules_config,
    load_stopwords_config,
    load_units_config,
)


def test_project_and_config_paths():
    """Verify project root and config directory paths exist."""
    root = get_project_root()
    assert root.exists()
    assert (root / "config").exists()
    assert get_config_dir().exists()


def test_load_all_yaml_configs():
    """Verify all externalized YAML config files load and validate against models."""
    rules = load_rules_config()
    assert rules.seed == 42
    assert rules.weights.name_sim == 0.30

    brands = load_brands_config()
    assert len(brands.brands) > 0
    assert "Samsung" in brands.brands

    categories = load_categories_config()
    assert "Electronics" in categories.taxonomy
    assert len(categories.synonyms) > 0

    units = load_units_config()
    assert "g" in units.unit_aliases
    assert "½" in units.fractions

    stopwords = load_stopwords_config()
    assert len(stopwords.marketing_fluff) > 0


def test_weights_sum_validation():
    """Verify error is raised if rule weights do not sum to 1.0."""
    with pytest.raises(ValueError, match="Rule weights must sum to 1.0"):
        WeightsConfig(
            name_sim=0.5,
            tfidf_cos=0.5,
            brand=0.5,  # Total = 1.5
            quantity=0.1,
            model_token=0.1,
            category=0.1,
            price_prox=0.1,
        )
