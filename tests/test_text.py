"""Unit tests for text cleaning and token extraction (src/catalogiq/standardize/text.py).

Verifies all must-have cases specified in docs/05_TEST_AND_EVAL_PLAN.md.
"""

from catalogiq.standardize.text import (
    clean_text,
    extract_tokens,
    normalize_unicode,
)


def test_unicode_normalization_and_ascii_folding():
    """Verify diacritics and accented characters fold cleanly to ASCII."""
    assert normalize_unicode("café") == "cafe"
    assert normalize_unicode("naïve") == "naive"
    assert normalize_unicode("Nescafé") == "Nescafe"


def test_promotional_fluff_removal():
    """Verify e-commerce marketing buzzwords are stripped from title."""
    raw = "Samsung Galaxy M14 5G - [Best Deal!!] 100% Genuine Free Shipping"
    cleaned = clean_text(raw)
    assert "best deal" not in cleaned
    assert "100% genuine" not in cleaned
    assert "free shipping" not in cleaned
    assert "samsung galaxy m14 5g" in cleaned


def test_punctuation_and_whitespace_collapse():
    """Verify non-alphanumeric noise is removed and spaces collapsed."""
    raw = "  BOAT-ROCKERZ   450!!! (Black)  "
    cleaned = clean_text(raw)
    assert cleaned == "boat rockerz 450 black"


def test_text_clean_idempotency():
    """Verify clean_text is strictly idempotent: clean(clean(x)) == clean(x)."""
    samples = [
        "Samsung Galaxy M14 5G 128GB Blue - Best Deal!!",
        "BOAT-ROCKERZ  450!! [100% Original]",
        "Maggi 2-Minute Noodles (70g Pack of 4)",
        "Nescafé Classic 100g Coffee Jar",
        "Puma Smash V2 Leather Sneakers (UK 8)",
    ]
    for s in samples:
        pass1 = clean_text(s)
        pass2 = clean_text(pass1)
        assert pass1 == pass2, f"Idempotency failed for '{s}': '{pass1}' != '{pass2}'"


def test_token_extraction():
    """Verify extraction of model tokens and variant tokens."""
    tokens = extract_tokens("Samsung Galaxy M14 5G 128GB Blue")
    assert "m14" in tokens.model_tokens or "5g" in tokens.model_tokens
    assert "128gb" in tokens.variant_tokens
    assert "blue" in tokens.variant_tokens

    tokens_boat = extract_tokens("boAt Rockerz 450 Pro Bold Black")
    assert "pro" in tokens_boat.variant_tokens
    assert "black" in tokens_boat.variant_tokens


def test_preserves_product_original_and_strips_bracketed_promos():
    """Verify bare 'Original' stays in product variants while [Original] / [Fast Delivery] are stripped."""
    assert clean_text("Kellogg's Corn Flakes Original - 475 GM") == "kelloggs corn flakes original 475 gm"
    assert clean_text("Parle G Original Gluco Biscuits - 800 GM [Genuine]") == "parle g original gluco biscuits 800 gm"
    assert clean_text("[Original] Samsung Galaxy M14 5G Silver") == "samsung galaxy m14 5g silver"
    assert clean_text("[Fast Delivery] Soft Drink Bottle Pepsi 750ml") == "soft drink bottle pepsi 750ml"
    assert clean_text("CELLO Puro Steel-X Water Bottle 1L 1 L") == "cello puro steel x water bottle 1 l"
    # Verify idempotency across all new edge cases
    for s in [
        "Kellogg's Corn Flakes Original - 475 GM",
        "[Fast Delivery] Soft Drink Bottle Pepsi 750ml",
        "CELLO Puro Steel-X Water Bottle 1L 1 L",
    ]:
        assert clean_text(clean_text(s)) == clean_text(s)
