"""Run the PHIVOLCS Excel loading, validation, cleaning, and ADM2 pipeline."""

from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from app.data_pipeline.cleaning import clean_phivolcs_data
from app.data_pipeline.geographic_processing import assign_adm2_provinces
from app.data_pipeline.loader import load_phivolcs_xlsx
from app.data_pipeline.validation import validate_phivolcs_frame


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PHIVOLCS = PROJECT_ROOT / "backend/data/raw/phivolcs/Earthquake Catalogue of Philippines (2020-2026).xlsx"
DEFAULT_ADM2 = PROJECT_ROOT / "backend/data/boundaries/geoBoundaries-PHL-ADM2.geojson"
DEFAULT_OUTPUT = PROJECT_ROOT / "backend/data/processed"
PHIVOLCS_IMPORT_ID = "phivolcs-2020-2026-m5plus-v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _markdown_report(
    *,
    source_path: Path,
    boundary_path: Path,
    source_validation: dict,
    cleaning_report: dict,
    geographic_report: dict,
    output_path: Path,
    output_rows: int,
    output_columns: int,
) -> str:
    errors = ", ".join(source_validation["validation_errors"]) or "None"
    magnitude_missing = source_validation["missing_value_counts"].get("Ml", 0)
    return f"""# PHIVOLCS Data Quality Report

**Generated:** {datetime.now(timezone.utc).isoformat()}  
**Source dataset:** `{source_path.name}`  
**Source SHA-256:** `{_sha256(source_path)}`  
**Boundary dataset:** `{boundary_path.name}`  
**Import ID:** `{PHIVOLCS_IMPORT_ID}`  
**Output:** `{output_path.name}`

## Source scope

The PHIVOLCS response describes this as a catalogue of events with magnitude 5.0 and above, at all depths, within 2-22 degrees north and 112-133 degrees east. The source states that parameters remain subject to recalculation. The actual inspected file ends on the latest event date shown below and is not a complete calendar-year 2026 catalogue.

## Source validation

- Input event rows: **{source_validation['row_count']}**
- Input columns: **{source_validation['column_count']}**
- Event coverage (UTC/GMT): **{source_validation['event_date_min']}** to **{source_validation['event_date_max']}**
- Duplicate complete rows: **{source_validation['duplicate_full_rows']}**
- Duplicate timestamp/coordinate/depth rows: **{source_validation['duplicate_composite_event_rows']}**
- Missing values: **{sum(source_validation['missing_value_counts'].values())}** across source columns
- Missing all magnitude scales: **{source_validation['missing_magnitude_count']}**
- Rows below the stated M5+ threshold: **{source_validation['below_source_threshold_count']}**; retained for provenance review
- Invalid or missing timestamps: **{source_validation['invalid_timestamp_count']}**
- Non-positive depths: **{source_validation['nonpositive_depth_count']}**
- Validation errors: **{errors}**

## Cleaning decisions

- Rows retained: **{cleaning_report['retained_rows']}**
- Rows dropped: **{cleaning_report['dropped_rows']}**
- Invalid required-field rows: **{cleaning_report['invalid_required_field_rows']}**
- Derived source IDs: **{cleaning_report['derived_source_event_id_rows']}**
- Below-threshold rows retained: **{cleaning_report['below_source_threshold_rows']}**
- Decision: {cleaning_report['decision']}

The canonical magnitude uses the first available scale in this documented order: `Mw`, then `Ms`, then `Mb`, then `Ml`. Every source magnitude field remains separately available in the cleaned dataset and database. This precedence is a representation rule, not a claim that different magnitude scales are interchangeable.

## Canonical output

- Output rows: **{output_rows}**
- Output columns: **{output_columns}**
- Original source values: retained as `source__<column>` fields
- Source event IDs: deterministic derived identifiers because the workbook contains no native event ID column
- Time handling: source GMT values are stored as UTC; no additional eight-hour conversion was applied

## ADM2 geographic processing

- Boundary features: **{geographic_report['boundary_feature_count']}**
- Boundary administrative types: `{', '.join(geographic_report['boundary_shape_types'])}`
- Geometry types: `{', '.join(geographic_report['boundary_geometry_types'])}`
- Province-assigned rows: **{geographic_report['assigned_rows']}**
- Offshore/unassigned rows: **{geographic_report['unassigned_rows']}**
- Outside-study-scope candidates: **{geographic_report['outside_study_scope_candidates']}**
- Multiple polygon matches requiring review: **{geographic_report['multiple_polygon_matches']}**
- Geographic policy: {geographic_report['policy']}

## Interpretation

This is a separate PHIVOLCS source import. It must not be automatically merged with the USGS development import. EDA, clustering, API checks, and frontend labels must identify this result as PHIVOLCS M5+ catalogue analysis, with the actual observed date range shown to users.
"""


def run_phivolcs_pipeline(
    *,
    phivolcs_path: Path = DEFAULT_PHIVOLCS,
    boundary_path: Path = DEFAULT_ADM2,
    output_dir: Path = DEFAULT_OUTPUT,
) -> tuple[Path, Path]:
    """Run PHIVOLCS loading, validation, cleaning, geographic assignment, and export."""

    output_dir.mkdir(parents=True, exist_ok=True)
    source_frame = load_phivolcs_xlsx(phivolcs_path)
    validation_report = validate_phivolcs_frame(source_frame)
    cleaned, cleaning_report = clean_phivolcs_data(
        source_frame,
        source_name="PHIVOLCS",
        import_id=PHIVOLCS_IMPORT_ID,
    )
    processed, geographic_report = assign_adm2_provinces(cleaned, boundary_path)

    output_csv = output_dir / "cleaned_phivolcs_2020_2026.csv"
    output_report = output_dir / "PHIVOLCS_DATA_QUALITY_REPORT.md"
    processed.to_csv(output_csv, index=False)
    output_report.write_text(
        _markdown_report(
            source_path=phivolcs_path,
            boundary_path=boundary_path,
            source_validation=validation_report,
            cleaning_report=cleaning_report,
            geographic_report=geographic_report,
            output_path=output_csv,
            output_rows=len(processed),
            output_columns=len(processed.columns),
        ),
        encoding="utf-8",
    )
    return output_csv, output_report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phivolcs", type=Path, default=DEFAULT_PHIVOLCS)
    parser.add_argument("--boundaries", type=Path, default=DEFAULT_ADM2)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output_csv, output_report = run_phivolcs_pipeline(
        phivolcs_path=args.phivolcs,
        boundary_path=args.boundaries,
        output_dir=args.output_dir,
    )
    print(f"Created: {output_csv}")
    print(f"Created: {output_report}")


if __name__ == "__main__":
    main()
