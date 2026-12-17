# PHIVOLCS Earthquake Catalogue Inspection Report

**Inspection status:** Initial read-only inspection complete  
**Source:** PHIVOLCS SOEPD response and supplied workbook  
**Workbook:** `backend/data/raw/phivolcs/Earthquake Catalogue of Philippines (2020-2026).xlsx`  
**SHA-256:** `768E94513FFA0C25917E0838B1BE99E16F262AFCC7F4BBA5159770C7F8A262D0`

## Important interpretation

This is not a complete all-magnitude earthquake catalogue. The PHIVOLCS letter states that the file lists events with magnitude **5.0 and above**, at all depths, inside the requested geographic window. The source also states that parameters may be recalculated after ongoing consolidation and review.

The supplied seismicity map is a visual reference image. The Excel workbook is the machine-readable source for processing. The image should not be used as a substitute for event coordinates or magnitudes.

## Workbook structure

- One visible worksheet: `2020-2026`
- One 14-column event table
- Two descriptive rows below the column headings identify the RF and PEIS intensity scales; they are not earthquake records.
- 557 earthquake records were identified after excluding those descriptive rows.
- No formulas were found in the workbook.
- The workbook metadata identifies `PHIVOLCS` as the creator.

## Actual coverage

| Measure | Observed value |
|---|---|
| Event records | 557 |
| Years represented | 2020 through 2026 |
| Earliest event | 2020-01-05 18:58:50 UTC |
| Latest event | 2026-09-01 13:22:28 UTC |
| 2026 coverage | January 1 through September 1 in the supplied file, not the complete calendar year |
| Latitude range | 2.09 to 21.85 degrees north |
| Longitude range | 118.41 to 129.77 degrees east |
| Depth range | 1 to 686 km |

The letter's broad `2020 to 2026` label should therefore be displayed together with the actual observed end date. It must not be presented as a complete 2026 catalogue.

## Quality checks

- All 557 event rows have numeric year, month, day, hour, minute, second, latitude, longitude, and depth values.
- All 557 timestamps parsed successfully when interpreted as GMT/UTC.
- No event coordinates fell outside the source request window of 2-22 degrees north and 112-133 degrees east.
- No zero or negative depths were found.
- No duplicate events were found using the composite of UTC components, coordinates, and depth.
- 91 records have no intensity report in the workbook. This is missing optional descriptive information, not a reason to discard the event.

## Magnitude fields

The workbook contains separate magnitude scales rather than one universal magnitude field:

- `Ml`: 0 populated; 557 missing
- `Mb`: 0 populated; 557 missing
- `Ms`: 101 populated; 456 missing
- `Mw`: 478 populated; 79 missing
- 22 records contain both `Ms` and `Mw`.

The maximum value among the available magnitude columns ranges from 4.8 to 7.8. One supplied record has only `Mw = 4.8`, even though the source description says the catalogue is magnitude 5.0 and above. It must be retained for provenance and flagged for review; it must not be silently removed.

This inspection does not treat the largest value across magnitude scales as a scientifically preferred magnitude. The processing policy should select a documented preferred scale, preserve all source magnitude fields, and retain the selected `magnitude_type`.

## Compatibility with the project

The PHIVOLCS workbook is compatible with the existing geographical workflow because it provides decimal-degree latitude and longitude and explicitly identifies WGS84 coordinates. The existing ADM2 layer can be used for point-in-polygon provincial assignments.

Important differences from the current USGS development data:

1. PHIVOLCS covers 2020-2026 but only events included by its magnitude threshold and supplied through September 1, 2026.
2. PHIVOLCS provides no native event identifier column in the inspected table.
3. PHIVOLCS provides multiple magnitude scales and intensity text, while the current canonical pipeline was originally built around USGS fields.
4. The source geographic window includes offshore and nearby-area events; ADM2 polygons will not assign every event to a province.

## Recommended transition decision

Do not merge this workbook automatically with USGS. Onboarding should proceed as a separate PHIVOLCS import, for example `phivolcs-2020-2026-m5plus-v1`, while the existing USGS import remains available as the provisional development import.

The implementation completed the following controlled onboarding steps:

1. Build a PHIVOLCS-specific source adapter without modifying the workbook.
2. Create deterministic derived identifiers from the source fields, clearly labelled as derived because no native event ID was supplied.
3. Map the date/time, coordinates, depth, all magnitude fields, and intensity reports into the canonical schema.
4. Validate the one below-threshold record and document the source's possible rounding or recalculation explanation.
5. Run ADM2 province assignment and preserve offshore/unassigned statuses.
6. Generate a separate cleaned PHIVOLCS dataset and quality report.
7. Compare PHIVOLCS and USGS coverage without merging them.
8. Re-run EDA, K-Means, API results, and frontend source labels after the controlled import.

The completed outputs are documented in `backend/data/processed/`, `docs/PHIVOLCS_USGS_COMPARISON.md`, `docs/eda_phivolcs/`, and `docs/clustering_phivolcs/`. The database import uses `phivolcs-2020-2026-m5plus-v1`; the USGS import remains separate.

No original PHIVOLCS file was modified during this inspection.
