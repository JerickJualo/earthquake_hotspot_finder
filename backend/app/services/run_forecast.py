"""Run the experimental monthly PHIVOLCS count forecast."""

from __future__ import annotations

import argparse
from pathlib import Path

from app.services.forecasting_service import ForecastConfig, run_forecast


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = PROJECT_ROOT / "backend/data/processed/cleaned_phivolcs_2020_2026.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "docs/forecast_phivolcs"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--horizon-months", type=int, default=6)
    parser.add_argument("--minimum-magnitude", type=float, default=5.0)
    args = parser.parse_args()
    report = run_forecast(
        args.input,
        args.output_dir,
        config=ForecastConfig(
            horizon_months=args.horizon_months,
            target_minimum_magnitude=args.minimum_magnitude,
        ),
    )
    print({
        "status": "completed",
        "selected_model": report["evaluation"]["selected_model"],
        "best_candidate": report["evaluation"]["best_candidate_by_mae"],
        "observed_months": report["observed_months"],
        "forecast_months": args.horizon_months,
        "output_dir": str(args.output_dir),
    })


if __name__ == "__main__":
    main()
