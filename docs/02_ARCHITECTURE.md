# 02 — Architecture & Algorithms

## 1. Pipeline
```
raw CSV ─► ingest/profile ─► standardize ─► blocking ─► pair scoring ─► grouping ─► review (human)
                                                                                      │
 search index ◄── canonical catalogue (merge + survivorship) ◄── approved groups ◄────┘
                                  │
                                  └─► impact report / exports
```
Raw listings are never modified. Standardized columns are added alongside (`*_std`).

## 2. Repository layout
```
catalogiq/
  AGENTS.md  README.md  requirements.txt  pyproject.toml
  config/ rules.yaml brands.yaml categories.yaml units.yaml stopwords.yaml
  data/ raw/ processed/ app.db            (generated; gitignored except sample)
  src/catalogiq/
    config.py          load/validate YAML, dataclasses
    ingest.py          read CSV, schema check, profile()
    standardize/       text.py units.py brand.py category.py identifiers.py price.py pipeline.py
    blocking.py        multiple blockers → candidate pairs (set of (i,j))
    scoring.py         rule functions, veto logic, explainable PairScore
    grouping.py        graph components + average-link split + group stats
    store.py           SQLite: decisions, audit_log, canonical map, undo
    merge.py           survivorship → canonical products
    impact.py          before/after metrics, rank shifts
    search.py          TF-IDF + rapidfuzz hybrid search
    evaluate.py        P/R/F1, blocking metrics, sweeps, ablation
    synth/generate.py  seeded messy dataset + ground truth
  app/  Home.py  pages/1_Data.py 2_Standardize.py 3_Groups.py 4_Review.py 5_Impact.py 6_Search.py 7_Rules_Lab.py 8_How_It_Works.py
        ui/theme.py components.py charts.py   .streamlit/config.toml
  notebooks/CatalogIQ_Colab.ipynb
  tests/ test_*.py    reports/ evaluation.md  docs/screenshots/
```

## 3. Data model
`listings` (immutable): `listing_id, seller_id, seller_name, title, brand, category, gtin, sku, price, unit_text, pack_text, description, units_sold_30d, listed_on`
Standardized (added): `title_clean, brand_std, category_std, gtin_std (valid|invalid|missing), qty_value, qty_unit (g|ml|pc), pack_count, total_qty_base, model_tokens, variant_tokens (color/size/flavour), price_inr`
`candidate_pairs`: `i, j, rule_scores{...}, score, vetoed, veto_reason, reasons_for[], reasons_against[]`
`groups`: `group_id, members[], band, avg_score, min_pair_score, status(pending|approved|rejected|partial)`
`canonical_products`: `canonical_id, name, brand, category, qty, gtin, listing_ids[], created_by, created_at`
`decisions` + `audit_log`: `who, action, group_id, before, after, timestamp, note`

## 4. Standardization rules (each is a small, tested function)
- **Text:** NFKD → ASCII fold, lowercase, remove marketing fluff (`best deal|free shipping|new arrival|original|100% genuine|...` from stopwords.yaml), strip punctuation, collapse spaces, fix common typos via brand/term dictionary + rapidfuzz (score ≥ 90).
- **Units/quantity:** regex parse `(\d+(\.\d+)?|\d+/\d+|½)\s*(kg|g|gm|gms|gram|grams|mg|l|ltr|litre|ml|oz|lb|pc|pcs|pieces|pack)`; handle `6 x 200 ml`, `pack of 6`, `6pk`, `2*500g`. Convert to base units (g, ml, pc). Store `qty_value, qty_unit, pack_count, total_qty_base`.
- **Brand:** dictionary (with aliases) match on brand field then title prefix/any token; fuzzy fallback; unknown → `None` (never guess).
- **Category:** map free-text categories & synonyms to a canonical 2-level taxonomy (categories.yaml); fallback keyword-in-title; report mapping coverage.
- **Identifiers:** strip non-digits; recover leading zeros (12-digit UPC→13 EAN, Excel scientific notation like `8.90E+12` flagged invalid); validate GTIN-8/12/13/14 mod-10 checksum → `valid|invalid|missing`. SKU is seller-local → never used as a global key (explain in viva).
- **Price:** parse `₹1,299`, `Rs. 1299/-`, `INR 1299.00` → float.
- **Model/variant tokens:** alphanumeric model codes (e.g. `sm-g991b`, `a15`), colours, storage sizes (`128gb`), flavours → used for veto/penalty.

