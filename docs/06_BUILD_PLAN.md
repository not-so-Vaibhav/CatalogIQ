# 06 — Build Plan (phase gates)

Work strictly in order. At the end of each phase: run tests, run the app, screenshot via browser tool, post a short summary, then continue (or wait if a gate says STOP).

**Phase 0 — Plan (STOP for approval).** Read all docs. Output an Implementation Plan artifact: file tree, risks, any doc ambiguity, and your decisions. Do not write code yet.

**Phase 1 — Scaffold & data.** Repo skeleton, `requirements.txt`, `pyproject.toml`, `config/*.yaml`, `config.py`, synthetic generator + ground truth + sample file, `ingest.py` with profile. Tests for generator determinism. *Gate:* `listings.csv` + `ground_truth.csv` produced; profile prints.

**Phase 2 — Standardization.** `standardize/*` + pipeline + tests (all cases in test plan). Before/after report function. *Gate:* ≥ 95% unit-parse accuracy vs generator's known true qty; GTIN validation correct.

**Phase 3 — Blocking, scoring, grouping.** `blocking.py`, `scoring.py`, `grouping.py` + tests. *Gate:* run evaluate: pairwise F1 ≥ 0.85 initially; hard-negative false merges reported. Tune rules (via YAML only) toward targets in PRD.

**Phase 4 — Store, merge, impact, search, evaluate.** `store.py`, `merge.py`, `impact.py`, `search.py`, `evaluate.py`, `reports/evaluation.md`. *Gate:* all unit tests green, coverage ≥ 85%, evaluation report generated with real numbers.

**Phase 5 — UI foundation.** Theme, components, sidebar stepper, Home, Data, Standardize pages. Screenshots. *STOP for user review of look & feel.*

**Phase 6 — UI core.** Groups, Review workbench, Impact, Search pages. Wire to store (decisions persist across reruns). Screenshots. *Gate:* complete a full flow: generate → standardize → review a group → approve → impact updates → search shows the canonical.

**Phase 7 — Rules Lab, How it works, guided tour, polish.** Rules Lab live metrics, PR curve, ablation; How-it-works page; guided tour; polish checklist from design doc; accessibility pass; performance pass (10k stress run).

**Phase 8 — Colab notebook + docs.** Build notebook, README (setup, screenshots, architecture diagram, results table), `docs/07_VIVA_AND_REPORT.md` filled with real numbers, final report draft in `reports/final_report.md`, `reports/test_report.md`. Final full-run: fresh venv → install → tests → app launches.

**Stretch (only if everything above is green):** dark mode; FastAPI endpoints for the engine; CSV column-mapping wizard polish; PDF export of impact report; embedding-based sim as an *optional comparison* in the Rules Lab (clearly labelled non-transparent).

## Definition of Done
All FR1–FR10 work · tests green · evaluation report with real numbers · app has no default-Streamlit look · Colab notebook runs top to bottom · README lets a stranger run it in 5 minutes · every metric on screen is computed.
