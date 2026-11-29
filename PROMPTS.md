# Antigravity prompts — copy/paste in order

## Setup (once)
1. Create an empty folder `catalogiq`, unzip this kit into it (so `AGENTS.md`, `docs/`, `config/` are at the root).
2. Open the folder in Antigravity as the workspace. Use **Planning** mode (not Fast) and the strongest model available to you.
3. Open the Agent Manager / chat and paste **PROMPT 0**. Review the Implementation Plan artifact it produces, then approve with PROMPT 1.
4. Between phases, read the summary, open the app yourself, and only then paste the next prompt. Don't let it run all phases unattended.

---
## PROMPT 0 — Kickoff + plan (STOP)
```
You are the lead engineer building "CatalogIQ", my final mini-project for a university course (DEVL).
It is graded out of 25: Understanding 4, Implementation 10, Technical knowledge 5,
Testing/results/documentation 3, Presentation/viva 3. I want the best project in my class, with
best-in-class UI/UX, and everything must be genuinely working and measurable.

Problem (verbatim): "Product Catalogue Deduplication and Search. A marketplace has product listings from
multiple sellers with inconsistent names, units, categories and identifiers. Duplicate products fragment
sales reporting. Build a catalogue-cleaning system that identifies likely duplicates for human
confirmation. Required: standardize attributes, generate candidate duplicate groups using transparent
rules, preserve original listing references and report the impact of merging approved duplicates."

First read, completely and in this order: AGENTS.md, docs/01_PRD.md, docs/02_ARCHITECTURE.md,
docs/03_DESIGN_SYSTEM.md, docs/04_DATA_SPEC.md, docs/05_TEST_AND_EVAL_PLAN.md, docs/06_BUILD_PLAN.md,
config/rules.yaml. These are the source of truth.

Do NOT write code yet. Produce an Implementation Plan artifact containing: the final file tree,
how you will satisfy each rubric row, the key technical risks and mitigations (especially matching
quality on hard negatives, Streamlit UI polish, and performance), and any ambiguities or conflicts you
found in the docs with your proposed resolution. Then STOP and wait for my approval.
```

## PROMPT 1 — Phases 1–2 (data + standardization)
```
Plan approved. Execute Phase 1 and Phase 2 from docs/06_BUILD_PLAN.md exactly.
Follow AGENTS.md rules. Build the synthetic data generator per docs/04_DATA_SPEC.md (with ground
truth, hard negatives, noise types, seed 42), ingestion/profile, and the full standardization package with
unit tests for every case in docs/05_TEST_AND_EVAL_PLAN.md. Keep all tunables in config/*.yaml.
When done: run pytest, print a data profile and a before/after sample for each attribute, report the unit-parse
accuracy against the generator's known truth, and summarise. Then STOP.
```

## PROMPT 2 — Phase 3 (matching engine)
```
Execute Phase 3: blocking.py, scoring.py, grouping.py with tests, exactly as in docs/02_ARCHITECTURE.md
(multiple blockers, weighted transparent rules with missing-evidence exclusion, veto/cap overrides, bands,
chain-guard splitting). Every PairScore must expose rule_scores, reasons_for, reasons_against, veto_reason.
Then write a first version of evaluate.py and run it: report pairwise precision/recall/F1, hard-negative false merges,
blocking reduction ratio and pair completeness. Tune ONLY via config/rules.yaml (and fix real bugs) until
F1 >= 0.90 and hard-negative precision >= 0.95, or tell me honestly what is blocking you and show 10 error
examples. Do not tune by peeking at ground truth inside the matching logic. Then STOP.
```

## PROMPT 3 — Phase 4 (store, merge, impact, search, evaluation)
```
Execute Phase 4: store.py (SQLite decisions + audit log + undo), merge.py (survivorship + provenance, originals
immutable with a hash test), impact.py (before/after, sales consolidation, rank shifts, per-seller/category), search.py
(hybrid TF-IDF + rapidfuzz, filters, typo-tolerance) and the full evaluate.py per docs/05_TEST_AND_EVAL_PLAN.md
(band calibration, threshold sweep, ablation, search P@k, scalability 1k–10k, human-in-the-loop simulation, error analysis).
Generate reports/evaluation.md and figures from real runs. Ensure pytest passes with >= 85% coverage on src/.
Summarise results in a table. Then STOP.
```

## PROMPT 4 — Phase 5 (UI foundation) — STOP for my review
```
Execute Phase 5. Read docs/03_DESIGN_SYSTEM.md again in full. Build app/ui/theme.py (global CSS, fonts, tokens,
hide Streamlit chrome), app/ui/components.py (all components listed), .streamlit/config.toml, the custom sidebar
stepper with live progress, and the Home, Data and Standardize pages. It must NOT look like default Streamlit.
Launch the app, use the browser tool to screenshot every page at 1440x900 and 1280x720 into docs/screenshots/, then critique
your own UI against the Polish checklist and fix everything you find. Then STOP so I can review.
```

## PROMPT 5 — Phase 6 (core UI)
```
Execute Phase 6: Groups, Review workbench, Impact and Search pages, wired to the engine and store so decisions
persist and every number is live. The Review workbench is the hero: side-by-side listing cards with diff highlighting,
rule_bar breakdown, reasons for/against, veto banner, editable golden-record preview with provenance, approve/reject/
remove-member/choose-canonical/skip/undo, bulk-approve High with an impact-preview confirmation dialog.
Then use the browser tool to run this full flow and record screenshots: generate data -> standardize -> open Groups
-> review a hard-negative-adjacent group -> approve a High group -> see Impact update -> find the canonical product in Search.
Fix every defect found. Summarise, then STOP.
```

## PROMPT 6 — Phase 7 (Rules Lab, How it works, tour, polish)
```
Execute Phase 7: Rules Lab (sliders for weights/thresholds with normalisation, live P/R/F1, PR curve with operating point,
ablation chart, hard-negative table, reset), How-it-works page, the 5-minute guided tour mode, then the full polish +
accessibility pass and a 10k-listing performance pass (log stage timings; optimise any stage > 10 s). Re-screenshot
all pages. Summarise remaining visual or functional issues honestly.
```

## PROMPT 7 — Phase 8 (Colab notebook + documentation)
```
Execute Phase 8. (1) Build notebooks/CatalogIQ_Colab.ipynb exactly per docs/05 section 4 — it must run top to bottom in
a fresh Google Colab runtime (setup cell installs the package from an uploaded zip or a git clone; no external APIs); execute it
locally to verify. (2) Write the real README.md (setup, run app/tests/notebook, screenshots, architecture diagram, results table).
(3) Fill reports/final_report.md using docs/07_VIVA_AND_REPORT.md outline with ONLY real measured numbers, plus reports/test_report.md.
(4) Create docs/VIVA_CHEATSHEET.md: 1-page explanation of each module + the 15 hardest questions with answers grounded in the actual code.
(5) Do a fresh-venv verification: install, pytest, launch app. Report anything that fails.
```

## PROMPT 8 — Independent audit (use a fresh conversation / different model if possible)
```
Act as a strict examiner for this project using the rubric in AGENTS.md. Read the repo, run the tests, run the app and
the notebook. Score each rubric row out of its marks with evidence, list the 10 weakest points, any fabricated or
unverifiable numbers, any UI defects, and the exact fixes that would raise the score. Do not be polite.
```
