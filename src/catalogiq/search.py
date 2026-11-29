"""Hybrid typo-tolerant search engine for CatalogIQ.

Indexes canonical products and member aliases using a linear combination of
TF-IDF vector cosine similarity and RapidFuzz WRatio / token-set ratio.
Supports metadata filtering (brand, category, price range) and query token highlighting.
"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from catalogiq.config import RulesConfig, load_rules_config
from catalogiq.merge import CanonicalRecord
from catalogiq.standardize.text import clean_text


@dataclass
class SearchResult:
    """Ranked search result card with score breakdown and highlighted tokens."""

    canonical_product: CanonicalRecord
    hybrid_score: float
    tfidf_score: float
    fuzzy_score: float
    highlighted_title: str
    matched_alias: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for UI rendering."""
        d = self.canonical_product.to_dict()
        d["hybrid_score"] = round(self.hybrid_score, 4)
        d["tfidf_score"] = round(self.tfidf_score, 4)
        d["fuzzy_score"] = round(self.fuzzy_score, 4)
        d["highlighted_title"] = self.highlighted_title
        d["matched_alias"] = self.matched_alias
        return d


class ProductSearchEngine:
    """Hybrid TF-IDF + RapidFuzz search index over consolidated catalogue."""

    def __init__(self, config: Optional[RulesConfig] = None):
        self.cfg = config or load_rules_config()
        self.w_tfidf = self.cfg.search.w_tfidf
        self.w_fuzzy = self.cfg.search.w_fuzzy
        self.products: List[CanonicalRecord] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix: Optional[np.ndarray] = None
        self.product_alias_map: Dict[str, List[str]] = {}
        self.search_docs: List[str] = []

    def index_catalogue(
        self,
        products: List[CanonicalRecord],
        df_listings: Optional[pd.DataFrame] = None,
    ) -> "ProductSearchEngine":
        """Build TF-IDF and alias indexes over canonical products."""
        self.products = products
        self.product_alias_map.clear()
        self.search_docs.clear()

        # Build listing lookup if dataframe provided
        lid_to_title: Dict[str, str] = {}
        if df_listings is not None:
            for _, row in df_listings.iterrows():
                lid = str(row.get("listing_id"))
                t = str(row.get("title_clean") or row.get("title") or "")
                if t:
                    lid_to_title[lid] = t

        for p in self.products:
            # Collect aliases from member listings
            aliases = []
            for lid in p.member_listing_ids:
                if lid in lid_to_title:
                    aliases.append(lid_to_title[lid])
            self.product_alias_map[p.canonical_product_id] = aliases

            # Composite search document: canonical title + brand + category + all aliases
            doc_parts = [
                clean_text(p.canonical_title),
                clean_text(p.brand or ""),
                clean_text(p.category or ""),
                " ".join([clean_text(a) for a in aliases]),
            ]
            composite_doc = " ".join([part for part in doc_parts if part])
            self.search_docs.append(composite_doc)

        if self.search_docs:
            # Word-level n-grams with sublinear tf scaling
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                lowercase=True,
                sublinear_tf=True,
            )
            self.tfidf_matrix = self.vectorizer.fit_transform(self.search_docs)
        else:
            self.vectorizer = None
            self.tfidf_matrix = None

        return self

    def _highlight_tokens(self, text: str, query_tokens: Set[str]) -> str:
        """Surround matching query tokens with markdown bolding."""
        if not text or not query_tokens:
            return text

        words = text.split()
        highlighted = []
        for word in words:
            clean_w = re.sub(r"[^\w]", "", word.lower())
            if clean_w in query_tokens or any(q in clean_w for q in query_tokens if len(q) >= 3):
                highlighted.append(f"**{word}**")
            else:
                highlighted.append(word)
        return " ".join(highlighted)

    def search(
        self,
        query: str,
        brand_filter: Optional[str] = None,
        category_filter: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        limit: int = 10,
    ) -> List[SearchResult]:
        """Perform hybrid search with metadata filters and token highlighting."""
        if not self.products:
            return []

        c_query = clean_text(query)
        if not c_query:
            return []

        q_tokens = set(c_query.split())

        # 1. Compute TF-IDF Cosine Similarities
        if self.vectorizer is not None and self.tfidf_matrix is not None:
            q_vec = self.vectorizer.transform([c_query])
            tfidf_sims = cosine_similarity(q_vec, self.tfidf_matrix)[0]
        else:
            tfidf_sims = np.zeros(len(self.products))

        candidates: List[SearchResult] = []

        # 2. Candidate Preselection for Sublinear Scalability
        n_prods = len(self.products)
        top_cand = 150
        if n_prods > top_cand and self.tfidf_matrix is not None:
            candidate_indices = np.argpartition(tfidf_sims, -top_cand)[-top_cand:]
        else:
            candidate_indices = range(n_prods)

        # 3. Compute Fuzzy WRatio and Aggregate Scores across Candidates
        for idx in candidate_indices:
            prod = self.products[idx]
            # Apply Filters
            if brand_filter and str(prod.brand).lower() != brand_filter.lower():
                continue
            if category_filter:
                p_cat = str(prod.category or "").lower()
                c_filter = category_filter.lower()
                if not (p_cat == c_filter or p_cat.startswith(c_filter) or c_filter in p_cat):
                    continue
            if min_price is not None and prod.median_price < min_price:
                continue
            if max_price is not None and prod.median_price > max_price:
                continue

            tfidf_sc = float(tfidf_sims[idx])

            # Fuzzy similarity against canonical title & aliases
            clean_canon = clean_text(prod.canonical_title)
            fuzzy_canon = (
                fuzz.token_set_ratio(c_query, clean_canon) * 0.5
                + fuzz.WRatio(c_query, clean_canon) * 0.5
            ) / 100.0

            best_fuzzy = fuzzy_canon
            best_alias = None

            # Check aliases
            aliases = self.product_alias_map.get(prod.canonical_product_id, [])
            for alias in aliases:
                c_alias = clean_text(alias)
                f_sc = (
                    fuzz.token_set_ratio(c_query, c_alias) * 0.5
                    + fuzz.WRatio(c_query, c_alias) * 0.5
                ) / 100.0
                if f_sc > best_fuzzy:
                    best_fuzzy = f_sc
                    best_alias = alias

            # Combined hybrid score
            hybrid = self.w_tfidf * tfidf_sc + self.w_fuzzy * best_fuzzy

            # Only retain candidates with meaningful relevance
            if hybrid >= 0.15 or best_fuzzy >= 0.40:
                highlighted = self._highlight_tokens(prod.canonical_title, q_tokens)
                candidates.append(
                    SearchResult(
                        canonical_product=prod,
                        hybrid_score=hybrid,
                        tfidf_score=tfidf_sc,
                        fuzzy_score=best_fuzzy,
                        highlighted_title=highlighted,
                        matched_alias=best_alias,
                    )
                )

        # 3. Sort descending by hybrid score, then by 30-day sales volume (business tie-breaker)
        candidates.sort(key=lambda r: (-r.hybrid_score, -r.canonical_product.total_units_sold_30d))

        return candidates[:limit]
