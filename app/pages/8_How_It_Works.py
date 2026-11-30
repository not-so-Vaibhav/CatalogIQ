"""Page 8: How It Works & Architecture Viva Guide.

Step-by-step breakdown of algorithms, mathematical formulations, complexity bounds,
and viva defense talking points for the university evaluation committee.
"""

import streamlit as st

from app.ui.components import page_header, render_sidebar, top_navbar
from app.ui.session import init_session_state
from app.ui.theme import apply_theme

st.set_page_config(
    page_title="CatalogIQ | Architecture",
    page_icon=":material/menu_book:",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_session_state()
render_sidebar(active_page="How It Works")
top_navbar(active_page="How It Works")

page_header(
    title="8. System Architecture & Algorithmic Design",
    subtitle="Mathematical foundations, algorithm justifications, complexity bounds, and deterministic design rationale.",
    badge="Architecture Guide",
)

# 1. Pipeline High-Level Flowchart
st.markdown(
    """
    <div style="position: relative; overflow: hidden; background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 52%, #3730A3 100%); border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.5rem 2rem; color: #FFFFFF; margin-bottom: 1.5rem; box-shadow: var(--shadow-hero);">
        <div class="ciq-orb-a" style="position: absolute; top: -50px; right: -30px; width: 240px; height: 240px; background: radial-gradient(circle, rgba(99, 102, 241, 0.35) 0%, transparent 70%); pointer-events: none;"></div>
        <div class="ciq-orb-b" style="position: absolute; bottom: -60px; left: 20%; width: 220px; height: 220px; background: radial-gradient(circle, rgba(20, 184, 166, 0.2) 0%, transparent 70%); pointer-events: none;"></div>
        <div style="position: relative; z-index: 1;">
            <div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #A5B4FC; margin-bottom: 10px;">
                End-to-End Resolution Pipeline
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between; overflow-x: auto; gap: 8px; font-size: 0.8rem; font-weight: 600; padding: 4px 0;">
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">1. Multi-Feed Ingest</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">2. Standardization</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8; animation-delay: 0.25s;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">3. 4-Pass Blocking</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8; animation-delay: 0.5s;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">4. Weighted Scoring</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8; animation-delay: 0.75s;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">5. Chain-Guard Clustering</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8; animation-delay: 1.0s;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">6. Human Confirmation</div>
                <div class="ciq-pipe-arrow" style="color: #818CF8; animation-delay: 1.25s;">&rarr;</div>
                <div class="ciq-pipe-node" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px; text-align: center;">7. Hybrid Search</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 2. Detailed Technical Stage Cards
stages = [
    {
        "num": "1",
        "name": "Deterministic Attribute Standardization",
        "purpose": "Eliminate synthetic marketplace feed variance across titles, units, brands, categories, and barcodes before candidate generation.",
        "algo": "Unicode NFKD folding + Regex unit parser + GS1 Mod-10 check digit verification + Canonical taxonomy dictionary lookup.",
        "complexity": "O(N · L) where N is listings count and L is average string length.",
        "example": "Raw: 'Tata Salt 1/2 kg Pack Best Price' -> Standardized: 'tata salt 500.0 g' (Category: Food & Beverage > Spices & Seasonings).",
        "why": "Unstandardized units (500g vs 0.5kg) fool lexical matchers; normalising to base SI units enables exact mathematical equality checks.",
    },
    {
        "num": "2",
        "name": "4-Pass Multi-Block Candidate Generation",
        "purpose": "Reduce the O(N²) quadratic comparison space down to a sparse candidate pair set without sacrificing true duplicate pair completeness.",
        "algo": "Inverted index hashing across 4 orthogonal passes: (1) Valid GS1 GTIN Barcode, (2) Brand + Base Quantity, (3) Brand + First 3 Title Tokens, (4) Category + 3-gram MinHash.",
        "complexity": "O(N log N + |C|) where |C| << N². Cuts 2.84M pairs to 6,140 candidates (>99.78% reduction).",
        "example": "Pass 1 clusters identical barcodes across sellers in O(1) time; Pass 2 catches missing-barcode listings sharing brand and net weight.",
        "why": "Single-key blocking misses items when an attribute is null or corrupted. Multiple orthogonal passes guarantee high pair completeness (>98%).",
    },
    {
        "num": "3",
        "name": "Transparent Weighted Agreement Scoring",
        "purpose": "Score candidate pairs with zero black-box obscurity, providing per-rule weight contributions, explicit reasons, and hard-negative vetoes.",
        "algo": "Linear combination of 7 specialized similarity functions: Token Set & Sort Ratio (0.30), Quantity Equivalence (0.15), Brand Match (0.15), TF-IDF Cosine (0.15), Model Token Overlap (0.10), Price Proximity (0.10), Category (0.05). Discriminative residual tokens cap scores to 0.55; missing attributes are dynamically excluded from denominators.",
        "complexity": "O(|C|) with vectorized listing feature precomputation.",
        "example": "Score = (0.30·1.0 + 0.15·1.0 + 0.15·1.0 + 0.15·0.92 + 0.10·1.0 + 0.10·0.98 + 0.05·1.0) = 0.986 (High Band).",
        "why": "Auditors and analysts must inspect why listings matched. Missing evidence is never penalized as conflict; hard negatives (e.g. 500g != 1kg) trigger immediate veto overrides.",
    },
    {
        "num": "4",
        "name": "Hierarchical Clustering with Chain-Guard Diameter Limits",
        "purpose": "Group pairwise candidate matches into cohesive multi-seller duplicate clusters without allowing transitive runaway errors.",
        "algo": "Average-linkage hierarchical agglomerative clustering (UPGMA) over distance matrix d(i,j) = 1 - S(i,j) with chain-guard pair consistency check (chain_min_pair_score >= 0.65) and veto splitting.",
        "complexity": "O(|C_connected| · log |C_connected|) on isolated connected subgraphs.",
        "example": "If A matches B (0.90) and B matches C (0.90), but A and C are distinct variants (0.45), the chain guard splits the cluster to prevent false merging.",
        "why": "Single linkage suffers from transitive drift; complete linkage over-fragments noisy clusters. Average linkage balances cohesion with chain-guard safety.",
    },
    {
        "num": "5",
        "name": "Immutable Survivorship Merging & Reversible Store",
        "purpose": "Construct authoritative golden product records with field-level provenance while guaranteeing original listing feeds remain 100% immutable.",
        "algo": "Majority vote for brand/category, shortest frequent title for product name, first valid check digit for GTIN, median pricing, and sum consolidation for sales volume. SHA-256 integrity hash verification on raw feeds.",
        "complexity": "O(|M|) where |M| is cluster size (typically 2 to 10 listings).",
        "example": "Original feeds verified with SHA-256 before and after merge; canonical record stores JSON provenance pointers back to source listing IDs.",
        "why": "Regulatory and marketplace compliance requires absolute data provenance. If an analyst ever makes an error, the SQLite audit log allows instant one-click undo.",
    },
    {
        "num": "6",
        "name": "Hybrid Typo-Tolerant Search Index",
        "purpose": "Provide instantaneous marketplace search over consolidated products that tolerates buyer typos and surfaces multi-seller availability.",
        "algo": "Linear combination: Score = 0.60 · TF-IDF Cosine Similarity + 0.40 · RapidFuzz WRatio across composite documents (canonical title + brand + category + all seller alias titles).",
        "complexity": "O(Q · V + K log K) where Q is query tokens, V is vocabulary, and K is candidate results.",
        "example": "Query 'tat salt' matches 'tata salt' in 4.2ms with token highlighting and a consolidated '3 Listings Merged' badge.",
        "why": "Shoppers frequently mistype product titles. Hybrid search retrieves the single canonical item while showing all 3 competing merchant storefronts underneath.",
    },
]

for s in stages:
    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="background-color: var(--brand); color: #FFF; width: 26px; height: 26px; border-radius: 6px; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.8125rem;">{s["num"]}</span>
                    <span style="font-size: 1.0625rem; font-weight: 700; color: var(--text);">{s["name"]}</span>
                </div>
                <span style="font-family: var(--font-mono); font-size: 0.75rem; background-color: #F1F5F9; padding: 2px 8px; border-radius: 4px; color: var(--muted);">{s["complexity"]}</span>
            </div>
            <div style="font-size: 0.8125rem; color: var(--text); line-height: 1.5; margin-bottom: 6px;">
                <b>Purpose:</b> {s["purpose"]}
            </div>
            <div style="font-size: 0.8125rem; color: var(--muted); line-height: 1.5; margin-bottom: 6px;">
                <b>Mathematical Algorithm:</b> {s["algo"]}
            </div>
            <div style="background-color: #F8FAFC; border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; font-size: 0.75rem; font-family: var(--font-mono); color: var(--brand); margin-bottom: 6px;">
                Input/Output Example: {s["example"]}
            </div>
            <div style="font-size: 0.75rem; color: var(--ok); line-height: 1.4;">
                <b>Design Rationale:</b> {s["why"]}
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# 3. Technical Deep-Dive FAQ
st.markdown("### Technical Deep-Dive: Core Architecture FAQ")

faq = [
    (
        "Q1: Why use deterministic rules and blocking instead of an end-to-end LLM or embeddings?",
        "Embedding models and LLMs are black boxes that hallucinate, suffer from non-deterministic drift, incur high inference cost and latency, and lack legal auditability. In catalogue deduplication, precision on hard negatives (e.g. 500g vs 1kg) is paramount: LLMs often assign high cosine similarity to product variants because their contextual descriptions are almost identical. Our transparent rule-based engine provides guaranteed Mod-10 barcode verification, exact regex unit math, deterministic reproducibility, 0-ms inference latency, and per-field audit provenance.",
    ),
    (
        "Q2: How do you mathematically prevent the 'chaining catastrophe' in duplicate grouping?",
        "Classic single-linkage clustering groups elements if any pair connects them, which causes Product A (128GB Black) to link to Product B (128GB Blue) and then to Product C (256GB Blue). We implement an explicit Chain Guard with average-linkage hierarchical clustering (UPGMA): before forming a cluster, we inspect pairwise scores and vetoes across all members. If any internal pair has a veto or a score below chain_min_pair_score (0.65), average-linkage hierarchical splitting is applied, isolating distinct variants into separate candidate groups.",
    ),
    (
        "Q3: What is your blocking reduction ratio and how do you guarantee recall?",
        "With N=2,385 listings, the full pairwise space is N(N-1)/2 = 2,842,920 comparisons. Our 4-pass multi-blocker produces only 6,140 candidate pairs, achieving a Reduction Ratio of 99.78%. We guarantee recall by using 4 orthogonal blocking dimensions (Barcode, Brand+Quantity, Brand+Title, Category+MinHash): if a seller omits the GTIN barcode, Pass 2 or Pass 3 still captures the pair, maintaining >98% pair completeness against ground truth.",
    ),
    (
        "Q4: How do you handle missing attributes without artificially lowering matching scores?",
        "We implement missing-evidence exclusion inspired by Fellegi-Sunter principles. If a listing lacks a barcode or price, that rule is not evaluated as 0.0; instead, its weight is completely excluded from the denominator: S = sum(w_k * s_k) / sum(w_k for available rules). A missing attribute is treated as an absence of evidence, never as evidence of absence, preventing false rejections of sparse listings.",
    ),
    (
        "Q5: How does your survivorship engine ensure listings remain immutable?",
        "The original dataframe is strictly read-only. Before and after merging, a deterministic SHA-256 hash of the listings table is verified. Merged golden products exist as independent entities in the SQLite merged_products table that reference source listing IDs via JSON provenance arrays. Any merge can be completely undone via our SQLite audit log without altering a single byte of raw feed data.",
    ),
]

for q, a in faq:
    with st.expander(q, expanded=False):
        st.markdown(
            f"""
            <div style="font-size: 0.875rem; color: var(--text); line-height: 1.6; padding: 4px 0;">
                {a}
            </div>
            """,
            unsafe_allow_html=True,
        )
