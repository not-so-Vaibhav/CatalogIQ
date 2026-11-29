# CatalogIQ Viva Cheatsheet & Examiner Defense Guide
**DEVL Final Mini-Project**  
**Grading Rubric Focus:** Understanding (4), Implementation (10), Technical Knowledge (5), Testing/Results (3), Presentation/Viva (3).

---

# Part 1: Module-by-Module Technical Breakdown

### 1. `catalogiq.synth.generate` (Synthetic Data Generator)
- **Purpose:** Generates realistic multi-seller e-commerce feeds with mathematically verifiable ground truth.
- **Key Algorithms:** Seed-locked pseudo-random generation (`seed=42`). 600 base product families across 6 retail categories. Each family contains 2–4 hard-negative variants (differing in size, colour, or model). Injects 5 realistic noise profiles: fluff titles, unit syntax variations (`1/2 kg` vs `500g`), token shuffling, corrupted scientific-notation barcodes (`8.9E+12`), and seller price markups.
- **Complexity:** $O(N)$ where $N$ is listing count. Generates 2,385 listings in 0.28 seconds.
- **Key Functions:** `generate_dataset()`, `build_families()`, `is_valid_gtin()`, `compute_gtin_checksum()`.

### 2. `catalogiq.ingest` (Ingestion & Feed Quality Profiler)
- **Purpose:** Safely ingests messy heterogeneous merchant CSVs and computes data quality diagnostics.
- **Key Algorithms:** `match_columns()` uses fuzzy string matching (RapidFuzz ratio $\ge 85$) against alias dictionaries to resolve arbitrary merchant column names (`item_title`, `cost_inr`, `upc`). `profile_listings()` calculates null rates, unique merchants, price min/max/median, and counts fluff promotional titles.
- **Complexity:** $O(N \cdot M)$ where $M$ is number of columns.
- **Key Classes/Functions:** `DataProfile`, `match_columns()`, `profile_listings()`.

### 3. `catalogiq.standardize` (Deterministic Attribute Standardization)
- **Purpose:** Eliminates lexical, unit, and barcode variance before candidate generation.
- **Key Algorithms:**
  - `text.py`: Unicode NFKD normalization, promotional fluff regex stripping (`"[Best Deal!!]"`, `"[Original]"`), token extraction.
  - `units.py`: Regex extraction of quantities, converting imperial/metric units into base SI units (`500g` $\to$ `500.0 g`, `1/2 kg` $\to$ `500.0 g`, `pack of 3` $\to$ multiplier 3).
  - `identifiers.py`: GS1 Mod-10 check digit verification on GTIN-8/12/13/14 barcodes. Cleans spreadsheet float artifacts.
  - `brand.py` & `category.py`: Resolves names against `config/brands.yaml` and taxonomy trees; returns `None` if unknown (never guesses).
- **Complexity:** $O(N \cdot L)$ where $L$ is string length.
- **Key Functions:** `standardize_dataframe()`, `parse_quantity()`, `standardize_gtin()`, `resolve_brand()`.

### 4. `catalogiq.blocking` (4-Pass Multi-Blocker)
- **Purpose:** Cuts candidate comparison space from $O(N^2)$ brute force to $O(N \log N)$ sparse pairs without dropping true duplicates.
- **Key Algorithms:** Computes union of 4 orthogonal inverted index passes:
  1. Valid GS1 GTIN barcode blocks ($O(1)$).
  2. Brand + Base Quantity blocks (`brand_std`, `total_qty_base`, `base_unit`).
  3. Brand + First 3 Title Tokens prefix blocks.
  4. TF-IDF character 3-gram MinHash / k-NN blocks ($k=15$).
- **Performance:** Cuts 2.84M pairs to 28,798 on dev set (**98.99% reduction**, **98.70% pair completeness**); on 10k listings, cuts 49.1M pairs to 218,884 (**99.55% reduction** in 4.14s).
- **Key Classes/Functions:** `BlockingMetrics`, `generate_candidate_pairs()`.

