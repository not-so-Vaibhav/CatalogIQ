"""Unit tests for brand and category resolution (src/catalogiq/standardize/brand.py & category.py).

Verifies all must-have cases specified in docs/05_TEST_AND_EVAL_PLAN.md.
"""

from catalogiq.standardize.brand import resolve_brand
from catalogiq.standardize.category import resolve_category


def test_brand_alias_to_canonical():
    """Verify known brand aliases and typos map to canonical brand."""
    assert resolve_brand("samsung") == "Samsung"
    assert resolve_brand("samsng") == "Samsung"
    assert resolve_brand("sam sung") == "Samsung"
    assert resolve_brand("boat") == "boAt"
    assert resolve_brand("boat lifestyle") == "boAt"
    assert resolve_brand("gonoise") == "Noise"
    assert resolve_brand("colgat") == "Colgate"
    assert resolve_brand("maggie") == "Maggi"


def test_brand_extraction_from_title_prefix():
    """Verify brand is resolved from title when brand field is empty."""
    assert resolve_brand(raw_brand="", title="Samsung Galaxy M14 5G 128GB") == "Samsung"
    assert resolve_brand(raw_brand=None, title="boAt Rockerz 450 Black") == "boAt"
    assert resolve_brand(raw_brand="", title="Maggi 2-Minute Noodles 70g") == "Maggi"


def test_unknown_brand_stays_none():
    """Verify unknown or unlisted brands strictly return None (never guess)."""
    assert resolve_brand(raw_brand="GenericNoNameBrand99") is None
    assert resolve_brand(raw_brand="", title="Generic Cotton Handkerchief Set of 6") is None
    assert resolve_brand(raw_brand=None, title="Plastic Storage Container 500ml") is None


def test_category_synonym_to_canonical():
    """Verify free-text and messy category strings map to Parent > Leaf taxonomy."""
    assert resolve_category("Smartphones") == "Electronics > Smartphones"
    assert resolve_category("Mobiles & Tablets") == "Electronics > Smartphones"
    assert resolve_category("Mobile Phones") == "Electronics > Smartphones"
    assert resolve_category("Electronics/Phones") == "Electronics > Smartphones"
    assert resolve_category("Audio & Sound") == "Electronics > Headphones"
    assert resolve_category("Bluetooth Headphones") == "Electronics > Headphones"
    assert resolve_category("Instant Food") == "Grocery > Snacks"
    assert resolve_category("Tea & Coffee") == "Grocery > Beverages"


def test_category_fallback_to_title_keywords():
    """Verify category is inferred from title keywords if category is empty."""
    assert (
        resolve_category(raw_category="", title="Samsung Galaxy M14 Smartphone 128GB")
        == "Electronics > Smartphones"
    )
    assert (
        resolve_category(raw_category=None, title="boAt Wireless Earbuds Headphones")
        == "Electronics > Headphones"
    )
    assert (
        resolve_category(raw_category="", title="Aashirvaad Shudh Chakki Atta 5kg")
        == "Grocery > Staples"
    )


def test_unknown_category_resolves_to_uncategorised():
    """Verify unmapped or obscure categories resolve to 'Uncategorised'."""
    assert resolve_category(raw_category="RandomDepartmentXYZ") == "Uncategorised"
    assert resolve_category(raw_category="", title="Antique Brass Coin 1942") == "Uncategorised"
