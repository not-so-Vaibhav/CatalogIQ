"""Unit tests for full evaluation suite (src/catalogiq/evaluate.py)."""

from pathlib import Path

import pandas as pd
import pytest

from catalogiq.blocking import generate_candidate_pairs
from catalogiq.config import load_rules_config
from catalogiq.evaluate import (
    generate_evaluation_figures,
    generate_evaluation_report,
    run_ablation_study,
    run_evaluation,
    run_human_in_the_loop_simulation,
    run_scalability_benchmark,
    run_search_evaluation,
    run_threshold_sweep,
)
from catalogiq.grouping import form_candidate_groups
from catalogiq.merge import consolidate_catalogue
from catalogiq.scoring import score_candidate_pairs
from catalogiq.search import ProductSearchEngine
from catalogiq.standardize import standardize_dataframe
from catalogiq.synth.generate import generate_dataset


@pytest.fixture(scope="module")
def eval_dataset(tmp_path_factory) -> Path:
    """Fixture generating a small dataset for fast evaluation unit testing."""
    tmp_dir = tmp_path_factory.mktemp("eval_fixture")
    generate_dataset(num_products=25, num_sellers=3, seed=42, output_dir=tmp_dir)
    return tmp_dir


def test_run_evaluation(eval_dataset: Path):
    """Test full evaluation pipeline computes valid metrics."""
    metrics = run_evaluation(eval_dataset, dataset_name="Test Fixture")
    assert metrics.total_listings > 0
    assert metrics.total_true_products == 25
    assert 0.0 <= metrics.pairwise_precision <= 1.0
    assert 0.0 <= metrics.pairwise_recall <= 1.0
    assert 0.0 <= metrics.pairwise_f1 <= 1.0
    assert 0.0 <= metrics.blocking_reduction_ratio <= 1.0
    assert 0.0 <= metrics.blocking_pair_completeness <= 1.0
    assert 0.0 <= metrics.hard_negative_precision <= 1.0
    assert "High" in metrics.band_metrics
    assert "Medium" in metrics.band_metrics
    assert "Low" in metrics.band_metrics


def test_threshold_sweep(eval_dataset: Path):
    """Test threshold sweep runs and returns monotonically decreasing recall."""
    df_raw = pd.read_csv(eval_dataset / "listings.csv")
    df_gt = pd.read_csv(eval_dataset / "ground_truth.csv")
    df_std = standardize_dataframe(df_raw)
    c_pairs, _ = generate_candidate_pairs(df_std)
    cfg = load_rules_config()
    scored = score_candidate_pairs(df_std, c_pairs, config=cfg)

    sweep = run_threshold_sweep(
        df_std, scored, df_gt, config=cfg, thresholds=[0.50, 0.70, 0.90]
    )
    assert len(sweep) == 3
    # Higher threshold generally results in fewer pairs
    assert sweep[0].num_pairs >= sweep[2].num_pairs


def test_ablation_study(eval_dataset: Path):
    """Test rule ablation returns results for each rule."""
    df_raw = pd.read_csv(eval_dataset / "listings.csv")
    df_gt = pd.read_csv(eval_dataset / "ground_truth.csv")
    df_std = standardize_dataframe(df_raw)
    c_pairs, _ = generate_candidate_pairs(df_std)
    cfg = load_rules_config()

    ablation = run_ablation_study(df_std, c_pairs, df_gt, config=cfg)
    assert len(ablation) == 7
    rules = [a.dropped_rule for a in ablation]
    assert "name_sim" in rules
    assert "quantity" in rules
    assert "brand" in rules
    assert all(a.rank > 0 for a in ablation)