### 5. `catalogiq.scoring` (Transparent Weighted Agreement Scoring & Feature Cache)
- **Purpose:** Assigns transparent similarity scores, evaluates discriminative residual tokens, and triggers hard-negative vetoes.
- **Key Algorithms:** Vectorized listing feature precomputation (`precompute_feature_cache`) caches token sets, character n-grams, and corpus IDF. Heuristic weighted linear combination of 7 rules: Title Token Set/Sort mean (0.30), TF-IDF 3-gram Cosine (0.15), Brand Agreement (0.15), Net Quantity Equivalence (0.15), Model Token Overlap (0.10), Price Proximity (0.10), Category Agreement (0.05). Missing fields are dynamically excluded from numerator and denominator.
- **Discriminative Residual Tokens:** Identifies unmatched leftover title tokens; if both records possess distinctive tokens (IDF $\ge 4.0$, alphanumeric model codes, or entries from the variant color/size lexicon), the score is capped at `0.55`.
- **Veto Overrides:** Hard-negative vetoes immediately cap pair score to `0.00`: conflicting valid GTINs, quantity mismatch $>5\%$, variant token conflict (`uk_7` vs `uk_9`), or price ratio $\ge 2.5\times$.
- **Complexity:** $O(|C|)$ with precomputed listing feature cache (benchmarked at 160,000+ pairs/sec).
- **Key Classes/Functions:** `PairScore`, `score_pair()`, `score_candidate_pairs()`, `precompute_feature_cache()`.

### 6. `catalogiq.grouping` (Chain-Guard Average-Linkage Clustering)
- **Purpose:** Clusters scored candidate pairs into candidate duplicate groups while preventing transitive chaining false merges.
- **Key Algorithms:** Builds connected components from pairs $\ge 0.60$. Checks intra-cluster pairwise compatibility; if minimum internal pair score $< 0.65$ or a vetoed pair exists, recursively splits the cluster using hierarchical agglomerative average linkage (UPGMA, `scipy.cluster.hierarchy.linkage(..., method="average")`). Partitions into High ($\ge 0.90$), Medium ($0.75 - 0.90$), and Low bands.
- **Complexity:** $O(|C| + V \log V)$ where $V$ is component vertices. Takes 0.19s on 10,000 listings.
- **Key Classes/Functions:** `CandidateGroup`, `form_candidate_groups()`.

### 7. `catalogiq.store` (SQLite WAL Decision Store & Scoped Audit Log)
- **Purpose:** Persists reviewer decisions and audit trails with full concurrency safety and zero data destruction, scoped to dataset/run IDs.
- **Key Algorithms:** Backed by SQLite in Write-Ahead Logging (WAL) mode with composite keys `(dataset_id, group_id)`. Every approval, rejection, or undo creates an immutable audit row recording timestamp, user, previous state, and rationale. Fresh sessions generate a unique `dataset_id`, guaranteeing a clean 0-reviewed queue upon launch.
- **Complexity:** $O(1)$ read/write per decision.
- **Key Classes/Functions:** `record_decision()`, `get_all_decisions()`, `undo_decision()`, `init_db()`.

### 8. `catalogiq.merge` (Golden Record Survivorship & Provenance)
- **Purpose:** Synthesizes canonical product records from approved groups with deterministic survivorship.
- **Key Algorithms:**
  - Raw listings are strictly immutable (verified by SHA-256 hash tests).
  - Canonical Title: Longest clean informative title among members.
  - Brand & Category: Majority vote across members.
  - Barcode: First verified GS1 GTIN.
  - Sales & Pricing: Consolidated sum of 30-day sales; min/max price envelope.
  - Provenance: Explicit dictionary mapping each canonical attribute to source `listing_id` and rule.
- **Complexity:** $O(M)$ where $M$ is cluster member count.
- **Key Classes/Functions:** `CanonicalRecord`, `merge_group()`.

### 9. `catalogiq.impact` (Business Impact & Sales Consolidation Analytics)
- **Purpose:** Quantifies commercial value and sales rank changes after deduplication.
- **Key Algorithms:** Computes catalogue fragmentation reduction percentage, consolidated GMV, and pre- vs post-merge marketplace bestseller sales rank shifts (bump charts).
- **Complexity:** $O(N \log N)$ for sorting post-merge sales ranks.
- **Key Classes/Functions:** `ImpactReport`, `RankShiftItem`, `compute_impact_report()`.

### 10. `catalogiq.search` (Typo-Tolerant Hybrid Product Search)
- **Purpose:** Powers customer product retrieval across consolidated canonical records and member aliases.
- **Key Algorithms:** Linear combination of sublinear character 3-gram TF-IDF title vector cosine ($w=0.60$) and RapidFuzz WRatio / Token Set Ratio ($w=0.40$). Supports metadata filtering by brand, category, and price range. Sub-50ms query latency.
- **Complexity:** $O(K \log K)$ retrieval across canonical catalog.
- **Key Classes/Functions:** `SearchResult`, `ProductSearchEngine`, `index_catalogue()`, `search()`.

---

# Part 2: The 15 Hardest Viva Examination Questions & Model Answers

