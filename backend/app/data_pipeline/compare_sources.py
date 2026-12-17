"""Compare source coverage without merging USGS and PHIVOLCS records."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_USGS = PROJECT_ROOT / "backend/data/processed/cleaned_usgs_2025.csv"
DEFAULT_PHIVOLCS = PROJECT_ROOT / "backend/data/processed/cleaned_phivolcs_2020_2026.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "docs/PHIVOLCS_USGS_COMPARISON.md"


def _summary(frame: pd.DataFrame, label: str) -> dict:
    occurred = pd.to_datetime(frame["occurred_at"], errors="coerce", utc=True)
    latitude = pd.to_numeric(frame["latitude"], errors="coerce")
    longitude = pd.to_numeric(frame["longitude"], errors="coerce")
    magnitude = pd.to_numeric(frame["magnitude"], errors="coerce")
    return {
        "label": label,
        "records": int(len(frame)),
        "date_min": occurred.min().isoformat(),
        "date_max": occurred.max().isoformat(),
        "latitude_min": float(latitude.min()),
        "latitude_max": float(latitude.max()),
        "longitude_min": float(longitude.min()),
        "longitude_max": float(longitude.max()),
        "magnitude_min": float(magnitude.min()),
        "magnitude_max": float(magnitude.max()),
        "magnitude_ge_5": int((magnitude >= 5).sum()),
        "unique_source_ids": int(frame["source_event_id"].nunique()),
        "assigned_provinces": int(frame["province_name"].dropna().nunique()),
    }


def compare_sources(
    *,
    usgs_path: Path = DEFAULT_USGS,
    phivolcs_path: Path = DEFAULT_PHIVOLCS,
    output_path: Path = DEFAULT_OUTPUT,
) -> Path:
    """Write an aggregate source comparison; no event-level merge is performed."""

    usgs = pd.read_csv(usgs_path)
    phivolcs = pd.read_csv(phivolcs_path)
    usgs_summary = _summary(usgs, "USGS 2025 development dataset")
    phivolcs_summary = _summary(phivolcs, "PHIVOLCS 2020-2026 M5+ catalogue")
    rows = [usgs_summary, phivolcs_summary]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        """# PHIVOLCS and USGS Coverage Comparison

This report compares source-level coverage without merging records. The sources use different catalogue scopes and identifiers, so counts are not treated as equivalent event populations and no cross-source duplicate decisions are made here.

| Measure | USGS 2025 development | PHIVOLCS 2020-2026 M5+ |
|---|---:|---:|
| Records | {u[records]} | {p[records]} |
| Actual date minimum (UTC) | {u[date_min]} | {p[date_min]} |
| Actual date maximum (UTC) | {u[date_max]} | {p[date_max]} |
| Latitude range | {u[latitude_min]:.2f} to {u[latitude_max]:.2f} | {p[latitude_min]:.2f} to {p[latitude_max]:.2f} |
| Longitude range | {u[longitude_min]:.2f} to {u[longitude_max]:.2f} | {p[longitude_min]:.2f} to {p[longitude_max]:.2f} |
| Canonical magnitude range | {u[magnitude_min]:.1f} to {u[magnitude_max]:.1f} | {p[magnitude_min]:.1f} to {p[magnitude_max]:.1f} |
| Records with canonical magnitude >= 5 | {u[magnitude_ge_5]} | {p[magnitude_ge_5]} |
| Unique source identifiers | {u[unique_source_ids]} | {p[unique_source_ids]} |
| Provinces represented after ADM2 assignment | {u[assigned_provinces]} | {p[assigned_provinces]} |

## Interpretation

- USGS contains one historical 2025 development year and a different catalogue query scope.
- PHIVOLCS contains a longer historical period but is restricted to the supplied M5+ catalogue and ends at its actual latest supplied event date.
- The PHIVOLCS source has derived identifiers because the workbook contains no native event ID column.
- The two sources must remain separate imports. This report is a coverage comparison, not a merged catalogue or a duplicate-event reconciliation.
""".format(u=usgs_summary, p=phivolcs_summary),
        encoding="utf-8",
    )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usgs", type=Path, default=DEFAULT_USGS)
    parser.add_argument("--phivolcs", type=Path, default=DEFAULT_PHIVOLCS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(compare_sources(usgs_path=args.usgs, phivolcs_path=args.phivolcs, output_path=args.output))


if __name__ == "__main__":
    main()