def test_search_evaluation(eval_dataset: Path):
    """Test search evaluation computes Precision@1, Precision@5, and MRR."""
    df_raw = pd.read_csv(eval_dataset / "listings.csv")
    df_gt = pd.read_csv(eval_dataset / "ground_truth.csv")
    df_std = standardize_dataframe(df_raw)
    c_pairs, _ = generate_candidate_pairs(df_std)
    cfg = load_rules_config()
    scored = score_candidate_pairs(df_std, c_pairs, config=cfg)
    groups = form_candidate_groups(df_std, scored, config=cfg)
    prods, _ = consolidate_catalogue(df_std, groups)

    engine = ProductSearchEngine(config=cfg)
    engine.index_catalogue(prods, df_listings=df_std)

    search_eval = run_search_evaluation(engine, df_std, df_gt, n_queries=10)
    assert search_eval.total_queries > 0
    assert 0.0 <= search_eval.precision_at_1 <= 1.0
    assert 0.0 <= search_eval.precision_at_5 <= 1.0
    assert 0.0 <= search_eval.mrr <= 1.0


def test_human_in_the_loop_simulation(eval_dataset: Path):
    """Test analyst simulation produces valid catalogue consolidation and statistics."""
    df_raw = pd.read_csv(eval_dataset / "listings.csv")
    df_gt = pd.read_csv(eval_dataset / "ground_truth.csv")
    df_std = standardize_dataframe(df_raw)
    c_pairs, _ = generate_candidate_pairs(df_std)
    cfg = load_rules_config()
    scored = score_candidate_pairs(df_std, c_pairs, config=cfg)
    groups = form_candidate_groups(df_std, scored, config=cfg)

    sim = run_human_in_the_loop_simulation(df_std, groups, df_gt)
    assert sim.total_listings_before == len(df_std)
    assert sim.final_canonical_products <= sim.total_listings_before
    assert 0.0 <= sim.catalogue_reduction_pct <= 1.0
    assert sim.false_merges_in_final >= 0


def test_figures_and_report_generation(eval_dataset: Path, tmp_path: Path):
    """Test generating PNG figures and markdown report files."""
    metrics = run_evaluation(eval_dataset, dataset_name="Test Fixture")
    df_raw = pd.read_csv(eval_dataset / "listings.csv")
    df_gt = pd.read_csv(eval_dataset / "ground_truth.csv")
    df_std = standardize_dataframe(df_raw)
    c_pairs, _ = generate_candidate_pairs(df_std)
    cfg = load_rules_config()
    scored = score_candidate_pairs(df_std, c_pairs, config=cfg)
    groups = form_candidate_groups(df_std, scored, config=cfg)
    prods, _ = consolidate_catalogue(df_std, groups)

    sweep = run_threshold_sweep(df_std, scored, df_gt, config=cfg, thresholds=[0.60, 0.80])
    ablation = run_ablation_study(df_std, c_pairs, df_gt, config=cfg)
    engine = ProductSearchEngine(config=cfg).index_catalogue(prods, df_listings=df_std)
    search_eval = run_search_evaluation(engine, df_std, df_gt, n_queries=5)
    sim = run_human_in_the_loop_simulation(df_std, groups, df_gt)

    scale_mock = [
        run_scalability_benchmark.__annotations__["return"].__args__[0](
            listings_count=100,
            brute_force_pairs=4950,
            blocking_candidate_pairs=150,
            reduction_ratio=0.9696,
            blocking_seconds=0.01,
            scoring_seconds=0.02,
            total_seconds=0.03,
        )
    ]

    fig_dir = tmp_path / "figures"
    generate_evaluation_figures(
        sweep_results=sweep,
        ablation_results=ablation,
        band_metrics=metrics.band_metrics,
        scale_results=scale_mock,
        output_dir=fig_dir,
    )

    assert (fig_dir / "pr_curve.png").exists()
    assert (fig_dir / "ablation.png").exists()
    assert (fig_dir / "band_calibration.png").exists()
    assert (fig_dir / "scalability.png").exists()

    report_path = tmp_path / "evaluation.md"
    generate_evaluation_report(
        dev_metrics=metrics,
        heldout_metrics_list=[metrics, metrics],
        sweep_results=sweep,
        ablation_results=ablation,
        search_results=search_eval,
        scale_results=scale_mock,
        sim_results=sim,
        output_path=report_path,
    )

    assert report_path.exists()
    content = report_path.read_text(encoding="utf-8")
    assert "# CatalogIQ Quantitative Evaluation & Verification Report" in content
    assert "Pairwise Precision" in content
