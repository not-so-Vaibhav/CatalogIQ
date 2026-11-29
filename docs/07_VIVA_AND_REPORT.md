# 07 — Report skeleton & Viva guide (fill with REAL numbers after Phase 8)

## Final report outline (aim 10–14 pages)
1. Problem statement & objectives (O1–O7) · 2. Assumptions & scope · 3. Literature/approach (record linkage, blocking, fuzzy matching, TF-IDF; Fellegi–Sunter idea of weighted agreement) · 4. System architecture (diagram) · 5. Data (synthetic generator, noise model, ground truth, hard negatives) · 6. Methodology (standardization → blocking → scoring → grouping → merge) · 7. Implementation (modules, UI) · 8. Testing · 9. Results (tables/figures: P/R/F1, bands, ablation, scalability, impact) · 10. Error analysis & limitations · 11. Future work (embeddings, image matching, active learning from reviewer decisions) · 12. Conclusion · Appendix: screenshots, config, how to run.

## 5-minute demo script
1. (30s) Problem + objectives (Home page). 2. (45s) Generate data → show messy examples. 3. (45s) Standardize before/after. 4. (45s) Candidate groups + how blocking avoids n². 5. (75s) Review: a High-confidence group (approve) and a **hard negative that did NOT merge** with the rule breakdown. 6. (45s) Impact page — rank shifts. 7. (30s) Search with a typo. 8. (15s) Metrics + tests.

## Likely viva questions (prepare answers from the actual code)
- Why not just compare titles with exact match? / Why fuzzy + TF-IDF + rules together?
- What is blocking, and what is the cost of brute force vs your approach? What did blocking cost you in recall (pair completeness)?
- Why transparent weighted rules instead of an ML classifier? What would you do with labelled data? (logistic regression on the same rule scores; active learning from reviewer decisions)
- How do you handle missing data? (exclude missing evidence from the weighted average) · Why are vetoes needed? (hard negatives)
- Why is SKU not used as an identifier? · How does GTIN checksum work? (mod-10, alternating 1/3 weights)
- How do you prevent chain merges (A~B, B~C)? · How is the golden record chosen? · How do you guarantee original references are preserved and merges reversible?
- How do you know it works? (ground truth, P/R/F1, band calibration, ablation) · Limits of synthetic data? How would it behave on real data?
- How would it scale to 10M listings? (distributed blocking, LSH/MinHash, incremental matching)
- What is the duplicate rate and sales-consolidation impact on your data, and how is it computed?
- Where is the Colab/Python content from the course used? (pandas, regex, text processing, TF-IDF, visualisation)
