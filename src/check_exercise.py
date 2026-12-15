"""Check your SQL exercise answer without revealing the solution.

    python -m src.check_exercise e1 sql/exercises/my_answers/e1.sql

Runs your query and the stored solution on data/processed/civicinsight.sqlite
and compares the result VALUES (column names may differ). It tells you
whether they match and, if not, how they differ.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from src.config import PROJECT_ROOT, Paths
from src.export_data import parse_named_queries

SOLUTIONS = PROJECT_ROOT / "sql" / "exercises" / "solutions" / "solutions.sql"


def _rows(conn, sql):
    cursor = conn.execute(sql)
    return [tuple(round(v, 6) if isinstance(v, float) else v for v in row) for row in cursor.fetchall()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("exercise", help="exercise id, e.g. e1")
    parser.add_argument("answer_file", type=Path)
    args = parser.parse_args()

    solutions = parse_named_queries(SOLUTIONS)
    if args.exercise not in solutions:
        print(f"Unknown exercise {args.exercise!r}. Choose from: {', '.join(solutions)}")
        return 2
    database = Paths(PROJECT_ROOT).database
    if not database.exists():
        print("Database not found. Run: python -m src.run_pipeline --skip-tests")
        return 2

    conn = sqlite3.connect(f"file:{database}?mode=ro", uri=True)   # read-only: your query cannot change data
    try:
        try:
            mine = _rows(conn, args.answer_file.read_text(encoding="utf-8"))
        except sqlite3.Error as error:
            print(f"Your query failed to run: {error}")
            return 1
        expected = _rows(conn, solutions[args.exercise])
    finally:
        conn.close()

    if mine == expected:
        print(f"MATCH: your result is identical to the expected result ({len(expected)} rows).")
        return 0
    print("NOT YET: your result differs from the expected result.")
    print(f"  rows: yours {len(mine)}, expected {len(expected)}")
    if mine and expected and len(mine[0]) != len(expected[0]):
        print(f"  columns: yours {len(mine[0])}, expected {len(expected[0])}")
    elif sorted(map(repr, mine)) == sorted(map(repr, expected)):
        print("  Same rows, different ORDER. Check your ORDER BY.")
    else:
        first_diff = next((i for i, (a, b) in enumerate(zip(mine, expected)) if a != b), min(len(mine), len(expected)))
        print(f"  first difference at row {first_diff + 1}")
        if first_diff < len(mine):
            print(f"  your row:     {mine[first_diff]}")
        print("  Re-read the question and hint: check filters (WHERE vs HAVING), date fields and grouping.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
