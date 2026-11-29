"""Transparent, explainable pair scoring engine with missing-evidence exclusion and veto overrides.

Implements weighted rule heuristic scoring inspired by Fellegi-Sunter's field agreement:
  score = Σ(w_i * s_i) / Σ(w_i) over active rules with data
Applies domain-grounded vetoes and score caps to eliminate false merges on hard negatives:
  - GTIN match: floor at 0.97
  - GTIN conflict: VETO (score = 0.0)
  - Quantity conflict: VETO (score = 0.0)
  - Variant conflict (color, storage, model gen, residual tokens): cap at 0.55
  - Brand conflict: cap at 0.50

Every pair generates an explainable PairScore object containing per-rule scores,
contribution bars, reasons for, reasons against, and veto reasons.
"""

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from catalogiq.config import RulesConfig, load_rules_config, load_stopwords_config

_DEFAULT_FLUFF_WORDS = {
    "deal",
    "quality",
    "original",
    "authentic",
    "genuine",
    "offer",
    "special",
    "edition",
    "limited",
    "top",
    "rated",
    "free",
    "shipping",
    "delivery",
    "new",
    "arrival",
    "hot",
    "pure",
    "best",
    "super",
    "saver",
    "pack",
    "combo",
    "bogo",
}

_UNIT_WORDS = {
    "g",
    "gm",
    "gms",
    "gram",
    "grams",
    "kg",
    "kgs",
    "kilo",
    "kilogram",
    "kilograms",
    "ml",
    "mls",
    "l",
    "ltr",
    "liter",
    "liters",
    "litre",
    "litres",
    "cm",
    "mm",
    "m",
    "w",
    "watt",
    "watts",
    "gb",
    "tb",
    "mb",
    "kb",
    "uk",
    "us",
    "eu",
    "pcs",
    "piece",
    "pieces",
    "jar",
    "jars",
    "half",
    "quarter",
}


def _get_fluff_words() -> Set[str]:
    """Load fluff words dynamically from configuration."""
    words = set(_DEFAULT_FLUFF_WORDS)
    try:
        sw_cfg = load_stopwords_config()
        if sw_cfg.marketing_fluff:
            for phrase in sw_cfg.marketing_fluff:
                for w in phrase.lower().split():
                    words.add(w)
    except Exception:
        pass
    return words


_FLUFF_WORDS = _get_fluff_words()


