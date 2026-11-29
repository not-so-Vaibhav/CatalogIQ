# 05 — Testing & Evaluation Plan (3 marks: testing, results, documentation)

## 1. Unit tests (`pytest`, target ≥ 85% coverage on `src/`)
| Module | Must-have cases |
|---|---|
| units | `500g`, `0.5 kg`, `1/2 kg`, `½kg`, `500 GMS`, `6 x 200 ml`, `pack of 6`, `2*500g`, `1.5L`, `750 ml`, no-unit title → None; equality of equivalent forms in base units |
| identifiers | valid GTIN-13/12/8 pass checksum; bad checksum → invalid; `8.90E+12` → invalid; 12-digit UPC padded; strings with spaces/hyphens |
| text | case/punct/fluff removal, unicode folding, idempotency (`clean(clean(x)) == clean(x)`) |
| brand | alias → canonical, typo fix, title-prefix extraction, unknown stays None |
| category | synonyms → canonical leaf, unknown → "Uncategorised" |
| price | `₹1,299`, `Rs.1299/-`, `1299.00`, garbage → NaN |
| scoring | identical → ≥0.97; same GTIN floor; GTIN conflict veto; qty conflict veto; variant cap; missing-evidence exclusion; symmetry `s(a,b)==s(b,a)` |
| blocking | every pair in GTIN block present; reduction ratio computed; no self-pairs; deterministic |
| grouping | components correct; chain case split (A≈B, B≈C, A≉C); max size respected |
| store/merge | approve → canonical references all listing_ids; reject; split; undo restores; audit log entries; originals untouched (hash check) |
| impact | hand-computed fixture: known sales split → exact consolidated numbers; rank shifts correct |
| search | typo query finds product; filters work; ranks exact above fuzzy |

Also: property-style tests (hypothesis optional) for units & text idempotency; a golden-file test of the full pipeline on `listings_small.csv` (stable output hash with fixed seed).

## 2. Evaluation on synthetic ground truth (`evaluate.py` → `reports/evaluation.md` + app page)
- **Pairwise** precision, recall, F1 for candidate groups (all pairs inside predicted groups vs true duplicate pairs).
- **Hard-negative precision** and **false-merge count** on the hard-negative subset (headline metric).
- **Blocking:** reduction ratio, pair completeness, #pairs compared, stage runtimes.
- **Band calibration:** precision per band (High should be ≥ 0.98, Medium ~0.9, Low lower) — proves confidence means something.
- **Threshold sweep:** PR curve + F1 vs threshold; mark the chosen operating point.
- **Ablation:** drop each rule in turn → ΔF1 table (shows which rules matter and justifies weights).
- **Search:** precision@1/@5 on ≥ 40 labelled queries (incl. typos).
- **Scalability:** runtime for 1k / 2.5k / 5k / 10k listings (chart) showing near-linear growth thanks to blocking, vs projected brute force.
- **Human-in-the-loop simulation:** simulate an analyst using ground truth to approve/reject High+Medium groups; report final catalogue reduction and residual error.
- Report **error analysis**: 10 real false positives/negatives with explanation of why and what rule would fix it (viva gold).

## 3. Results artefacts
`reports/evaluation.md` (tables with actual numbers), `reports/figures/*.png`, `reports/test_report.md` (pytest + coverage summary),
`docs/screenshots/*.png` (every page). Never fabricate numbers — they must come from a run (`python -m catalogiq.evaluate`).

## 4. Colab notebook (`notebooks/CatalogIQ_Colab.ipynb`)
Sections: setup (clone/upload + `pip install -e .`) → generate data → profile → standardize (before/after) → blocking stats → scoring demo on 3 pairs
(with rule breakdown) → grouping → simulate approvals → impact charts → search demo → evaluation tables. Runs top-to-bottom with *Run all*, < 3 minutes, no external APIs. Matches the style used in the course so it can be submitted as the lab artefact.
