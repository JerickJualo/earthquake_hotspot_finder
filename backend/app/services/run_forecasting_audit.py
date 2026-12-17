"""Run the PHIVOLCS forecasting scope and baseline audit."""

from __future__ import annotations

import argparse
from pathlib import Path

from app.services.forecasting_audit import run_scope_audit


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = PROJECT_ROOT / "backend/data/processed/cleaned_phivolcs_2020_2026.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "docs/forecast_phivolcs"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = run_scope_audit(args.input, args.output_dir)
    print(
        {
            "status": "completed",
            "strict_m5_plus_records": report["provenance"]["strict_m5_plus_records"],
            "initial_controls": report["interface_recommendation"]["initial_supported_controls"],
            "output_dir": str(args.output_dir),
        }
    )


if __name__ == "__main__":
    main()