@dataclass
class PairScore:
    """Detailed explainable score breakdown for a candidate pair."""

    i: int
    j: int
    listing_id_1: str
    listing_id_2: str
    base_score: float
    final_score: float
    band: str  # 'High', 'Medium', 'Low', 'Discard'
    vetoed: bool
    veto_reason: Optional[str]
    rule_scores: Dict[str, Optional[float]]
    rule_weights: Dict[str, float]
    rule_contributions: Dict[str, float]
    reasons_for: List[str]
    reasons_against: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert PairScore to serializable dictionary."""
        return {
            "i": self.i,
            "j": self.j,
            "listing_id_1": self.listing_id_1,
            "listing_id_2": self.listing_id_2,
            "base_score": round(self.base_score, 4),
            "final_score": round(self.final_score, 4),
            "band": self.band,
            "vetoed": self.vetoed,
            "veto_reason": self.veto_reason,
            "rule_scores": {
                k: (round(v, 4) if v is not None else None) for k, v in self.rule_scores.items()
            },
            "rule_weights": self.rule_weights,
            "rule_contributions": {k: round(v, 4) for k, v in self.rule_contributions.items()},
            "reasons_for": self.reasons_for,
            "reasons_against": self.reasons_against,
        }


def _compute_char_ngram_cosine(s1: str, s2: str, n: int = 3) -> float:
    """Compute character n-gram cosine similarity between two strings."""
    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0

    # Extract character n-grams
    ngrams1 = [s1[i : i + n] for i in range(max(1, len(s1) - n + 1))]
    ngrams2 = [s2[i : i + n] for i in range(max(1, len(s2) - n + 1))]

    counts1: Dict[str, int] = {}
    for ng in ngrams1:
        counts1[ng] = counts1.get(ng, 0) + 1

    counts2: Dict[str, int] = {}
    for ng in ngrams2:
        counts2[ng] = counts2.get(ng, 0) + 1

    # Dot product
    intersection = set(counts1.keys()) & set(counts2.keys())
    dot = sum(counts1[k] * counts2[k] for k in intersection)

    norm1 = sum(v * v for v in counts1.values()) ** 0.5
    norm2 = sum(v * v for v in counts2.values()) ** 0.5

    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot / (norm1 * norm2))


def _tokenize_title(text: str) -> List[str]:
    """Tokenize clean text into normalized words with separated units."""
    text = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    clean_tokens: List[str] = []
    for tok in text.split():
        if tok in {"5g", "4g", "3g", "2g"}:
            clean_tokens.append(tok)
            continue
        m = re.match(r"^(\d+)([a-z]+)$", tok)
        if m and m.group(2) in _UNIT_WORDS:
            clean_tokens.append(m.group(1))
            clean_tokens.append(m.group(2))
        else:
            clean_tokens.append(tok)
    return clean_tokens


@dataclass
class ListingFeatureCache:
    """Precomputed lightweight cached attributes for O(1) pair scoring."""

    listing_id: str
    title_clean: str
    tokens: List[str]
    tokens_set: Set[str]
    distinctive_tokens: Set[str]
    char_ngram_counts: Dict[str, int]
    char_ngram_norm: float
    brand_std: Optional[str]
    total_qty_base: Optional[float]
    base_unit: Optional[str]
    model_toks: Set[str]
    variant_toks: Set[str]
    all_toks: Set[str]
    category_std: Optional[str]
    price_inr: Optional[float]
    gtin_std: str
    gtin_status: str


def build_listing_cache(
    row: Dict[str, Any],
    config: RulesConfig,
    idf: Optional[Dict[str, float]] = None,
) -> ListingFeatureCache:
    """Build a precomputed feature cache for a single listing row."""
    t_clean = str(row.get("title_clean", "") or "").strip().lower()
    toks = _tokenize_title(t_clean)
    tok_set = set(toks)

    # Character n-grams for cosine similarity
    n = 3
    ngrams = [t_clean[i : i + n] for i in range(max(1, len(t_clean) - n + 1))]
    counts: Dict[str, int] = {}
    for ng in ngrams:
        counts[ng] = counts.get(ng, 0) + 1
    norm = sum(v * v for v in counts.values()) ** 0.5

    # Quantities to exclude from model tokens
    qty_nums: Set[str] = set()
    q = row.get("total_qty_base")
    if pd.notna(q) and q:
        q_val = float(q)
        qty_nums.add(str(int(q_val)) if q_val.is_integer() else str(q_val))
    uv = row.get("unit_value")
    if pd.notna(uv) and uv:
        uv_val = float(uv)
        qty_nums.add(str(int(uv_val)) if uv_val.is_integer() else str(uv_val))

    # Distinctive tokens (lexicon, model codes, or high IDF)
    color_lex = set(config.variant_lexicon.colors)
    size_lex = set(config.variant_lexicon.sizes)
    idf_thresh = config.residual_rule.idf_threshold

    distinctive: Set[str] = set()
    for t in tok_set:
        if t in _FLUFF_WORDS or t in _UNIT_WORDS or t in qty_nums:
            continue
        if t in color_lex or t in size_lex:
            distinctive.add(t)
        elif any(c.isdigit() for c in t) and not (len(t) == 1 and t in {"1", "2"}):
            distinctive.add(t)
        elif idf and idf.get(t, 0.0) >= idf_thresh:
            distinctive.add(t)

    # Model and variant tokens
    m_str = str(row.get("model_tokens", "") or "")
    v_str = str(row.get("variant_tokens", "") or "")
    m_toks = set(filter(None, [tk.strip().lower() for tk in m_str.split(",")]))
    v_toks = set(filter(None, [tk.strip().lower() for tk in v_str.split(",")]))

    b_val = row.get("brand_std")
    b_std = str(b_val).strip() if (pd.notna(b_val) and str(b_val).strip()) else None

    c_val = row.get("category_std")
    c_std = str(c_val).strip() if (pd.notna(c_val) and str(c_val).strip()) else None

    p_val = row.get("price_inr")
    p_inr = float(p_val) if (pd.notna(p_val) and float(p_val) > 0) else None

    q_base = float(q) if (pd.notna(q) and float(q) > 0) else None
    u_base = str(row.get("base_unit", "") or "").strip() or None

    g_std = str(row.get("gtin_std", "") or "").split(".")[0].strip()
    g_status = str(row.get("gtin_status", "") or "").strip()

    return ListingFeatureCache(
        listing_id=str(row.get("listing_id", "")),
        title_clean=t_clean,
        tokens=toks,
        tokens_set=tok_set,
        distinctive_tokens=distinctive,
        char_ngram_counts=counts,
        char_ngram_norm=norm,
        brand_std=b_std,
        total_qty_base=q_base,
        base_unit=u_base,
        model_toks=m_toks,
        variant_toks=v_toks,
        all_toks=m_toks | v_toks,
        category_std=c_std,
        price_inr=p_inr,
        gtin_std=g_std,
        gtin_status=g_status,
    )


def precompute_feature_cache(
    df: pd.DataFrame,
    config: Optional[RulesConfig] = None,
) -> List[ListingFeatureCache]:
    """Vectorized precomputation of listing features and corpus IDF."""
    cfg = config or load_rules_config()
    titles = [str(t).lower() for t in df.get("title_clean", df.get("title", []))]
    n_docs = len(titles)

    # Compute corpus document frequency
    doc_freq: Counter = Counter()
    for t in titles:
        toks = set(re.findall(r"[a-z0-9]+", t))
        for tok in toks:
            doc_freq[tok] += 1

    idf = {tok: float(np.log((n_docs + 1) / (df_count + 1))) for tok, df_count in doc_freq.items()}

    records = df.to_dict(orient="records")
    return [build_listing_cache(r, config=cfg, idf=idf) for r in records]


def score_pair(
    row1: Dict[str, Any],
    row2: Dict[str, Any],
    i: int = 0,
    j: int = 1,
    config: Optional[RulesConfig] = None,
    cache1: Optional[ListingFeatureCache] = None,
    cache2: Optional[ListingFeatureCache] = None,
) -> PairScore:
    """Score a single candidate listing pair with full explainability.

    Guarantees symmetry: score_pair(A, B) == score_pair(B, A).
    """
    cfg = config or load_rules_config()
    weights = cfg.weights
    overrides = cfg.overrides
    bands = cfg.bands

    # Build feature caches if not provided
    c1 = cache1 or build_listing_cache(row1, config=cfg)
    c2 = cache2 or build_listing_cache(row2, config=cfg)

    lid1 = str(row1.get("listing_id", c1.listing_id or i))
    lid2 = str(row2.get("listing_id", c2.listing_id or j))

    rule_scores: Dict[str, Optional[float]] = {}
    rule_weights: Dict[str, float] = {}
    reasons_for: List[str] = []
    reasons_against: List[str] = []

    # -------------------------------------------------------------
    # R1: Name Similarity (Mean of token_set_ratio & token_sort_ratio)
    # -------------------------------------------------------------
    t1 = c1.title_clean
    t2 = c2.title_clean
    if t1 and t2:
        sim_set = fuzz.token_set_ratio(t1, t2)
        sim_sort = fuzz.token_sort_ratio(t1, t2)
        r1_val = round((sim_set + sim_sort) / 200.0, 4)
        rule_scores["name_sim"] = r1_val
        rule_weights["name_sim"] = weights.name_sim
        if r1_val >= 0.85:
            reasons_for.append(f"High title similarity ({r1_val:.0%})")
        elif r1_val <= 0.60:
            reasons_against.append(f"Low title similarity ({r1_val:.0%})")
    else:
        rule_scores["name_sim"] = None

    # -------------------------------------------------------------
    # R2: TF-IDF Char n-gram Cosine Similarity
    # -------------------------------------------------------------
    if t1 and t2:
        if c1.char_ngram_norm > 0 and c2.char_ngram_norm > 0:
            d_small, d_large = c1.char_ngram_counts, c2.char_ngram_counts
            if len(d_small) > len(d_large):
                d_small, d_large = d_large, d_small
            dot = sum(cnt * d_large[ng] for ng, cnt in d_small.items() if ng in d_large)
            r2_val = round(float(dot / (c1.char_ngram_norm * c2.char_ngram_norm)), 4)
        else:
            r2_val = round(_compute_char_ngram_cosine(t1, t2, n=3), 4)

        rule_scores["tfidf_cos"] = r2_val
        rule_weights["tfidf_cos"] = weights.tfidf_cos
        if r2_val >= 0.80:
            reasons_for.append(f"High char n-gram overlap ({r2_val:.0%})")
        elif r2_val <= 0.50:
            reasons_against.append(f"Low char n-gram overlap ({r2_val:.0%})")
    else:
        rule_scores["tfidf_cos"] = None

    # -------------------------------------------------------------
    # R3: Brand Match
    # -------------------------------------------------------------
    b1 = c1.brand_std
    b2 = c2.brand_std
    brand_conflict = False

    if b1 and b2 and b1.strip() and b2.strip():
        if b1.strip().lower() == b2.strip().lower():
            rule_scores["brand"] = 1.0
            reasons_for.append(f"Matching brand: {b1}")
        else:
            rule_scores["brand"] = 0.0
            brand_conflict = True
            reasons_against.append(f"Different brands: '{b1}' vs '{b2}'")
        rule_weights["brand"] = weights.brand
    else:
        rule_scores["brand"] = None

    # -------------------------------------------------------------
    # R4: Quantity / Pack Size Match
    # -------------------------------------------------------------
    q1 = c1.total_qty_base
    q2 = c2.total_qty_base
    u1 = c1.base_unit
    u2 = c2.base_unit
    quantity_conflict = False

    if q1 is not None and q2 is not None:
        val1 = float(q1)
        val2 = float(q2)
        if u1 and u2 and u1 != u2:
            rule_scores["quantity"] = 0.0
            quantity_conflict = True
            reasons_against.append(f"Incompatible units: {val1:g}{u1} vs {val2:g}{u2}")
        else:
            diff_ratio = abs(val1 - val2) / max(val1, val2)
            u_str = u1 or ""
            if diff_ratio <= 0.001:
                rule_scores["quantity"] = 1.0
                reasons_for.append(f"Same net quantity: {val1:g}{u_str}")
            elif diff_ratio <= (overrides.quantity_tolerance_pct / 100.0):
                rule_scores["quantity"] = 0.5
                reasons_for.append(
                    f"Quantity within {overrides.quantity_tolerance_pct}%: {val1:g} vs {val2:g}{u_str}"
                )
            else:
                rule_scores["quantity"] = 0.0
                quantity_conflict = True
                reasons_against.append(f"Different pack size: {val1:g} vs {val2:g}{u_str}")
        rule_weights["quantity"] = weights.quantity
    else:
        rule_scores["quantity"] = None

    # -------------------------------------------------------------
    # R5: Model / Variant Tokens Match & Variant Conflict Detection
    # -------------------------------------------------------------
    v1_toks = c1.variant_toks
    v2_toks = c2.variant_toks
    all_toks1 = c1.all_toks
    all_toks2 = c2.all_toks

    variant_conflict = False

    # 1. Attribute-family variant token conflicts
    if v1_toks and v2_toks:
        if not (v1_toks & v2_toks):
            variant_conflict = True
            reasons_against.append(
                f"Variant conflict: {', '.join(sorted(v1_toks))} vs {', '.join(sorted(v2_toks))}"
            )
        else:
            diff1 = v1_toks - v2_toks
            diff2 = v2_toks - v1_toks

            ram1 = {t for t in diff1 if t.endswith(("gb", "tb", "mb"))}
            ram2 = {t for t in diff2 if t.endswith(("gb", "tb", "mb"))}
            if ram1 and ram2:
                variant_conflict = True
                reasons_against.append(
                    f"Storage/RAM conflict: {', '.join(sorted(ram1))} vs {', '.join(sorted(ram2))}"
                )

            shoe1 = {t for t in diff1 if t.startswith("uk_")}
            shoe2 = {t for t in diff2 if t.startswith("uk_")}
            if shoe1 and shoe2:
                variant_conflict = True
                reasons_against.append(
                    f"Shoe size conflict: {', '.join(sorted(shoe1))} vs {', '.join(sorted(shoe2))}"
                )

            app1 = {t for t in diff1 if t.startswith(("sz_", "waist_"))}
            app2 = {t for t in diff2 if t.startswith(("sz_", "waist_"))}
            if app1 and app2:
                variant_conflict = True
                reasons_against.append(
                    f"Apparel size conflict: {', '.join(sorted(app1))} vs {', '.join(sorted(app2))}"
                )

            dim1 = {t for t in diff1 if t.startswith("dim_")}
            dim2 = {t for t in diff2 if t.startswith("dim_")}
            if dim1 and dim2:
                variant_conflict = True
                reasons_against.append(
                    f"Dimension conflict: {', '.join(sorted(dim1))} vs {', '.join(sorted(dim2))}"
                )

            gen1 = {t for t in diff1 if t.startswith("gen_")}
            gen2 = {t for t in diff2 if t.startswith("gen_")}
            if gen1 and gen2:
                variant_conflict = True
                reasons_against.append(
                    f"Hardware generation conflict: {', '.join(sorted(gen1))} vs {', '.join(sorted(gen2))}"
                )

            jar1 = {t for t in diff1 if t.startswith("jar_")}
            jar2 = {t for t in diff2 if t.startswith("jar_")}
            if jar1 and jar2:
                variant_conflict = True
                reasons_against.append(
                    f"Jar count conflict: {', '.join(sorted(jar1))} vs {', '.join(sorted(jar2))}"
                )

    # 2. General Discriminative-Residual-Token Conflict Rule
    if not variant_conflict and cfg.residual_rule.enabled:
        d1 = c1.distinctive_tokens - c2.tokens_set
        d2 = c2.distinctive_tokens - c1.tokens_set
        if d1 and d2:
            fuzzy_ratio = cfg.residual_rule.fuzzy_typo_ratio
            r1 = []
            for t in d1:
                len_t = len(t)
                is_typo = False
                if len_t >= 4:
                    for tj in c2.tokens:
                        if abs(len_t - len(tj)) <= 2 and fuzz.ratio(t, tj) >= fuzzy_ratio:
                            is_typo = True
                            break
                if not is_typo:
                    r1.append(t)

            if r1:
                r2 = []
                for t in d2:
                    len_t = len(t)
                    is_typo = False
                    if len_t >= 4:
                        for ti in c1.tokens:
                            if abs(len_t - len(ti)) <= 2 and fuzz.ratio(t, ti) >= fuzzy_ratio:
                                is_typo = True
                                break
                    if not is_typo:
                        r2.append(t)

                if r1 and r2:
                    variant_conflict = True
                    reasons_against.append(
                        f"Distinctive residual tokens: {', '.join(sorted(r1))} vs {', '.join(sorted(r2))}"
                    )

    if all_toks1 and all_toks2:
        intersection = all_toks1 & all_toks2
        union = all_toks1 | all_toks2
        jaccard = len(intersection) / len(union) if union else 1.0
        rule_scores["model_token"] = round(jaccard, 4)
        rule_weights["model_token"] = weights.model_token
        if jaccard >= 0.6:
            reasons_for.append(f"Matching model/variant tokens: {', '.join(sorted(intersection))}")
        elif jaccard <= 0.2:
            reasons_against.append(f"Low model token overlap ({jaccard:.0%})")
    else:
        rule_scores["model_token"] = None

    # -------------------------------------------------------------
    # R6: Category Taxonomy Match
    # -------------------------------------------------------------
    c1_cat = c1.category_std
    c2_cat = c2.category_std

    if c1_cat and c2_cat and c1_cat != "Uncategorised" and c2_cat != "Uncategorised":
        if c1_cat == c2_cat:
            rule_scores["category"] = 1.0
            reasons_for.append(f"Same category: {c1_cat}")
        else:
            parent1 = c1_cat.split(">")[0].strip() if ">" in c1_cat else c1_cat
            parent2 = c2_cat.split(">")[0].strip() if ">" in c2_cat else c2_cat
            if parent1 == parent2:
                rule_scores["category"] = 0.5
                reasons_for.append(f"Same parent category: {parent1}")
            else:
                rule_scores["category"] = 0.0
                reasons_against.append(f"Different categories: '{c1_cat}' vs '{c2_cat}'")
        rule_weights["category"] = weights.category
    else:
        rule_scores["category"] = None

    # -------------------------------------------------------------
    # R7: Price Proximity
    # -------------------------------------------------------------
    pr1 = c1.price_inr
    pr2 = c2.price_inr

    if pr1 is not None and pr2 is not None and pr1 > 0 and pr2 > 0:
        p_diff_ratio = abs(pr1 - pr2) / max(pr1, pr2)
        tol_ratio = cfg.price_tolerance_ratio
        p_score = max(0.0, 1.0 - min(1.0, p_diff_ratio / tol_ratio))
        rule_scores["price_prox"] = round(p_score, 4)
        rule_weights["price_prox"] = weights.price_prox
        if p_score >= 0.8:
            reasons_for.append(f"Close pricing: ₹{pr1:,.0f} vs ₹{pr2:,.0f}")
        elif p_score <= 0.2:
            reasons_against.append(f"Divergent prices: ₹{pr1:,.0f} vs ₹{pr2:,.0f}")
    else:
        rule_scores["price_prox"] = None

    # -------------------------------------------------------------
    # Dynamic Weight Normalization (Missing-Evidence Exclusion)
    # -------------------------------------------------------------
    active_weights_sum = sum(rule_weights.values())
    if active_weights_sum > 0:
        weighted_sum = sum(rule_scores[r] * rule_weights[r] for r in rule_weights)
        base_score = float(weighted_sum / active_weights_sum)
        rule_contributions = {
            r: (rule_scores[r] * rule_weights[r]) / active_weights_sum for r in rule_weights
        }
    else:
        base_score = 0.0
        rule_contributions = {}

    final_score = base_score
    vetoed = False
    veto_reason = None

    # -------------------------------------------------------------
    # Overrides, Caps & Vetoes (Evaluated in strict precedence)
    # -------------------------------------------------------------
    # 1. Floor: Valid GTIN Match
    g1 = c1.gtin_std
    g2 = c2.gtin_std
    s1 = c1.gtin_status
    s2 = c2.gtin_status

    if s1 == "valid" and s2 == "valid" and len(g1) >= 8 and len(g2) >= 8:
        if g1 == g2:
            final_score = max(final_score, overrides.gtin_match_floor)
            reasons_for.append(f"Identical valid GTIN: {g1}")
        else:
            vetoed = True
            veto_reason = f"Conflicting valid GTINs ({g1} vs {g2})"
            final_score = 0.0
            reasons_against.append(veto_reason)

    # 2. Quantity Conflict VETO
    if not vetoed and quantity_conflict:
        vetoed = True
        veto_reason = f"Different pack size ({q1:g} vs {q2:g}{u1 or ''})"
        final_score = 0.0

    # 3. Score Caps
    if not vetoed:
        if brand_conflict:
            final_score = min(final_score, overrides.brand_conflict_cap)
        if variant_conflict:
            final_score = min(final_score, overrides.variant_conflict_cap)

    # -------------------------------------------------------------
    # Band Assignment
    # -------------------------------------------------------------
    if vetoed or final_score < bands.low:
        band = "Discard"
    elif final_score >= bands.high:
        band = "High"
    elif final_score >= bands.medium:
        band = "Medium"
    else:
        band = "Low"

    return PairScore(
        i=i,
        j=j,
        listing_id_1=lid1,
        listing_id_2=lid2,
        base_score=round(base_score, 4),
        final_score=round(final_score, 4),
        band=band,
        vetoed=vetoed,
        veto_reason=veto_reason,
        rule_scores=rule_scores,
        rule_weights=rule_weights,
        rule_contributions=rule_contributions,
        reasons_for=reasons_for,
        reasons_against=reasons_against,
    )


def score_candidate_pairs(
    df: pd.DataFrame,
    candidate_pairs: Set[Tuple[int, int]],
    config: Optional[RulesConfig] = None,
) -> List[PairScore]:
    """Score all candidate pairs produced by the blocking stage."""
    cfg = config or load_rules_config()
    scored_pairs: List[PairScore] = []

    # Vectorized / cached precomputation of listing features
    caches = precompute_feature_cache(df, config=cfg)
    records = df.to_dict(orient="records")

    for i, j in candidate_pairs:
        if 0 <= i < len(records) and 0 <= j < len(records):
            p_score = score_pair(
                records[i],
                records[j],
                i=i,
                j=j,
                config=cfg,
                cache1=caches[i],
                cache2=caches[j],
            )
            scored_pairs.append(p_score)

    return scored_pairs