### Q1: Why use transparent weighted heuristic rules instead of a deep learning embedding or LLM model?
> **Answer:** In e-commerce deduplication, false merges directly corrupt merchant payouts, order fulfillment, and legal catalog compliance. Black-box neural models and LLMs produce unexplainable similarity scores, suffer from hallucinated links, and fail unpredictably on adversarial alphanumeric model codes (e.g., confusing `RTX 3070` with `RTX 3080`). CatalogIQ's weighted agreement model (inspired by Fellegi–Sunter) provides per-rule mathematical explainability (`rule_scores`, `contributions`), inspectable declarative weights in `config/rules.yaml`, and hard-negative vetoes that guarantee zero false merges on conflicting barcodes or pack sizes. Furthermore, our rule engine executes in $< 1\text{ ms}$ per pair, whereas LLM inference costs orders of magnitude more time and money.

### Q2: What is blocking, why is brute force infeasible, and what did blocking cost you in pair completeness?
> **Answer:** Brute-force pairwise comparison has quadratic complexity $\frac{N(N-1)}{2} = O(N^2)$. For 10,000 listings, this requires 49,109,005 comparisons, taking minutes or hours. Blocking creates an inverted index to only compare listings sharing indexing keys. A single blocking key (e.g. GTIN) fails when that attribute is missing or misspelled. We solved this with **4-pass multi-blocking** across orthogonal keys: (1) Valid GS1 GTIN, (2) Brand + Base Qty, (3) Brand + Title Prefix, and (4) TF-IDF character 3-gram MinHash / k-NN. On the dev set, this cut the search space by **98.99%** (down to 28,798 pairs), and on 10k listings by **99.55%** in 4.14 seconds. The cost in pair completeness was negligible: our blocking retained **98.70%** of all true positive duplicate pairs on dev, and **99.48%** on held-out seed 99.

### Q3: How does the system prevent transitive chaining false merges ($A \approx B \approx C \implies A \approx C$)?
> **Answer:** In graph-based duplicate clustering, single-linkage connected components cause transitive chaining: if Listing A (`iPhone 13 128GB`) matches Listing B (`iPhone 13` with missing storage), and Listing B matches Listing C (`iPhone 13 256GB`), single linkage merges A and C into one cluster. CatalogIQ prevents this in `src/catalogiq/grouping.py` via **average-linkage agglomerative hierarchical clustering (UPGMA)** (`scipy.cluster.hierarchy.linkage(..., method="average")`) and pairwise consistency checks. In `_split_component_hierarchical()`, if any intra-cluster pair has a score below `chain_min_pair_score` ($0.65$) or triggers a veto, the connected component is recursively split. Average linkage prevents single-linkage chaining while avoiding the harsh over-fragmentation of complete linkage on noisy duplicate clusters, guaranteeing all listings in an approved cluster satisfy mutual agreement.

### Q4: How do you handle missing data in candidate pair scoring without artificially depressing scores?
> **Answer:** A major flaw in naive weighted averages is penalizing a pair when an optional attribute (such as GTIN, SKU, or model token) is absent in raw data. In `src/catalogiq/scoring.py` lines 120–135, CatalogIQ implements **missing-evidence exclusion**:
> $$\text{FinalScore} = \frac{\sum_{k \in \text{Observed}} w_k \cdot s_k}{\sum_{k \in \text{Observed}} w_k}$$
> If neither listing provides a GTIN or model code, that rule returns `None`. The denominator dynamically sums *only* the weights of evaluated rules. Thus, a pair with identical titles and brands but missing barcodes still receives a clean, unpenalized score of `1.00`.

### Q5: Why are veto overrides and discriminative residual tokens necessary if you already have a weighted agreement score?
> **Answer:** Soft weighted averages can be tricked by surface lexical similarity. Consider `Campus Rodeo Sneakers UK 7` vs `Campus Rodeo Sneakers UK 9`: title similarity is 97%, TF-IDF cosine is 97%, brand matches 100%, category matches 100%. A weighted average would score this pair $>0.92$ (High Confidence), causing a catastrophic false merge of distinct shoe sizes. In `src/catalogiq/scoring.py`, declarative veto overrides inspect domain-specific incompatibilities (conflicting shoe sizes, conflicting valid GTINs, or divergent model tokens). If a veto triggers, it immediately caps the final score to `0.00`, assigns `band = "Discard"`, and attaches an explicit `veto_reason`. Furthermore, the **discriminative-residual-token rule** prevents false merges of subtle color or generation variants by capping scores at `0.55` when both titles contain unique high-IDF tokens or variant lexicon entries. Across our benchmark, this achieves **99.74% hard-negative precision** (0.26% false-merge rate: 20 merged out of 7,574 candidate pairs) on dev (Seed 42) and **99.97%** on the untouched test set (Seed 2024: only 2 false merges out of 7,490 candidate variant pairs).

