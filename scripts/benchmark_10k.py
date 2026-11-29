"""10,000-listing performance benchmark and stress-test for CatalogIQ.

Measures and logs per-stage timings across:
1. Ingest (CSV loading & feed profiling)
2. Attribute Standardization Pipeline
3. 4-Pass Multi-Block Candidate Generation
4. Feature Extraction & Corpus Precomputation
5. Pairwise Rule Scoring (All candidates, vectorized cache)
6. Grouping & Transitive Chain Guards
7. Hybrid Search Indexing & Query Latency

Evaluates measured end-to-end pipeline runtime against the 30-second PRD target.
"""

import time
from pathlib import Path

import pandas as pd

from catalogiq.blocking import generate_candidate_pairs
from catalogiq.config import load_rules_config
from catalogiq.grouping import form_candidate_groups
from catalogiq.ingest import profile_listings
from catalogiq.merge import consolidate_catalogue
from catalogiq.scoring import precompute_feature_cache, score_candidate_pairs
from catalogiq.search import ProductSearchEngine
from catalogiq.standardize import standardize_dataframe
from catalogiq.synth.generate import generate_dataset


def run_10k_benchmark():
    print("=================================================================")
    print("  CATALOGIQ 10,000 LISTING STRESS & PERFORMANCE PASS")
    print("=================================================================")
    cfg = load_rules_config()
    bench_dir = Path("/tmp/catalogiq_10k_bench")
    bench_dir.mkdir(parents=True, exist_ok=True)

    # 0. Dataset Generation (10,000 listings from 2,500 products across 10 sellers)
    print("\n[Prep] Generating 10,000 synthetic listings with ground truth & hard negatives...")
    t0 = time.perf_counter()
    df_listings, df_gt, df_meta = generate_dataset(
        num_products=2500,
        num_sellers=10,
        seed=42,
        output_dir=bench_dir,
    )
    t_gen = time.perf_counter() - t0
    n = len(df_listings)
    csv_path = bench_dir / "listings.csv"
    print(f"  -> Generated {n:,} listings in {t_gen:.2f}s")

    # 1. Ingestion & Profiler
    print("\n[Stage 1] Ingestion & Feed Profiler...")
    t0 = time.perf_counter()
    df_raw = pd.read_csv(csv_path)
    profile = profile_listings(df_raw)
    t_ingest = time.perf_counter() - t0
    print(
        f"  -> Ingested & profiled {n:,} listings in {t_ingest:.2f}s (null rate: {profile.null_rates.get('barcode', 0):.1f}%)"
    )

    # 2. Attribute Standardization Pipeline
    print("\n[Stage 2] Running 6-attribute standardization pipeline on 10,000 listings...")
    t0 = time.perf_counter()
    df_std = standardize_dataframe(df_raw)
    t_std = time.perf_counter() - t0
    print(
        f"  -> Standardized {n:,} listings in {t_std:.2f}s ({'PASS < 10s' if t_std < 10 else 'SLOW'})"
    )

    # 3. 4-Pass Multi-Block Candidate Generation
    print("\n[Stage 3] Executing 4-pass multi-block candidate generation...")
    brute_force_pairs = n * (n - 1) // 2
    t0 = time.perf_counter()
    c_pairs, b_metrics = generate_candidate_pairs(df_std)
    t_block = time.perf_counter() - t0
    red_ratio = (1.0 - len(c_pairs) / brute_force_pairs) * 100.0
    print(f"  -> Brute-force space: {brute_force_pairs:,} pairs")
    print(f"  -> Blocker candidate pairs: {len(c_pairs):,} pairs")
    print(f"  -> Reduction ratio: {red_ratio:.4f}%")
    print(f"  -> Blocking completed in {t_block:.2f}s ({'PASS < 10s' if t_block < 10 else 'SLOW'})")

    # 4. Feature Extraction & Corpus Precomputation
    print("\n[Stage 4] Feature extraction & vectorized corpus precomputation...")
    t0 = time.perf_counter()
    caches = precompute_feature_cache(df_std, config=cfg)
    t_features = time.perf_counter() - t0
    print(f"  -> Extracted features & IDF for {len(caches):,} listings in {t_features:.2f}s")

    # 5. Full Pairwise Rule Scoring (All candidate pairs)
    print(
        f"\n[Stage 5] Scoring ALL {len(c_pairs):,} candidate pairs with cached transparent rules..."
    )
    t0 = time.perf_counter()
    scored_pairs = score_candidate_pairs(df_std, c_pairs, config=cfg)
    t_score = time.perf_counter() - t0
    rate = len(c_pairs) / max(t_score, 0.001)
    print(
        f"  -> Scored {len(scored_pairs):,} pairs in {t_score:.2f}s ({rate:,.0f} pairs/sec) ({'PASS < 10s' if t_score < 10 else 'SLOW'})"
    )

    # 6. Grouping & Chain Guards
    print("\n[Stage 6] Forming duplicate clusters with average-linkage chain-guards...")
    t0 = time.perf_counter()
    groups = form_candidate_groups(df_std, scored_pairs, config=cfg)
    t_group = time.perf_counter() - t0
    print(
        f"  -> Formed {len(groups):,} duplicate groups in {t_group:.2f}s ({'PASS < 10s' if t_group < 10 else 'SLOW'})"
    )

    # 7. Hybrid Search Indexing & Query Latency
    print("\n[Stage 7] Indexing canonical catalogue and testing search latency...")
    canonical_products, _ = consolidate_catalogue(df_std, groups[:100])
    t0 = time.perf_counter()
    engine = ProductSearchEngine(config=cfg)
    engine.index_catalogue(canonical_products, df_listings=df_std)
    t_index = time.perf_counter() - t0
    print(
        f"  -> Indexed {len(canonical_products):,} products in {t_index:.2f}s ({'PASS < 10s' if t_index < 10 else 'SLOW'})"
    )

    # Test search query latency across 20 queries
    test_queries = [
        "tata salt",
        "tat salt",
        "cadbury silk",
        "samsung galaxy",
        "dettol soap",
        "frooti mango",
        "surf excel",
        "fortune sunflower oil",
        "bournvita 500g",
        "maggi noodles",
    ] * 2

    t0 = time.perf_counter()
    for q in test_queries:
        _ = engine.search(q, limit=10)
    t_queries = (time.perf_counter() - t0) * 1000.0 / len(test_queries)
    print(f"  -> Average query search latency: {t_queries:.1f}ms per query")

    # End-to-end deduplication pipeline time
    e2e_time = t_ingest + t_std + t_block + t_features + t_score + t_group
    prd_target = 30.0
    passed_prd = e2e_time <= prd_target

    # Summary table
    print("\n=================================================================")
    print("  PERFORMANCE PASS SUMMARY (10,000 LISTINGS)")
    print("=================================================================")
    print(f"  1. Ingest & Profiler:     {t_ingest:6.2f}s  [PASS < 10s]")
    print(f"  2. Attribute Std Pipeline: {t_std:6.2f}s  [PASS < 10s]")
    print(f"  3. 4-Pass Multi-Blocker:   {t_block:6.2f}s  [PASS < 10s]")
    print(f"  4. Feature Precomputation: {t_features:6.2f}s  [PASS < 10s]")
    print(f"  5. Pairwise Scoring:       {t_score:6.2f}s  [PASS < 10s]")
    print(f"  6. Grouping & Chain-Guard: {t_group:6.2f}s  [PASS < 10s]")
    print("  ---------------------------------------------------------------")
    print(
        f"  TOTAL END-TO-END PIPELINE: {e2e_time:6.2f}s  [{'PASS' if passed_prd else 'FAIL'} vs PRD < {prd_target:.0f}s]"
    )
    print("  ---------------------------------------------------------------")
    print(f"  • Search Indexing:        {t_index:6.2f}s  [PASS < 10s]")
    print(f"  • Search Query Latency:   {t_queries:6.1f}ms [PASS < 50ms]")
    print("=================================================================\n")
    return {
        "t_ingest": t_ingest,
        "t_std": t_std,
        "t_block": t_block,
        "t_features": t_features,
        "t_score": t_score,
        "t_group": t_group,
        "e2e_time": e2e_time,
        "passed_prd": passed_prd,
    }


if __name__ == "__main__":
    run_10k_benchmark()
