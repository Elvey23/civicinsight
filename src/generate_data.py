"""Generate the synthetic CivicInsight case extract.

Outputs
-------
data/raw/cases_raw.csv
    The simulated system extract: ~5,000 valid cases plus a small collection
    of deliberately defective records, inserted at random positions.
data/raw/defect_manifest.csv
    Ground truth describing every injected defect. The cleaning and
    validation code never reads this file; tests use it to check, independently,
    that validation catches exactly what was injected.

Everything here is SYNTHETIC. Ward codes are real ONS codes taken from the
verified reference file, but every case, volume, target and outcome is
simulated and says nothing about any real ward or council service.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import random
from datetime import date, timedelta

from src.config import PROJECT_ROOT, RAW_COLUMNS, Paths, load_settings, service_lookup
from src.prepare_geography import write_ward_reference

MANIFEST_COLUMNS = ["source_row", "case_id", "defect_type", "expected_treatment", "detail"]

INVALID_WARD_CODES = ["E0501136", "UNKNOWN", "WARD-99", "E05O11361"]  # truncated, text, wrong format, letter O
INVALID_TARGETS = ["0", "-5", "ten", "3.5"]
MISSING_FIELD_CYCLE = ["received_date", "service_category", "case_type", "ward_code", "priority",
                       "case_status", "intervention_type", "outcome", "target_days"]


def weighted_choice(rng: random.Random, weights: dict):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


class CaseSimulator:
    """Creates individual, internally consistent synthetic cases."""

    def __init__(self, settings: dict, ward_codes: list[str], rng: random.Random):
        self.settings = settings
        self.sim = settings["simulation"]
        self.rng = rng
        self.start = date.fromisoformat(settings["period_start"])
        self.end = date.fromisoformat(settings["period_end"])
        self.snapshot = date.fromisoformat(settings["snapshot_date"])
        if (self.start.month, self.start.day, self.end.month, self.end.day) != (1, 1, 12, 31) \
                or self.start.year != self.end.year:
            raise ValueError("The simulator expects the period to be one calendar year.")
        if self.snapshot != self.end:
            raise ValueError("The simulator expects the snapshot to equal the period end.")
        self.services = settings["services"]
        self.service_shares = {s["code"]: s["share"] for s in self.services}
        self.by_code = {s["code"]: s for s in self.services}
        # Ward demand is random (seeded). It deliberately does NOT encode any
        # real-world characteristics of Manchester wards.
        base = {w: rng.gammavariate(2.0, 1.0) for w in ward_codes}
        self.ward_weights = {
            s["code"]: {w: base[w] * rng.uniform(0.6, 1.4) for w in ward_codes} for s in self.services
        }

    def received_date(self, service: dict) -> date:
        year = self.start.year
        month_weights = {m: service["seasonality"][m - 1] * calendar.monthrange(year, m)[1]
                         for m in range(1, 13)}
        month = weighted_choice(self.rng, month_weights)
        weekend = self.sim["weekend_receipt_weight"]
        day_weights = {d: (weekend if date(year, month, d).weekday() >= 5 else 1.0)
                       for d in range(1, calendar.monthrange(year, month)[1] + 1)}
        return date(year, month, weighted_choice(self.rng, day_weights))

    def resolution_days(self, service: dict, priority: str, received: date, target: int) -> int:
        on_time = service["monthly_on_time_override"].get(str(received.month), service["on_time_probability"])
        on_time = min(0.98, max(0.02, on_time + self.sim["priority_on_time_adjustment"][priority]))
        if self.rng.random() < self.sim["stalled_case_probability"]:
            return int(target * self.rng.uniform(3.0, 8.0)) + 1          # long-running case
        if self.rng.random() < on_time:
            return int(target * self.rng.uniform(0.1, 1.0))               # always <= target
        return target + 1 + int(self.rng.expovariate(1.0 / (0.6 * target)))  # always > target

    def make_case(self) -> dict:
        rng = self.rng
        service = self.by_code[weighted_choice(rng, self.service_shares)]
        priority = weighted_choice(rng, service["priority_mix"])
        target = service["target_days"][priority]
        case = {
            "case_id": "",
            "service_category": service["name"],
            "case_type": rng.choice(service["case_types"]),
            "ward_code": weighted_choice(rng, self.ward_weights[service["code"]]),
            "priority": priority,
            "target_days": str(target),
        }
        received = self.received_date(service)
        closed = received + timedelta(days=self.resolution_days(service, priority, received, target))
        case["received_date"] = received.isoformat()
        if closed <= self.snapshot:
            intervention = weighted_choice(rng, service["interventions"])
            case.update(closed_date=closed.isoformat(), case_status="Closed", intervention_type=intervention,
                        outcome=weighted_choice(rng, self.sim["outcome_weights_by_intervention"][intervention]))
        else:
            # Still open at the snapshot: no closure date and no outcome yet.
            if (self.snapshot - received).days <= self.sim["new_case_awaiting_assessment_days"]:
                status, intervention = "Open", "Awaiting assessment"
            else:
                active = {k: v for k, v in service["interventions"].items() if k != "No action required"}
                status, intervention = "In progress", weighted_choice(rng, active)
            case.update(closed_date="", case_status=status, intervention_type=intervention, outcome="Pending")
        return {column: case[column] for column in RAW_COLUMNS}


def _build_defects(settings, pool, rng, ward_codes):
    """Turn selected pool cases into defective records. Returns (records, used_pool_indexes)."""
    d = settings["defects"]
    start = date.fromisoformat(settings["period_start"])
    priorities = settings["domains"]["priority"]
    used: set[int] = set()
    records: list[tuple[dict, str, str, str]] = []

    def pick(predicate=lambda c: True) -> dict:
        eligible = [i for i, c in enumerate(pool) if i not in used and predicate(c)]
        index = rng.choice(eligible)
        used.add(index)
        return dict(pool[index])

    def is_closed(c):
        return c["case_status"] == "Closed"

    for _ in range(d["conflicting_duplicate_pairs"]):
        first = pick()
        second = dict(first)
        second["ward_code"] = rng.choice([w for w in ward_codes if w != first["ward_code"]])
        second["priority"] = rng.choice([p for p in priorities if p != first["priority"]])
        service = service_lookup(settings)[first["service_category"]]
        second["target_days"] = str(service["target_days"][second["priority"]])
        detail = "same case_id with different ward_code and priority"
        records += [(first, "conflicting_duplicate", "quarantine", detail),
                    (second, "conflicting_duplicate", "quarantine", detail)]

    for i in range(d["missing_mandatory"]):
        case = pick()
        field = MISSING_FIELD_CYCLE[i % len(MISSING_FIELD_CYCLE)]
        case[field] = ""
        records.append((case, "missing_mandatory", "quarantine", f"blank {field}"))

    for i in range(d["invalid_ward"]):
        case = pick()
        case["ward_code"] = INVALID_WARD_CODES[i % len(INVALID_WARD_CODES)]
        records.append((case, "invalid_ward", "quarantine", f"ward_code {case['ward_code']!r} not in reference"))

    for i in range(d["invalid_category"]):
        case = pick()
        if i % 2 == 0:
            case["service_category"] = "Parking Enforcement"
            records.append((case, "invalid_service_category", "quarantine", "service not in catalogue"))
        else:
            other = rng.choice([s for s in settings["services"] if s["name"] != case["service_category"]])
            case["case_type"] = rng.choice(other["case_types"])
            records.append((case, "invalid_case_type", "quarantine",
                            f"case_type {case['case_type']!r} belongs to {other['name']}"))

    for _ in range(d["closure_before_receipt"]):
        case = pick(lambda c: is_closed(c) and c["received_date"] >= (start + timedelta(days=30)).isoformat())
        received = date.fromisoformat(case["received_date"])
        case["closed_date"] = (received - timedelta(days=rng.randint(1, 20))).isoformat()
        records.append((case, "closure_before_receipt", "quarantine", "closed_date earlier than received_date"))

    for i in range(d["inconsistent_status"]):
        case = pick(is_closed)
        variant = i % 3
        if variant == 0:
            case["closed_date"] = ""
            detail = "Closed but no closed_date"
        elif variant == 1:
            case["case_status"], case["outcome"] = "In progress", "Pending"
            detail = "In progress but has a closed_date"
        else:
            case["outcome"] = "Pending"
            detail = "Closed but outcome is Pending"
        records.append((case, "inconsistent_status", "quarantine", detail))

    for i in range(d["invalid_date"]):
        variant = i % 3
        if variant == 0:
            case = pick()
            case["received_date"] = f"{start.year}-02-30"
            detail = "impossible calendar date"
        elif variant == 1:
            case = pick()
            case["received_date"] = date.fromisoformat(case["received_date"]).strftime("%d/%m/%Y")
            detail = "non-ISO date format"
        else:
            case = pick(is_closed)
            case["closed_date"] = case["closed_date"][:5] + "13" + case["closed_date"][7:]
            detail = "month 13 in closed_date"
        records.append((case, "invalid_date", "quarantine", detail))

    for _ in range(d["date_outside_period"]):
        case = pick()
        case.update(received_date=date(start.year + 1, 1, rng.randint(2, 20)).isoformat(), closed_date="",
                    case_status="Open", intervention_type="Awaiting assessment", outcome="Pending")
        records.append((case, "date_outside_period", "quarantine", "received after the extract snapshot"))

    for i in range(d["invalid_target_days"]):
        case = pick()
        case["target_days"] = INVALID_TARGETS[i % len(INVALID_TARGETS)]
        records.append((case, "invalid_target_days", "quarantine", f"target_days {case['target_days']!r}"))

    return records, used


def defect_base_count(settings: dict) -> int:
    d = settings["defects"]
    return d["conflicting_duplicate_pairs"] + sum(
        d[k] for k in ("missing_mandatory", "invalid_ward", "invalid_category", "closure_before_receipt",
                       "inconsistent_status", "invalid_date", "date_outside_period", "invalid_target_days"))


def _apply_format_variant(case: dict, variant: int) -> str:
    """Introduce a harmless formatting difference that cleaning should correct."""
    if variant == 0:
        case["ward_code"] = case["ward_code"].lower()
        return "lower-case ward_code"
    if variant == 1:
        case["ward_code"] = f"  {case['ward_code']} "
        return "whitespace around ward_code"
    if variant == 2:
        case["priority"] = case["priority"].upper()
        return "upper-case priority"
    if variant == 3:
        case["service_category"] = case["service_category"].lower() + " "
        return "lower-case service_category with trailing space"
    case["case_status"] = case["case_status"].lower()
    return "lower-case case_status"


def generate(settings: dict, paths: Paths, seed: int | None = None) -> dict:
    """Generate the raw extract and defect manifest. Returns a summary of counts."""
    paths.ensure()
    wards = write_ward_reference(settings, paths)
    ward_codes = [w["ward_code"] for w in wards]
    rng = random.Random(settings["seed"] if seed is None else seed)
    simulator = CaseSimulator(settings, ward_codes, rng)

    n_valid = settings["n_valid_cases"]
    pool = [simulator.make_case() for _ in range(n_valid + defect_base_count(settings))]
    pool.sort(key=lambda c: c["received_date"])           # IDs follow receipt order
    for number, case in enumerate(pool, start=1):
        case["case_id"] = f"{settings['case_id_prefix']}{number:06d}"

    defect_records, used = _build_defects(settings, pool, rng, ward_codes)
    valid = [case for i, case in enumerate(pool) if i not in used]

    d = settings["defects"]
    chosen = rng.sample(range(len(valid)), d["exact_duplicate"] + d["format_variants"])
    duplicate_indexes, format_indexes = chosen[:d["exact_duplicate"]], chosen[d["exact_duplicate"]:]

    rows: list[tuple[dict, str | None, str, str]] = [(case, None, "", "") for case in valid]
    for n, index in enumerate(format_indexes):
        detail = _apply_format_variant(valid[index], n % 5)
        rows[index] = (valid[index], "format_variant", "correct", detail)
    duplicate_pairs = []
    for index in duplicate_indexes:
        record = (dict(valid[index]), "exact_duplicate", "remove_duplicate", "identical copy of an existing record")
        defect_records.append(record)
        duplicate_pairs.append((valid[index], record))
    for record in defect_records:
        rows.insert(rng.randint(0, len(rows)), record)

    # Cleaning keeps the FIRST of two identical rows. A copy can be inserted above its
    # original, so the manifest must label whichever of the pair comes second as the
    # duplicate. The two rows are identical, so swapping their labels leaves the extract
    # itself unchanged (Codex CX-03).
    for original, record in duplicate_pairs:
        original_at = next(i for i, entry in enumerate(rows) if entry[0] is original)
        copy_at = next(i for i, entry in enumerate(rows) if entry is record)
        if copy_at < original_at:
            rows[copy_at], rows[original_at] = rows[original_at], rows[copy_at]

    with open(paths.raw_cases, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RAW_COLUMNS)
        writer.writeheader()
        writer.writerows(row for row, *_ in rows)

    with open(paths.defect_manifest, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        for source_row, (row, defect_type, treatment, detail) in enumerate(rows, start=1):
            if defect_type:
                writer.writerow({"source_row": source_row, "case_id": row["case_id"], "defect_type": defect_type,
                                 "expected_treatment": treatment, "detail": detail})

    return {
        "raw_rows": len(rows),
        "valid_cases": len(valid),
        "defective_rows": len(defect_records) - d["exact_duplicate"],
        "exact_duplicate_rows": d["exact_duplicate"],
        "format_variants": d["format_variants"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, help="override the seed in config/settings.json")
    args = parser.parse_args()
    summary = generate(load_settings(), Paths(PROJECT_ROOT), seed=args.seed)
    print("Generated synthetic extract:", summary)


if __name__ == "__main__":
    main()