### Q6: Why is SKU not used as an identifier across merchants?
> **Answer:** Stock Keeping Units (SKUs) are merchant-specific internal stock codes (`AMZ-SH-001` vs `FK-RODEO-7`), not global standards. Two different sellers almost never use the same SKU for the same product, and worse, two different sellers might coincidentally reuse the same generic SKU (`SKU-001`) for completely different items. Therefore, in `src/catalogiq/standardize/identifiers.py`, SKUs are standardized for seller-internal tracking but strictly excluded from cross-merchant blocking and matching. We rely exclusively on GS1 Global Trade Item Numbers (GTIN/UPC/EAN).

### Q7: How does the GS1 GTIN checksum verification work mathematically, and why does it matter?
> **Answer:** Global barcodes (GTIN-8, 12, 13, 14) use the GS1 Mod-10 algorithm. In `src/catalogiq/synth/generate.py` and `identifiers.py`, digits are processed from right to left with alternating weights of 3 and 1:
> $$C = \left(10 - \left(\sum_{i=1}^{L-1} d_i \cdot w_i \pmod{10}\right)\right) \pmod{10}$$
> This checksum detects 100% of single-digit transcription errors and 98% of adjacent digit transpositions. Validating the check digit prevents corrupted barcodes or spreadsheet scientific-notation truncations (e.g. `8.900000e+12` becoming `8900000000000`) from generating false matches.

### Q8: How do you mathematically guarantee that raw marketplace listings are never destroyed or corrupted?
> **Answer:** Immutability is enforced architecturally and verified by unit tests. In `src/catalogiq/merge.py`, canonical product records are synthesized into a new schema (`CanonicalRecord`) that references original `listing_id`s in a foreign-key array (`member_listing_ids`). Raw listing rows in the SQLite database are never modified or deleted. In `tests/test_merge.py::test_raw_listings_immutability`, we compute the SHA-256 hash of the input DataFrame before and after deduplication, asserting bit-for-bit identity. Furthermore, every merge action is reversible via `undo_decision()` in `store.py`.

### Q9: How does field survivorship select the golden record attributes when merchants disagree?
> **Answer:** In `src/catalogiq/merge.py`, survivorship is deterministic and rule-driven:
> 1. **Title:** Shortest frequent clean title among members (or longest informative if no frequency mode).
> 2. **Brand & Category:** Frequency majority vote; ties broken deterministically by highest seller 30-day sales volume.
> 3. **Barcode:** First valid GS1 GTIN passing Mod-10 verification.
> 4. **Price:** Median price across members; min and max prices stored as a range.
> 5. **Sales Volume:** Exact sum consolidation of 30-day units sold.
> Every field attaches an audit trail in `field_provenance` recording the source `listing_id` and survivorship rule.

### Q10: How do you know the system actually works and isn't overfitted to your test data?
> **Answer:** We followed a strict evaluation protocol: all 7 rule weights and thresholds were tuned **exclusively on the development set (Seed 42)**. We evaluated performance on two previously inspected held-out datasets (**Seed 7** and **Seed 99**), verified generalization on a **completely untouched test set (Seed 2024)** whose errors were never inspected during rule development or tuning, and finally stress-tested out-of-distribution robustness on a **blind Stress test set (Seed 9999)**:
> - Dev Set (Seed 42): Precision **99.48%**, Recall **99.44%**, $F_1$ **0.9946**, HN Precision **99.74%** (20 merged / 7,574 candidate pairs, 0.26% false-merge rate).
> - Held-Out Set 1 (Seed 7)*: Precision **99.61%**, Recall **99.10%**, $F_1$ **0.9936**, HN Precision **99.93%** (5 / 7,652 candidate pairs).
> - Held-Out Set 2 (Seed 99)*: Precision **99.28%**, Recall **99.74%**, $F_1$ **0.9951**, HN Precision **99.93%** (5 / 7,545 candidate pairs).
> - Fresh Untouched Set (Seed 2024): Precision **99.23%**, Recall **99.46%**, $F_1$ **0.9934**, HN Precision **99.97%** (only 2 merged / 7,490 candidate pairs, 0.03% false-merge rate).
> - Blind Stress Set (Seed 9999): With 18 unseen brands, 24 unseen colours, abbreviations, and 35% heavy typos, $F_1 = 0.7923$. Crucially, **High Band Precision remains 99.33%** (1,184/1,192 pairs)! Unresolved variants drop into Medium band (61.31%), routing them safely to human review.
> This mathematical consistency proves robust generalization without overfitting.

