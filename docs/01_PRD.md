# 01 — Product Requirements (PRD)

## 1. Problem (as given)
A marketplace has product listings from multiple sellers with inconsistent names, units, categories and
identifiers. Duplicate products fragment sales reporting. Build a catalogue-cleaning system that
identifies likely duplicates **for human confirmation**.

Required functionality: (1) standardize attributes, (2) generate candidate duplicate groups using
transparent rules, (3) preserve original listing references, (4) report the impact of merging approved
duplicates. Title also says **Search** → we add a search over the cleaned catalogue.
> Note: the "Expected outcome" text in the brief repeats the functionality text verbatim, so the
> expected outcome = a working system that does those four things, demonstrated with measurable results.

## 2. Our interpretation & objectives (this is the "Understanding" 4 marks — show it in the app + report)
| # | Objective | Success metric |
|---|---|---|
| O1 | Normalize messy attributes (name, brand, units/quantity, category, identifier, price) | ≥ 95% of synthetic noise variants map to the correct standard value |
| O2 | Propose duplicate groups with transparent rules | Pairwise F1 ≥ 0.90 on seeded ground truth; precision ≥ 0.95 on hard negatives |
| O3 | Be efficient (no O(n²) brute force) | Blocking reduction ratio ≥ 99% of pairs removed, pair completeness ≥ 97% |
| O4 | Keep full traceability | 100% of canonical products list every source listing_id, seller, raw values |
| O5 | Quantify merge impact | Report listings before/after, duplicate rate, sales consolidation, rank shifts |
| O6 | Keep a human in control | Approve / reject / split / pick canonical / undo, with audit log |
| O7 | Make cleaned catalogue findable | Typo-tolerant search returning canonical products + their source listings |

**Assumptions:** listings are CSV rows; one listing = one seller's offer; GTIN/EAN may be missing or
corrupted; price in INR; no images. **Out of scope:** image matching, deep-learning embeddings (mention as future work), live marketplace integration.

## 3. Personas
- **Catalogue Analyst (primary):** reviews proposed groups quickly, needs evidence and speed.
- **Category Manager:** wants impact numbers (how many products, how much sales fragmentation).
- **Examiner/Viva panel:** must see the logic, the metrics and the proof it works.

## 4. Functional requirements
- FR1 Ingest CSV upload **or** one-click generate demo dataset (seeded). Data profile: rows, sellers, null rates, issues found.
- FR2 Standardize: text cleaning, brand extraction, unit & pack-size parsing (500g/0.5kg/500 GM/½ kg, 6x200ml, pack of 6), category mapping to canonical taxonomy, GTIN cleaning + checksum validation, price parsing. Show **before → after** per field with change counts.
- FR3 Candidate generation via **blocking** (multiple blockers) → pairwise scoring using weighted transparent rules + veto rules → grouping.
- FR4 Each group shows: confidence band, member listings, per-pair rule breakdown, reasons for and against, conflicting attributes highlighted.
- FR5 Review workbench: approve, reject, remove member (split), choose canonical/golden record, bulk-approve high-confidence, undo, notes. Decisions persisted (SQLite) + audit log.
- FR6 Merge = create canonical product with survivorship rules; originals preserved, referenced via `canonical_id → [listing_id]`. Export mapping CSV.
- FR7 Impact report (live, recomputed on every approval): listings → products, duplicate rate, % catalogue reduction, sales/revenue consolidation, top-N rank shifts, per-seller & per-category breakdown. Export CSV + HTML report.
- FR8 Search: typo-tolerant, filters (category, brand, seller, price), results grouped by canonical product, expandable to source listings, shows "why this matched".
- FR9 Rules Lab: adjust weights/thresholds with sliders, see precision/recall/F1 and group counts update live; threshold sweep PR curve; ablation of each rule.
- FR10 Demo/Guided tour mode for the viva (stepper that walks through the pipeline in 5 minutes).

## 5. Non-functional
Handles 10k listings in < 30 s end-to-end on a laptop; deterministic; modular; every module tested;
UI responsive down to 1280px; accessible contrast (WCAG AA).

## 6. Rubric traceability (keep updated in the report)
| Rubric item | Where it is evidenced |
|---|---|
| Understanding (4) | Home page "Problem → Approach" panel, objectives O1–O7, report §1–2 |
| Implementation (10) | FR1–FR10 working; Colab notebook; screenshots; demo |
| Technical knowledge (5) | Architecture doc, complexity analysis, algorithm justification page in app ("How it works") |
| Testing/results/docs (3) | `tests/`, `reports/evaluation.md`, README, final report |
| Presentation/viva (3) | Guided demo mode, `docs/07_VIVA_AND_REPORT.md` |
