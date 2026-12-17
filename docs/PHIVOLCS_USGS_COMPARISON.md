# PHIVOLCS and USGS Coverage Comparison

This report compares source-level coverage without merging records. The sources use different catalogue scopes and identifiers, so counts are not treated as equivalent event populations and no cross-source duplicate decisions are made here.

| Measure | USGS 2025 development | PHIVOLCS 2020-2026 M5+ |
|---|---:|---:|
| Records | 794 | 557 |
| Actual date minimum (UTC) | 2025-01-01T18:39:33.615000+00:00 | 2020-01-05T18:58:50+00:00 |
| Actual date maximum (UTC) | 2025-12-31T17:30:42.385000+00:00 | 2026-09-01T13:22:28+00:00 |
| Latitude range | 4.02 to 21.96 | 2.09 to 21.85 |
| Longitude range | 116.78 to 127.93 | 118.41 to 129.77 |
| Canonical magnitude range | 4.0 to 7.4 | 4.8 to 7.8 |
| Records with canonical magnitude >= 5 | 94 | 556 |
| Unique source identifiers | 794 | 557 |
| Provinces represented after ADM2 assignment | 37 | 24 |

## Interpretation

- USGS contains one historical 2025 development year and a different catalogue query scope.
- PHIVOLCS contains a longer historical period but is restricted to the supplied M5+ catalogue and ends at its actual latest supplied event date.
- The PHIVOLCS source has derived identifiers because the workbook contains no native event ID column.
- The two sources must remain separate imports. This report is a coverage comparison, not a merged catalogue or a duplicate-event reconciliation.