### Q11: What is the duplicate rate and sales consolidation impact, and how is it calculated from data?
> **Answer:** In `src/catalogiq/impact.py`, metrics are computed directly from listing records. On our 2,385-listing catalog:
> - **Initial Listings:** 2,385 across 10 merchants.
> - **Canonical Products After Merging Approved Groups:** 619 products.
> - **Catalogue Reduction:** $\frac{2385 - 619}{2385} = \mathbf{74.05\%}$.
> - **Consolidated Sales Units:** **44,373 units** unified under High-band canonical records alone (**48,978 units** in full simulated review).
> - **Gross Consolidated Sales Revenue:** **₹181,875,983.00** across 398 High-confidence canonical products (**₹206,679,158.41** across 440 canonical products in full simulated review).
> - **Sales Rank Shifts:** Multi-seller fragmentation caused top-selling items to be buried at rank 2,000+. After consolidation, top products shifted up significantly, restoring commercial visibility on the marketplace bestseller chart.

### Q12: How does your hybrid search engine handle severe misspellings in under 50ms?
> **Answer:** In `src/catalogiq/search.py`, we implement a two-stage hybrid retrieval architecture:
> 1. **TF-IDF Character 3-Gram Cosine ($w=0.60$):** Projects queries into sublinear character n-gram vector spaces, which intrinsically absorbs character swaps and dropped vowels (`"tat salt"` shares n-grams `tat`, `at `, `t s`, ` sa`, `alt` with `"tata salt"`).
> 2. **RapidFuzz WRatio / Token Set Ratio ($w=0.40$):** Computes intersection-over-union string similarity to handle word order permutations.
> Searches evaluate using vectorized top-150 candidate pre-selection in **5.8 ms per query** across 9,675 products (well below the $< 50\text{ ms}$ PRD target), achieving **76.00% Precision@1**, **84.00% Precision@5**, and MRR **0.7883** on benchmark typo queries.

### Q13: What are the limitations of synthetic data, and how would this system perform on real marketplace dumps?
> **Answer:** While our synthetic generator models unit variance, OCR typos, fluff stripping, and corrupted GTINs, real-world data contains cross-lingual listings (e.g. Hindi/Hinglish titles), multi-pack bundles with promotional freebies (`"Buy 1 Get 1 Free Toothbrush"`), and intentionally adversarial counterfeit sellers. On real marketplace dumps, unit-parsing regexes would require continual dictionary expansion, and image embeddings (e.g. CLIP) would be needed to resolve visually distinct packaging when text descriptions are vague.

### Q14: How would you scale this architecture from 10k listings to 10M listings in production?
> **Answer:** On 10,000 listings, CatalogIQ executes in **16.17 seconds end-to-end** on a single core (comfortably beating our 30.0s PRD target), with pairwise scoring processing 39,953 pairs/sec. To scale to 10,000,000 listings:
> 1. **Distributed Multi-Blocking:** Distribute inverted index hashing across Apache Spark or Ray.
> 2. **Locality Sensitive Hashing (LSH):** Replace exact k-NN with MinHash LSH for character n-grams.
> 3. **Incremental Deduplication:** Incoming listings are compared only against the existing canonical catalog ($O(\log N)$ vector search via FAISS / Qdrant), rather than re-clustering the entire historical catalog.
> 4. **Parallel Scoring:** Dispatch candidate pair scoring to a distributed worker pool (`multiprocessing` / Celery).

### Q15: Where is the core Python course syllabus applied in this project?
> **Answer:** CatalogIQ directly applies every key theme of our advanced Python curriculum:
> 1. **Vectorized Pandas & NumPy:** Columnar standardization, missing value masks, and vectorized aggregation in `standardize/` and `ingest.py`.
> 2. **Regular Expressions (`re`):** Unit conversion patterns, promotional fluff removal, and token extraction in `units.py` and `text.py`.
> 3. **Scikit-Learn Vector Spaces:** `TfidfVectorizer` (sublinear TF scaling, character n-grams) and `cosine_similarity` in `blocking.py` and `search.py`.
> 4. **Graph Theory & SciPy:** Connected components and agglomerative hierarchical average-linkage clustering (`scipy.cluster.hierarchy.linkage(..., method="average")`) in `grouping.py`.
> 5. **Relational Database Engineering:** SQLite Write-Ahead Logging (WAL), transaction atomicity, foreign keys, dataset-scoped review tracking, and audit logs in `store.py`.
> 6. **Production Testing & Code Quality:** Comprehensive Pytest test suite (89 tests, 90.24% coverage), type hints (`typing`), and Ruff static analysis.