## 5. Candidate generation (blocking) — avoids O(n²)
Union of blockers (each returns pairs; dedupe):
1. **GTIN block:** same valid `gtin_std`.
2. **Brand + qty block:** same `brand_std` & `total_qty_base` (or same model token).
3. **Token-prefix block:** first 2 significant title tokens + category.
4. **TF-IDF kNN block:** char 3–5-gram TF-IDF on `title_clean`, cosine top-k (k=10) per listing within same category (sparse matrix → `NearestNeighbors(metric='cosine', algorithm='brute')` on sparse or chunked dot product).
Report: pairs without blocking `n(n-1)/2` vs with blocking → **reduction ratio**; and **pair completeness** (true duplicate pairs retained) against ground truth.
Complexity talking point: brute force O(n²·L); blocking ≈ O(n·b) where b = avg block size.

## 6. Pair scoring — transparent weighted rules (config/rules.yaml)
`score = Σ wᵢ·sᵢ / Σ wᵢ(over rules with data)` (missing evidence is *excluded*, not counted as mismatch), then vetoes/caps.

| Rule | sᵢ definition | Default weight |
|---|---|---|
| R1 name_sim | `rapidfuzz.fuzz.token_set_ratio` on title_clean /100 (use mean with token_sort_ratio) | 0.30 |
| R2 tfidf_cos | cosine on char n-gram TF-IDF | 0.15 |
| R3 brand | 1 same, 0 different, excluded if either missing | 0.15 |
| R4 quantity | 1 same total_qty_base, 0.5 if within 2%, 0 else, excluded if either missing | 0.15 |
| R5 model_token | Jaccard of model/variant tokens | 0.10 |
| R6 category | 1 same leaf, 0.5 same parent, 0 else | 0.05 |
| R7 price_prox | `1 - min(1, |p1-p2| / max(p1,p2) / 0.25)` | 0.10 |

**Overrides:**
- **GTIN match (both valid, equal)** → score = max(score, 0.97), reason "same GTIN".
- **GTIN conflict (both valid, different)** → VETO (different products), reason shown.
- **Quantity conflict** (both known, differ > 2%) → VETO "different pack size".
- **Variant conflict** (colour/storage/flavour tokens both present & different) → cap score at 0.55.
- **Brand conflict** (both known, different) → cap at 0.50.
Bands: `High ≥ 0.90`, `Medium 0.75–0.90`, `Low 0.60–0.75`, below 0.60 discarded (all configurable).
Every `PairScore` stores `rule_scores`, `reasons_for`, `reasons_against`, `veto_reason`.

## 7. Grouping
1. Build graph from pairs with score ≥ low threshold and not vetoed.
2. Connected components = initial groups.
3. **Chaining guard:** for each component, compute pairwise matrix; if `min_pair_score < chain_min (0.55)` or size > `max_group_size (20)`, split with **average-linkage hierarchical clustering** (scipy) cut at `1 - low_threshold`.
4. Group band = band of the group's *average* pairwise score; also store min score. Singletons are not groups.
5. Suggest canonical = most complete record (rules in §8).

## 8. Merge & survivorship
Golden record per field: `name` = shortest clean title with the highest frequency among members (tie → most complete); `brand/category` = majority vote; `gtin` = any valid one; `qty` = majority; `price` = median (also show min/max); `sales` = **sum**. Provenance kept per field (which listing supplied it). Unmerge restores original state.

## 9. Impact report metrics
Listings before → canonical products after; duplicates removed; duplicate rate = `(listings − products)/listings`; **sales consolidation:** number of products whose 30-day sales were split across ≥2 listings, and revenue now attributed correctly; **rank shifts:** top-10 by units before vs after merge (table + slope/bump chart); per-seller listing counts & duplicate share; per-category reduction; estimated reporting error removed. Everything recomputed from approved decisions only (and a "if all high-confidence approved" projection).

## 10. Search
Index canonical products + aliases (all member titles). Query → normalise with same pipeline → score = 0.6·TF-IDF cosine + 0.4·rapidfuzz WRatio; typo-tolerant; filters; return product cards with member listings and highlighted matching tokens. Include precision@5 on a small labelled query set in the evaluation.

## 11. Performance
Vectorise where possible; cache with `st.cache_data`; progress bars for stages; target 10k listings < 30 s. Log stage timings and show them in UI.
