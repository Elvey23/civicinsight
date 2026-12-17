"""Tests for the README visuals (src/build_visuals.py).

The pipeline run in conftest writes the images into a temporary folder, so
these tests check what the pipeline itself creates.
"""
from __future__ import annotations

import shutil

import pandas as pd
import pytest
from PIL import Image

from src.build_visuals import FILES, MAP_LABEL, _style, _ward_map, build_visuals
from src.config import Paths

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@pytest.mark.parametrize("name", FILES.values())
def test_pipeline_creates_each_image(pipeline_run, name):
    path = pipeline_run["paths"].images_dir / name
    assert path.exists(), f"{name} was not created by the pipeline"
    assert path.read_bytes()[:8] == PNG_SIGNATURE
    with Image.open(path) as image:
        assert image.width > 600 and image.height > 400
        assert image.info.get("Title"), "each image carries its title in the PNG metadata"


def test_ward_map_is_labelled_as_a_python_preview(pipeline_run):
    with Image.open(pipeline_run["paths"].images_dir / FILES["map"]) as image:
        assert MAP_LABEL in image.info["Title"]
    assert MAP_LABEL == "Python preview; QGIS map in progress"


def test_every_official_ward_is_mapped(pipeline_run):
    # Manchester has 32 wards in the ONS December 2025 file (gis/GEOGRAPHY_SOURCES.md).
    assert pipeline_run["summary"]["wards_mapped"] == 32


def test_ward_map_refuses_an_incomplete_join(pipeline_run, settings, tmp_path):
    paths = Paths(tmp_path)
    paths.gis_dir.mkdir(parents=True)
    summary = pd.read_csv(pipeline_run["paths"].gis_dir / "ward_case_summary.csv", dtype=str)
    summary.iloc[1:].to_csv(paths.gis_dir / "ward_case_summary.csv", index=False)  # drop one ward
    _style()
    with pytest.raises(ValueError, match="Ward join mismatch"):
        _ward_map(paths, settings, tmp_path)


def test_visuals_are_deterministic(pipeline_run, settings, tmp_path):
    # Redraw into a copy of the outputs and compare bytes with the pipeline's images.
    copy = Paths(tmp_path)
    shutil.copytree(pipeline_run["paths"].tables_dir, copy.tables_dir)
    shutil.copytree(pipeline_run["paths"].gis_dir, copy.gis_dir)
    build_visuals(copy, settings)
    for name in FILES.values():
        assert (copy.images_dir / name).read_bytes() == (pipeline_run["paths"].images_dir / name).read_bytes(), name
