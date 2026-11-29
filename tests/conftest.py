"""Pytest fixtures and test environment configuration."""

from pathlib import Path

import pandas as pd
import pytest

from catalogiq.config import get_project_root


@pytest.fixture(scope="session")
def project_root() -> Path:
    return get_project_root()


@pytest.fixture(scope="session")
def sample_small_csv(project_root) -> Path:
    sample_path = project_root / "data" / "sample" / "listings_small.csv"
    if not sample_path.exists():
        from catalogiq.synth.generate import generate_sample_listings

        generate_sample_listings(sample_path, seed=42)
    return sample_path


@pytest.fixture
def sample_df(sample_small_csv) -> pd.DataFrame:
    from catalogiq.ingest import load_listings_csv

    return load_listings_csv(sample_small_csv)
