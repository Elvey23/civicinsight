"""Draw the README visuals from the pipeline outputs (matplotlib, static PNG).

Writes four images to docs/images/:
  kpi_monthly_flow.png        received vs resolved per month, and month-end backlog
  kpi_target_by_service.png   resolved within target, by service
  kpi_overdue_by_service.png  overdue outstanding cases at the snapshot, by service
  ward_choropleth_preview.png cases received per ward on the official ONS boundaries

The ward map is a Python PREVIEW. The QGIS map (Phase 5) is the real GIS
deliverable and is the candidate's own work.

Every image reads only published outputs (outputs/tables, data/processed/gis)
and the unaltered ONS GeoJSON. Each PNG carries its title in its metadata, and
the files are byte-identical between runs (fixed font, no software stamp).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only, no window
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.patches import Patch, Polygon  # noqa: E402

from src.config import PROJECT_ROOT, Paths  # noqa: E402

# Palette: validated default palette from the dataviz guidance (light mode).
SERIES_1, SERIES_2 = "#257de0", "#f47230"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"
SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#0f4a96"]
SYNTHETIC_NOTE = "Synthetic data: a simulation, not real council performance."
MAP_LABEL = "Python preview; QGIS map in progress"

FILES = {
    "monthly": "kpi_monthly_flow.png",
    "target": "kpi_target_by_service.png",
    "overdue": "kpi_overdue_by_service.png",
    "map": "ward_choropleth_preview.png",
}


def _style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
        "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "axes.spines.top": False,
        "axes.spines.right": False, "xtick.color": INK_2, "ytick.color": INK_2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "savefig.dpi": 150, "figure.facecolor": "white",
    })


def _save(fig, path: Path, title: str) -> None:
    fig.savefig(path, metadata={"Title": title, "Software": None}, bbox_inches="tight")
    plt.close(fig)


def _monthly(t: Path, out: Path) -> None:
    m = pd.read_csv(t / "rpt_monthly_summary.csv")
    months = pd.to_datetime(m.month_start).dt.strftime("%b")
    x = range(len(m))
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5.6), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2], "hspace": 0.25})
    title = "Cases received and resolved each month, 2025"
    fig.suptitle(title, x=0.02, ha="left", fontsize=13, fontweight="bold")
    top.plot(x, m.received, color=SERIES_1, lw=2, marker="o", ms=4, label="Received")
    top.plot(x, m.resolved, color=SERIES_2, lw=2, marker="o", ms=4, label="Resolved")
    for series, name in ((m.received, "Received"), (m.resolved, "Resolved")):
        top.annotate(name, (len(m) - 1, series.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                     va="center", color=INK)
    top.set_ylabel("Cases")
    top.set_ylim(0, max(m.received.max(), m.resolved.max()) * 1.15)
    top.legend(loc="lower right", frameon=False, ncols=2)
    top.grid(axis="x", visible=False)

    bottom.bar(x, m.backlog_at_month_end, color=SERIES_1, width=0.6)
    bottom.set_ylabel("Open at month end")
    bottom.set_xticks(list(x), months)
    bottom.grid(axis="x", visible=False)
    last = m.backlog_at_month_end.iloc[-1]
    bottom.annotate(f"{last}", (len(m) - 1, last), xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", color=INK)
    fig.text(0.02, -0.02, f"{SYNTHETIC_NOTE} Backlog starts at zero on 1 Jan 2025 by design.",
             color=INK_2, fontsize=8)
    _save(fig, out / FILES["monthly"], title)


def _service_bars(services: pd.DataFrame, values: pd.Series, out_path: Path, title: str,
                  xlabel: str, fmt, reference: float | None = None, ref_label: str = "") -> None:
    order = values.sort_values().index
    names, vals = services.service_category[order], values[order]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=12)
    ax.barh(names, vals, color=SERIES_1, height=0.6)
    for y, v in enumerate(vals):
        ax.annotate(fmt(v), (v, y), xytext=(4, 0), textcoords="offset points", va="center", color=INK,
                    zorder=3, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    if reference is not None:
        ax.axvline(reference, color=INK_2, lw=1, ls="--", zorder=1)
        ax.annotate(ref_label, (reference, len(vals) - 0.4), xytext=(4, 0), textcoords="offset points",
                    color=INK_2, fontsize=8)
    ax.set_xlabel(xlabel)
    ax.set_xlim(0, vals.max() * 1.15)
    ax.grid(axis="y", visible=False)
    fig.text(0.02, -0.04, SYNTHETIC_NOTE, color=INK_2, fontsize=8)
    _save(fig, out_path, title)


def _ward_map(paths: Paths, settings: dict, out: Path) -> int:
    with open(PROJECT_ROOT / settings["geography"]["source_boundaries"], encoding="utf-8") as handle:
        features = json.load(handle)["features"]
    counts = pd.read_csv(paths.gis_dir / "ward_case_summary.csv").set_index("ward_code")["received"]
    codes = [f["properties"]["WD25CD"] for f in features]
    missing = set(codes) ^ set(counts.index)
    if missing:  # every boundary must join to a summary row, and vice versa
        raise ValueError(f"Ward join mismatch for codes: {sorted(missing)}")

    # Six equal-width classes, rounded outwards to tens so the legend reads cleanly.
    low, high = math.floor(counts.min() / 10) * 10, math.ceil(counts.max() / 10) * 10
    step = math.ceil((high - low) / len(SEQUENTIAL) / 10) * 10
    edges = [low + i * step for i in range(len(SEQUENTIAL) + 1)]
    cmap, norm = ListedColormap(SEQUENTIAL), BoundaryNorm(edges, len(SEQUENTIAL))

    title = f"Cases received by ward, 2025 ({MAP_LABEL})"
    fig, ax = plt.subplots(figsize=(7, 8))
    for feature in features:
        colour = cmap(norm(counts[feature["properties"]["WD25CD"]]))
        for ring in feature["geometry"]["coordinates"][:1]:  # outer ring
            ax.add_patch(Polygon(ring, closed=True, facecolor=colour, edgecolor="white", lw=0.8))
    ax.autoscale_view()
    ax.set_aspect(1 / math.cos(math.radians(53.45)))  # correct longitude stretch at Manchester's latitude
    ax.set_axis_off()
    ax.set_title(f"Cases received by ward, 2025\n{MAP_LABEL}", loc="left", fontsize=13, fontweight="bold")
    handles = [Patch(facecolor=SEQUENTIAL[i], label=f"{edges[i]}–{edges[i + 1] - 1}")
               for i in range(len(SEQUENTIAL))]
    ax.legend(handles=handles, title="Cases received", loc="lower left", frameon=False,
              bbox_to_anchor=(1.0, 0.0))
    fig.text(0.02, 0.02,
             "Synthetic counts, assigned to wards at random and not adjusted for population.\n"
             "They do not indicate risk or compliance. 32 wards, ONS December 2025 (BGC).\n"
             "Source: Office for National Statistics licensed under the Open Government Licence v.3.0.\n"
             "Contains OS data © Crown copyright and database right 2025.",
             color=INK_2, fontsize=7.5)
    _save(fig, out / FILES["map"], title)
    return len(codes)


def build_visuals(paths: Paths, settings: dict) -> dict:
    """Draw every image; return the image paths and the number of wards mapped."""
    _style()
    out = paths.images_dir
    out.mkdir(parents=True, exist_ok=True)
    t = paths.tables_dir
    services = pd.read_csv(t / "rpt_service_kpis.csv")
    overall = pd.read_csv(t / "rpt_kpi_summary.csv").within_target_rate.iloc[0] * 100

    _monthly(t, out)
    _service_bars(services, services.within_target_rate * 100, out / FILES["target"],
                  "Resolved within target, by service (2025)", "% of resolved cases closed within target",
                  lambda v: f"{v:.1f}%", reference=overall, ref_label=f"All services {overall:.1f}%")
    _service_bars(services, services.overdue_outstanding_at_snapshot.astype(float), out / FILES["overdue"],
                  "Overdue open cases at 31 December 2025, by service", "Cases open beyond their target",
                  lambda v: f"{v:.0f}")
    wards = _ward_map(paths, settings, out)
    return {"images": {k: out / v for k, v in FILES.items()}, "wards_mapped": wards}
