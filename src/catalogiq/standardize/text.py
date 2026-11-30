"""Text standardization, Unicode normalization, noise/fluff stripping, and token extraction.

Ensures titles are transformed into a canonical clean form for token matching
and TF-IDF representations while preserving semantic model codes.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import List, Optional

from catalogiq.config import load_stopwords_config


def normalize_unicode(text: str) -> str:
    """Normalize Unicode characters using NFKD and fold to ASCII."""
    if not text:
        return ""
    # NFKD decomposition separates base characters from diacritical marks
    decomposed = unicodedata.normalize("NFKD", text)
    # Encode to ASCII, ignoring non-representable characters, then decode back to string
    ascii_bytes = decomposed.encode("ASCII", "ignore")
    return ascii_bytes.decode("utf-8")


_DEFAULT_STOPWORDS = [
    "100% genuine",
    "100% original",
    "100% authentic",
    "100% pure",
    "best deal",
    "best price",
    "best quality",
    "free shipping",
    "free delivery",
    "new arrival",
    "new launch",
    "limited edition",
    "special offer",
    "great offer",
    "hot deal",
    "mega sale",
    "super saver",
    "top rated",
    "trending",
    "buy 1 get 1",
    "bogo",
    "combo offer",
]


def _build_fluff_regex() -> re.Pattern:
    """Build compiled regex for promotional phrases."""
    try:
        cfg = load_stopwords_config()
        phrases = cfg.marketing_fluff or _DEFAULT_STOPWORDS
    except Exception:
        phrases = _DEFAULT_STOPWORDS

    escaped = [re.escape(p) for p in phrases]
    pattern = r"(?i)\b(?:" + "|".join(escaped) + r")\b"
    return re.compile(pattern)


FLUFF_REGEX = _build_fluff_regex()

# Variant patterns (colors, storage, sizes)
COLOR_TOKENS = {
    "black",
    "blue",
    "white",
    "silver",
    "gold",
    "red",
    "green",
    "grey",
    "gray",
    "purple",
    "yellow",
    "orange",
    "pink",
    "cyan",
    "wine",
    "midnight",
}

STORAGE_TOKENS_PATTERN = re.compile(r"\b(\d{1,4}\s*(?:gb|tb|mb))\b", re.IGNORECASE)
MODEL_CODE_PATTERN = re.compile(r"\b([a-z]{1,4}[-_]?[0-9]{2,5}[a-z0-9]*)\b", re.IGNORECASE)
UK_SHOE_PATTERN = re.compile(r"\b(?:uk|us|eu)[-\s]*([4-9]|1[0-4])\b", re.IGNORECASE)
DIMENSION_PATTERN = re.compile(r"\b(\d{1,3}\s*cm)\b", re.IGNORECASE)
WATT_PATTERN = re.compile(r"\b(\d{2,4}\s*(?:w|watt))\b", re.IGNORECASE)
JAR_PATTERN = re.compile(r"\b(\d{1,2})\s*jar\b", re.IGNORECASE)
HARDWARE_GEN_PATTERN = re.compile(r"\bv([1-9])\b", re.IGNORECASE)
APPAREL_KEYWORDS = {
    "shirt",
    "t-shirt",
    "tshirt",
    "chinos",
    "jeans",
    "trouser",
    "trousers",
    "polo",
    "apparel",
}
APPAREL_SIZE_PATTERN = re.compile(r"\b(xs|s|m|l|xl|xxl|3xl)\b", re.IGNORECASE)
WAIST_SIZE_PATTERN = re.compile(r"\b(2[89]|3[0-8]|4[02])\b")


@dataclass
class ExtractedTokens:
    """Domain-specific tokens extracted from listing title."""

    clean_title: str
    model_tokens: List[str] = field(default_factory=list)
    variant_tokens: List[str] = field(default_factory=list)  # color, size, storage


_BRACKETED_PROMO_PATTERN = re.compile(
    r"(?i)[\[\(\{]\s*(?:100%\s*)?(?:original|genuine|authentic|fast\s+delivery|express\s+delivery|"
    r"free\s+delivery|free\s+shipping|limited\s+edition|best\s+deal|best\s+seller|bestseller|"
    r"special\s+offer|new\s+arrival|top\s+rated|super\s+saver)\s*[\]\)\}]"
)

_DUPLICATE_QTY_UNIT_PATTERN = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(g|gm|gms|kg|ml|l|ltr|pcs|pc|pack)\s+\1\s*\2\b"
)


def clean_text(text: Optional[str]) -> str:
    """Standardize raw title text.

    1. Unicode NFKD -> ASCII fold
    2. Lowercase
    3. Remove bracketed promotional tags (e.g. [Original], [Fast Delivery]) and marketing fluff
    4. Fold possessive apostrophes (e.g. Kellogg's -> kelloggs) and strip punctuation
    5. Collapse adjacent duplicated quantity+unit tokens (e.g. 1l 1 l -> 1 l) and whitespace

    Guaranteed idempotent: clean_text(clean_text(x)) == clean_text(x).
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)

    # 1. Unicode fold
    cleaned = normalize_unicode(text)

    # 2. Lowercase
    cleaned = cleaned.lower()

    # 3a. Strip bracketed promotional tags first (preserves bare "original" inside product names)
    cleaned = _BRACKETED_PROMO_PATTERN.sub(" ", cleaned)

    # 3b. Strip promotional fluff phrases from config/stopwords.yaml
    cleaned = FLUFF_REGEX.sub(" ", cleaned)

    # 4a. Fold English possessive apostrophes so "kellogg's" -> "kelloggs" instead of "kellogg s"
    cleaned = re.sub(r"(?<=[a-z])'(?=s\b)", "", cleaned)

    # 4b. Remove brackets, quotes, exclamation, asterisks, commas
    cleaned = re.sub(r"[\[\]\(\)\{\}\"\'!?,:;~@#$%^&*+=<>|/\\_]", " ", cleaned)

    # Replace hyphens between letters with space (e.g. boat-rockerz -> boat rockerz)
    cleaned = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", cleaned)

    # Preserve hyphens in alphanumeric model codes (e.g. sm-g991b, wh-1000xm5)
    # but strip isolated hyphens
    cleaned = re.sub(r"(?<![a-z0-9])-(?![a-z0-9])", " ", cleaned)
    cleaned = re.sub(r"\s+-\s+", " ", cleaned)

    # 5a. Collapse multiple spaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # 5b. Collapse immediately duplicated quantity+unit mentions (e.g. "1l 1 l" -> "1 l")
    cleaned = _DUPLICATE_QTY_UNIT_PATTERN.sub(r"\1 \2", cleaned)

    return cleaned


