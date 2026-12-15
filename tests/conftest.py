"""Shared test fixtures.

The full pipeline runs once per test session into a temporary folder, so the
tests never touch the project's own data or outputs.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.config import Paths, load_settings
from src.run_pipeline import run

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def settings() -> dict:
    return load_settings()


@pytest.fixture(scope="session")
def pipeline_run(tmp_path_factory, settings):
    """Run the whole pipeline once into a temporary folder."""
    root = tmp_path_factory.mktemp("pipeline")
    summary = run(settings, output_root=root, verbose=False)
    return {"root": root, "paths": Paths(root), "summary": summary}


@pytest.fixture(scope="session")
def manifest(pipeline_run) -> pd.DataFrame:
    return pd.read_csv(pipeline_run["paths"].defect_manifest, dtype={"case_id": str})
