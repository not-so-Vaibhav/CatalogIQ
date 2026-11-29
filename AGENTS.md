# AGENTS.md — Rules for every agent working on CatalogIQ

You are building **CatalogIQ**, a Product Catalogue Deduplication & Search system, for a university
final mini project (DEVL). It is graded out of 25 marks. Every decision you make must serve the rubric:

| Marks | Criterion | What earns it |
|---|---|---|
| 4 | Understanding of problem & objectives | Visible, correct reading of the problem; clear objectives + metrics in the UI and docs |
| 10 | Implementation & functionality | All 4 required functions work end to end + human-confirmation workflow + search |
| 5 | Technical knowledge & application | Justified algorithm choices (blocking, fuzzy matching, TF-IDF, clustering), complexity awareness |
| 3 | Testing, results & documentation | pytest suite, precision/recall/F1 vs ground truth, README + report with real numbers |
| 3 | Presentation & viva | Polished UI, guided demo mode, every number explainable |

## Read first (in this order)
1. `docs/01_PRD.md` 2. `docs/02_ARCHITECTURE.md` 3. `docs/03_DESIGN_SYSTEM.md`
4. `docs/04_DATA_SPEC.md` 5. `docs/05_TEST_AND_EVAL_PLAN.md` 6. `docs/06_BUILD_PLAN.md`

## Non-negotiable rules
- **Language/stack:** Python 3.11+. Core engine = pure Python package `src/catalogiq` (pandas, numpy,
  rapidfuzz, scikit-learn, scipy, networkx optional). UI = Streamlit multipage app in `app/`.
  The same engine must also run in **Google Colab** via `notebooks/CatalogIQ_Colab.ipynb`.
- **Transparent, rule-based matching.** No black-box ML for the match decision. Every candidate pair must
  carry a per-rule score breakdown and human-readable reasons. All weights/thresholds live in
  `config/rules.yaml` — never hard-code them in logic.
- **Never destroy data.** Original listings are immutable. Merging creates a canonical product that
  *references* original `listing_id`s. Everything is reversible (undo/unmerge) and audit-logged.
- **Humans decide.** The system only *proposes* groups. Nothing merges without an explicit approval.
- **Hard negatives matter more than recall.** Same brand + different size/colour/model must NOT be
  grouped. Precision on these is a headline metric.
- **Deterministic:** seed everything (default 42). Same input → same output.
- **Every number shown in the UI must be computed from data**, never hard-coded or faked.
- **Quality bar:** type hints, docstrings on public functions, small pure functions, no dead code,
  `ruff`-clean. Each module has unit tests. Keep functions explainable — the author must defend this in a viva.
- **UI bar:** follow `docs/03_DESIGN_SYSTEM.md` exactly. No default-looking Streamlit. Every page needs
  loading, empty, and error states.
- **Verification:** after every phase run `pytest -q`, launch the app, and use the browser tool to
  screenshot each page into `docs/screenshots/`. Fix visual defects before moving on.
- **Process:** produce an Implementation Plan artifact first and wait for approval. Work phase by phase
  (`docs/06_BUILD_PLAN.md`). At the end of each phase, summarise what was done, test results, and open issues.
- **Do not** add features outside the docs without asking. **Do not** claim a metric you have not measured.
