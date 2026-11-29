# 03 — UI/UX Design System ("CatalogIQ")

**Product feel:** a calm, precise analyst tool — think Linear / Stripe Dashboard, not a classroom demo.
**Principle:** *evidence first, one clear action per screen, never make the user hunt for "why".*
Streamlit is the framework, but the result must NOT look like default Streamlit: hide the default
header/footer/menu, inject one global stylesheet from `app/ui/theme.py`, build custom HTML components
via `st.markdown(unsafe_allow_html=True)` and `st.html`, use `st.dialog`, `st.fragment`, `st.tabs`,
`st.data_editor` where they help.

## 1. Tokens
```
--bg:#F7F8FB  --surface:#FFFFFF  --border:#E6E8F0  --text:#0F172A  --muted:#64748B
--brand:#4F46E5 (indigo)  --brand-weak:#EEF2FF  --accent:#14B8A6 (teal)
--ok:#16A34A/#DCFCE7  --warn:#D97706/#FEF3C7  --bad:#DC2626/#FEE2E2  --info:#2563EB/#DBEAFE
radius: 12px cards, 8px inputs, 999px chips   shadow: 0 1px 2px rgba(16,24,40,.06), 0 4px 16px rgba(16,24,40,.04)
font: Inter (Google Fonts) ; mono: JetBrains Mono for IDs/GTIN/scores
scale: 12/13/14/16/20/28/36 ; spacing: 4-8-12-16-24-32 ; page max-width 1280
```
Dark mode: optional stretch (define the tokens, skip if time is short). Contrast ≥ WCAG AA.
Never rely on colour alone — pair with icon/text (✓ ! ✕).

## 2. Layout
Left sidebar (custom): logo wordmark, **stepper nav** reflecting the pipeline
(1 Data → 2 Standardize → 3 Groups → 4 Review → 5 Impact; plus Search, Rules Lab, How it works),
a live **progress tracker** (e.g. "128 / 342 groups reviewed") and the dataset name.
Top of every page: page title, one-line purpose, and primary action button on the right.
Use `st.set_page_config(layout="wide")`.

## 3. Components (build once in `ui/components.py`)
- `kpi_card(label, value, delta, help)` – big number, tiny trend/delta, tooltip.
- `confidence_chip(score)` – High/Medium/Low with colour + percentage.
- `rule_bar(rule_scores)` – horizontal stacked contribution bars per rule with weights (the transparency hero).
- `listing_card(listing, highlight_diff)` – seller badge, title, brand, qty, price, GTIN (mono), sales; differing fields highlighted amber, matching fields green tick.
- `diff_text(a, b)` – token-level highlighting of title differences.
- `reason_list(for, against, veto)` – ✓ green reasons, ✕ red reasons, 🚫 veto banner.
- `empty_state(icon, title, cta)`, `skeleton()` loaders, `toast` confirmations, `stage_timeline` for pipeline timings.
- `before_after_table(df)` – side-by-side raw vs standardized, changed cells tinted.

## 4. Pages (acceptance criteria are testable)
**Home / Overview** – hero: "Clean catalogues. Confirmed by humans." Problem → Approach → Outcome in 3 cards (the *understanding* marks). Buttons: **Generate demo data** (primary), **Upload CSV**, **Start guided tour**. After load: KPI row (listings, sellers, categories, est. duplicate rate), pipeline status timeline.
**1 Data** – profile: null-rate bars, seller distribution, issue counters (bad GTINs, unit variants, category variants), sample table with search.
**2 Standardize** – tabs per attribute (Name, Brand, Units, Category, GTIN, Price) each with before→after table, changes count, coverage %, and 3 "worst examples". Download standardized CSV.
**3 Groups** – filterable list (band, size, seller count, category) as cards or dense table toggle; sort by confidence/size/potential impact; KPI strip (groups by band, listings in groups); click → Review.
**4 Review workbench (the star)** – split view: left queue (virtualised list, progress, filters), right detail:
 member `listing_card`s side by side with diff highlighting; pair-level `rule_bar` + reasons; suggested canonical (editable preview of golden record with provenance);
 actions: **Approve merge** (primary), **Reject**, **Remove listing from group**, **Choose canonical**, **Skip**, **Undo** (always visible), note field. Bulk bar: "Approve all High (n)" with confirmation dialog showing impact preview.
 Keyboard hints in UI (A/R/S) — implement via a small `streamlit-shortcuts` or JS component if reliable; otherwise omit the hint (never show a shortcut that doesn't work).
**5 Impact** – KPI row (listings before→after, products removed, duplicate rate, sales consolidated), before/after bar, **rank-shift bump chart** of top-10 products, per-seller & per-category charts, "Projected if all High approved" toggle, export (CSV mapping + HTML report) buttons.
**6 Search** – big search bar, instant results, filters in a side drawer, product cards with a "N listings merged" badge, expandable source listings, "why matched" popover.
**7 Rules Lab** – sliders for weights & thresholds (normalised), live P/R/F1 + group count, PR curve with chosen operating point, ablation bar chart, hard-negative confusion table, "Reset to defaults".
**8 How it works** – animated-free, clean diagram of the pipeline, each stage: purpose, algorithm, complexity, example. Built for the viva.

## 5. Charts
Plotly, shared template: transparent bg, Inter font, brand palette, no chart junk, direct labels, hover tooltips, consistent number formats (₹ with Indian grouping, % with 1 decimal).

## 6. Microcopy & states
Plain, specific, active voice ("Approve merge of 4 listings" not "Submit"). Every long step has a progress bar and
stage text. Errors explain cause + fix. Empty states have a next action. Confirmation dialogs only for destructive/bulk actions.

## 7. Guided tour (viva mode)
A stepper (st.session_state) that auto-loads demo data and walks: problem → messy data → standardize → candidates → one
tricky hard-negative (show it NOT merging) → approve a group → impact numbers → search. ≤ 5 minutes, each step has a talking-point caption.

## 8. Polish checklist (agent must tick each before finishing a phase)
- [ ] No default Streamlit chrome visible  - [ ] consistent spacing/typography  - [ ] all states handled
- [ ] numbers formatted & aligned  - [ ] hover/focus styles  - [ ] no layout shift on rerun  - [ ] screenshots saved
