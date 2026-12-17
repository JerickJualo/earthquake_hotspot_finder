# Phase 3 Data Processing Rules

## Source imports

- USGS development source: `accurate_2025_usgs_dataset.csv`, import reference `usgs-2025-development-v1`.
- PHIVOLCS research source: `Earthquake Catalogue of Philippines (2020-2026).xlsx`, import reference `phivolcs-2020-2026-m5plus-v1`.
- Original source files are read-only inputs and are never overwritten.

## Canonical schema

Source-specific fields are mapped into canonical fields in `backend/app/data_pipeline/schema.py`. Original values are retained in the cleaned output as `source__<original_column>` fields for provenance. PHIVOLCS magnitude fields (`Ml`, `Mb`, `Ms`, `Mw`) and intensity reports also have separate canonical fields. The PHIVOLCS adapter uses `Mw`, then `Ms`, then `Mb`, then `Ml` for the selected canonical magnitude while preserving every source scale.

## Validation

The pipelines check required columns, missing values, timestamp parsing, numeric conversion, finite values, coordinate ranges, depth rules, duplicate rows, and source identifiers. PHIVOLCS has no native event ID in the supplied workbook, so it receives a deterministic derived ID with an explicit provenance flag.

Invalid required fields are flagged. The pipeline does not silently replace missing values with zero.

## Geographic processing

- The ADM2 GeoJSON is processed as province-level data.
- Province assignment uses point-in-polygon ray casting against the original Polygon/MultiPolygon coordinates.
- No nearest-province fallback is used.
- Points that do not intersect a province remain `offshore_or_unassigned` when their source description identifies the Philippines.
- Records whose source location description does not identify the Philippines remain retained as `outside_study_scope_candidate` until the final geographic inclusion rule is approved.
- The raw boundary file is not simplified or overwritten.

## Output separation

- Raw inputs: `backend/data/raw/` and `backend/data/boundaries/`
- Processed development output: `backend/data/processed/cleaned_usgs_2025.csv`
- Data-quality report: `backend/data/processed/DATA_QUALITY_REPORT.md`
- Processed PHIVOLCS output: `backend/data/processed/cleaned_phivolcs_2020_2026.csv`
- PHIVOLCS data-quality report: `backend/data/processed/PHIVOLCS_DATA_QUALITY_REPORT.md`

The processed output is a development artifact. It is not a final research dataset and must be regenerated when the source dataset, boundary dataset, or processing rules change.
