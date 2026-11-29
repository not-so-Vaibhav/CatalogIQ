"""Transparent, explainable pair scoring engine with missing-evidence exclusion and veto overrides.

Implements weighted rule heuristic scoring inspired by Fellegi-Sunter's field agreement:
  score = Σ(w_i * s_i) / Σ(w_i) over active rules with data
Applies domain-grounded vetoes and score caps to eliminate false merges on hard negatives:
  - GTIN match: floor at 0.97
  - GTIN conflict: VETO (score = 0.0)
  - Quantity conflict: VETO (score = 0.0)
  - Variant conflict (color, storage, model gen): cap at 0.55
  - Brand conflict: cap at 0.50

Every pair generates an explainable PairScore object containing per-rule scores,
contribution bars, reasons for, reasons against, and veto reasons.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd
from rapidfuzz import fuzz

from catalogiq.config import RulesConfig, load_rules_config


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

    counts1 = {}
    for ng in ngrams1:
        counts1[ng] = counts1.get(ng, 0) + 1

    counts2 = {}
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


def score_pair(
    row1: Dict[str, Any],
    row2: Dict[str, Any],
    i: int = 0,
    j: int = 1,
    config: Optional[RulesConfig] = None,
) -> PairScore:
    """Score a single candidate listing pair with full explainability.

    Guarantees symmetry: score_pair(A, B) == score_pair(B, A).
    """
    cfg = config or load_rules_config()
    weights = cfg.weights
    overrides = cfg.overrides
    bands = cfg.bands

    lid1 = str(row1.get("listing_id", i))
    lid2 = str(row2.get("listing_id", j))

    rule_scores: Dict[str, Optional[float]] = {}
    rule_weights: Dict[str, float] = {}
    reasons_for: List[str] = []
    reasons_against: List[str] = []

    # -------------------------------------------------------------
    # R1: Name Similarity (Mean of token_set_ratio & token_sort_ratio)
    # -------------------------------------------------------------
    t1 = str(row1.get("title_clean", "")).strip()
    t2 = str(row2.get("title_clean", "")).strip()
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
    b1 = row1.get("brand_std")
    b2 = row2.get("brand_std")
    brand_conflict = False

    if b1 and b2 and isinstance(b1, str) and isinstance(b2, str) and b1.strip() and b2.strip():
        if b1.strip().lower() == b2.strip().lower():
            rule_scores["brand"] = 1.0
            reasons_for.append(f"Matching brand: {b1}")
        else:
            rule_scores["brand"] = 0.0
            brand_conflict = True
            reasons_against.append(f"Different brands: '{b1}' vs '{b2}'")
        rule_weights["brand"] = weights.brand
    else:
        # Missing evidence is excluded
        rule_scores["brand"] = None

    # -------------------------------------------------------------
    # R4: Quantity / Pack Size Match
    # -------------------------------------------------------------
    q1 = row1.get("total_qty_base")
    q2 = row2.get("total_qty_base")
    u1 = row1.get("base_unit")
    u2 = row2.get("base_unit")
    quantity_conflict = False

    q1_valid = pd.notna(q1) and float(q1) > 0
    q2_valid = pd.notna(q2) and float(q2) > 0

    if q1_valid and q2_valid:
        val1 = float(q1)
        val2 = float(q2)
        if u1 and u2 and u1 != u2:
            # Incompatible base units (e.g. g vs ml)
            rule_scores["quantity"] = 0.0
            quantity_conflict = True
            reasons_against.append(f"Incompatible units: {val1}{u1} vs {val2}{u2}")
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
    m1_str = str(row1.get("model_tokens", "") or "")
    m2_str = str(row2.get("model_tokens", "") or "")
    v1_str = str(row1.get("variant_tokens", "") or "")
    v2_str = str(row2.get("variant_tokens", "") or "")

    m1_toks = set(filter(None, [t.strip().lower() for t in m1_str.split(",")]))
    m2_toks = set(filter(None, [t.strip().lower() for t in m2_str.split(",")]))
    v1_toks = set(filter(None, [t.strip().lower() for t in v1_str.split(",")]))
    v2_toks = set(filter(None, [t.strip().lower() for t in v2_str.split(",")]))

    all_toks1 = m1_toks | v1_toks
    all_toks2 = m2_toks | v2_toks

    variant_conflict = False
    # Variant conflict detection:
    # 1. Total disjoint: color/storage/generation tokens both present but disjoint
    if v1_toks and v2_toks:
        if not (v1_toks & v2_toks):
            variant_conflict = True
            reasons_against.append(
                f"Variant conflict: {', '.join(sorted(v1_toks))} vs {', '.join(sorted(v2_toks))}"
            )
        else:
            # 2. Attribute-family conflict: items share some tokens (e.g. 512gb ssd) but differ in another (8gb vs 16gb)
            diff1 = v1_toks - v2_toks
            diff2 = v2_toks - v1_toks

            # Storage / RAM conflict
            ram1 = {t for t in diff1 if t.endswith(("gb", "tb", "mb"))}
            ram2 = {t for t in diff2 if t.endswith(("gb", "tb", "mb"))}
            if ram1 and ram2:
                variant_conflict = True
                reasons_against.append(f"Storage/RAM conflict: {', '.join(sorted(ram1))} vs {', '.join(sorted(ram2))}")

            # Shoe size conflict
            shoe1 = {t for t in diff1 if t.startswith("uk_")}
            shoe2 = {t for t in diff2 if t.startswith("uk_")}
            if shoe1 and shoe2:
                variant_conflict = True
                reasons_against.append(f"Shoe size conflict: {', '.join(sorted(shoe1))} vs {', '.join(sorted(shoe2))}")

            # Apparel size conflict
            app1 = {t for t in diff1 if t.startswith(("sz_", "waist_"))}
            app2 = {t for t in diff2 if t.startswith(("sz_", "waist_"))}
            if app1 and app2:
                variant_conflict = True
                reasons_against.append(f"Apparel size conflict: {', '.join(sorted(app1))} vs {', '.join(sorted(app2))}")

            # Dimension / size conflict
            dim1 = {t for t in diff1 if t.startswith("dim_")}
            dim2 = {t for t in diff2 if t.startswith("dim_")}
            if dim1 and dim2:
                variant_conflict = True
                reasons_against.append(f"Dimension conflict: {', '.join(sorted(dim1))} vs {', '.join(sorted(dim2))}")

            # Hardware generation conflict
            gen1 = {t for t in diff1 if t.startswith("gen_")}
            gen2 = {t for t in diff2 if t.startswith("gen_")}
            if gen1 and gen2:
                variant_conflict = True
                reasons_against.append(f"Hardware generation conflict: {', '.join(sorted(gen1))} vs {', '.join(sorted(gen2))}")

            # Jar count conflict (appliances)
            jar1 = {t for t in diff1 if t.startswith("jar_")}
            jar2 = {t for t in diff2 if t.startswith("jar_")}
            if jar1 and jar2:
                variant_conflict = True
                reasons_against.append(f"Jar count conflict: {', '.join(sorted(jar1))} vs {', '.join(sorted(jar2))}")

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
    c1 = row1.get("category_std")
    c2 = row2.get("category_std")

    if (
        c1
        and c2
        and isinstance(c1, str)
        and isinstance(c2, str)
        and c1 != "Uncategorised"
        and c2 != "Uncategorised"
    ):
        if c1 == c2:
            rule_scores["category"] = 1.0
            reasons_for.append(f"Same category: {c1}")
        else:
            parent1 = c1.split(">")[0].strip() if ">" in c1 else c1
            parent2 = c2.split(">")[0].strip() if ">" in c2 else c2
            if parent1 == parent2:
                rule_scores["category"] = 0.5
                reasons_for.append(f"Same parent category: {parent1}")
            else:
                rule_scores["category"] = 0.0
                reasons_against.append(f"Different categories: '{c1}' vs '{c2}'")
        rule_weights["category"] = weights.category
    else:
        rule_scores["category"] = None

    # -------------------------------------------------------------
    # R7: Price Proximity
    # -------------------------------------------------------------
    p1 = row1.get("price_inr")
    p2 = row2.get("price_inr")

    if pd.notna(p1) and pd.notna(p2) and float(p1) > 0 and float(p2) > 0:
        pr1, pr2 = float(p1), float(p2)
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
    g1 = str(row1.get("gtin_std", "") or "").split(".")[0].strip()
    g2 = str(row2.get("gtin_std", "") or "").split(".")[0].strip()
    s1 = row1.get("gtin_status")
    s2 = row2.get("gtin_status")

    if s1 == "valid" and s2 == "valid" and len(g1) >= 8 and len(g2) >= 8:
        if g1 == g2:
            final_score = max(final_score, overrides.gtin_match_floor)
            reasons_for.append(f"Identical valid GTIN: {g1}")
        else:
            # 2. GTIN Conflict VETO
            vetoed = True
            veto_reason = f"Conflicting valid GTINs ({g1} vs {g2})"
            final_score = 0.0
            reasons_against.append(veto_reason)

    # 3. Quantity Conflict VETO
    if not vetoed and quantity_conflict:
        vetoed = True
        veto_reason = f"Different pack size ({q1:g} vs {q2:g}{u1 or ''})"
        final_score = 0.0

    # 4. Score Caps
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

    # Convert dataframe to record dicts for rapid row lookup
    records = df.to_dict(orient="records")

    for i, j in candidate_pairs:
        if 0 <= i < len(records) and 0 <= j < len(records):
            p_score = score_pair(records[i], records[j], i=i, j=j, config=cfg)
            scored_pairs.append(p_score)

    return scored_pairs
