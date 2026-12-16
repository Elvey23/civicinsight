"""Build the ward reference table from the official ONS source file.

Source: ONS Open Geography Portal, Wards (December 2025) Boundaries UK BGC,
filtered to Manchester (E08000003). See gis/GEOGRAPHY_SOURCES.md.

This script only reformats and checks the official attributes. It never
creates, edits or invents ward codes or boundaries.
"""
from __future__ import annotations

import csv
import json

from src.config import PROJECT_ROOT, Paths, load_settings

REFERENCE_COLUMNS = [
    "ward_code", "ward_name", "lad_code", "lad_name",
    "bng_easting", "bng_northing", "latitude", "longitude", "boundary_vintage",
]


def load_official_wards(settings: dict) -> list[dict]:
    geo = settings["geography"]
    with open(PROJECT_ROOT / geo["source_attributes"], encoding="utf-8") as handle:
        attributes = [f["attributes"] for f in json.load(handle)["features"]]
    with open(PROJECT_ROOT / geo["source_boundaries"], encoding="utf-8") as handle:
        boundary_codes = [f["properties"]["WD25CD"] for f in json.load(handle)["features"]]

    codes = [a["WD25CD"] for a in attributes]
    problems = []
    if len(codes) != geo["expected_ward_count"]:
        problems.append(f"expected {geo['expected_ward_count']} wards, found {len(codes)}")
    if len(set(codes)) != len(codes):
        problems.append("duplicate ward codes in source")
    if any(a["LAD25CD"] != geo["lad_code"] for a in attributes):
        problems.append("source contains wards outside the target local authority")
    # Check the boundary features before reducing them to a set, so a duplicated polygon
    # can't hide (Codex CX-10).
    if len(boundary_codes) != geo["expected_ward_count"]:
        problems.append(f"expected {geo['expected_ward_count']} boundary features, found {len(boundary_codes)}")
    if len(set(boundary_codes)) != len(boundary_codes):
        problems.append("duplicate ward codes in boundary file")
    if set(codes) != set(boundary_codes):
        problems.append("attribute file and boundary file ward codes differ")
    if problems:
        raise ValueError("Geography source failed verification: " + "; ".join(problems))

    return [
        {
            "ward_code": a["WD25CD"],
            "ward_name": a["WD25NM"],
            "lad_code": a["LAD25CD"],
            "lad_name": a["LAD25NM"],
            "bng_easting": a["BNG_E"],
            "bng_northing": a["BNG_N"],
            "latitude": a["LAT"],
            "longitude": a["LONG"],
            "boundary_vintage": geo["boundary_vintage"],
        }
        for a in sorted(attributes, key=lambda a: a["WD25CD"])
    ]


def write_ward_reference(settings: dict, paths: Paths) -> list[dict]:
    wards = load_official_wards(settings)
    paths.ward_reference.parent.mkdir(parents=True, exist_ok=True)
    with open(paths.ward_reference, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REFERENCE_COLUMNS)
        writer.writeheader()
        writer.writerows(wards)
    return wards


def read_ward_reference(paths: Paths) -> list[dict]:
    with open(paths.ward_reference, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    written = write_ward_reference(load_settings(), Paths(PROJECT_ROOT))
    print(f"Wrote {len(written)} verified wards to {Paths(PROJECT_ROOT).ward_reference}")
