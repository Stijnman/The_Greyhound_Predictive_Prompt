"""Command-line interface for validating and evaluating prediction CSV files."""
from __future__ import annotations

import argparse
import sys

from edge9000.evaluation import evaluate_predictions, load_predictions_csv, report_json


def main() -> int:
    parser = argparse.ArgumentParser(prog="edge9000")
    subparsers = parser.add_subparsers(dest="command", required=True)
    evaluate = subparsers.add_parser("evaluate", help="evaluate a pre-registered CSV ledger")
    evaluate.add_argument("csv_file", help="path to predictions CSV")
    args = parser.parse_args()
    try:
        predictions = load_predictions_csv(args.csv_file)
        print(report_json(evaluate_predictions(predictions)))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