def extract_tokens(title: str) -> ExtractedTokens:
    """Extract clean title alongside model identifiers and variant tokens."""
    c_title = clean_text(title)
    words = c_title.split()

    model_tokens: List[str] = []
    variant_tokens: List[str] = []

    # 1. Storage tokens (e.g. 128gb)
    for match in STORAGE_TOKENS_PATTERN.finditer(c_title):
        token = re.sub(r"\s+", "", match.group(1).lower())
        variant_tokens.append(token)

    # 2. Color tokens
    for word in words:
        if word in COLOR_TOKENS:
            variant_tokens.append(word)

    # 3. Footwear / Shoe sizes (e.g. UK 7, UK 8)
    for match in UK_SHOE_PATTERN.finditer(c_title):
        variant_tokens.append(f"uk_{match.group(1)}")

    # 4. Cookware / Dimensions (e.g. 24cm, 26cm, 28cm)
    for match in DIMENSION_PATTERN.finditer(c_title):
        token = re.sub(r"\s+", "", match.group(1).lower())
        variant_tokens.append(f"dim_{token}")

    # 5. Appliance wattage (e.g. 750w, 1000w, 1800w)
    for match in WATT_PATTERN.finditer(c_title):
        token = re.sub(r"\s+", "", match.group(1).lower())
        variant_tokens.append(f"watt_{token}")

    # 6. Appliance jar counts (e.g. 2 jar, 3 jar, 4 jar)
    for match in JAR_PATTERN.finditer(c_title):
        variant_tokens.append(f"jar_{match.group(1)}")

    # 7. Hardware versions (e.g. V3, V4)
    for match in HARDWARE_GEN_PATTERN.finditer(c_title):
        variant_tokens.append(f"gen_v{match.group(1)}")

    # 7. Apparel sizes (e.g. M, L, XL or waist 30, 32, 34)
    if any(kw in c_title for kw in APPAREL_KEYWORDS):
        for match in APPAREL_SIZE_PATTERN.finditer(c_title):
            variant_tokens.append(f"sz_{match.group(1).lower()}")
        for match in WAIST_SIZE_PATTERN.finditer(c_title):
            variant_tokens.append(f"waist_{match.group(1)}")

    # 7. Model tokens (e.g. m14, 5g, wh-1000xm5, rockerz, 450, airdopes)
    for match in MODEL_CODE_PATTERN.finditer(c_title):
        m = match.group(1).lower().strip("-")
        if len(m) >= 2 and m not in variant_tokens:
            model_tokens.append(m)

    # Check for generation tokens like 'pro', 'max', 'plus', 'ultra', 'lite'
    for tag in ("pro", "max", "plus", "ultra", "lite"):
        if tag in words and tag not in variant_tokens:
            variant_tokens.append(tag)

    return ExtractedTokens(
        clean_title=c_title,
        model_tokens=sorted(list(set(model_tokens))),
        variant_tokens=sorted(list(set(variant_tokens))),
    )
