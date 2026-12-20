# Phase 10 Final Validation

**Validation date:** 2026-12-17
**Active dashboard dataset:** PHIVOLCS 2020-2026 M5+ catalogue
**Status:** PHIVOLCS onboarding, local PostgreSQL import, and application validation completed; USGS remains separately stored as the provisional development import

## Test matrix

| Area | Command/check | Result |
|---|---|---|
| Backend unit/integration suite | `backend/.venv/Scripts/python.exe -m pytest backend/tests -q` | 10 passed |
| Frontend tests | `cd frontend; npm.cmd test` | 6 passed in 2 files |
| Frontend production build | `cd frontend; npm.cmd run build` | Passed |
| Python compilation | `backend/.venv/Scripts/python.exe -m compileall -q backend/app` | Passed during Phase 7 validation |
| OpenAPI generation | FastAPI `GET /openapi.json` smoke check | HTTP 200; 8 paths |
| API integration | SQLite-seeded TestClient routes | Filters, event detail, summary, provinces, clusters, readiness, and 404 behavior passed |
| Formatting check | `git diff --check` | Passed |

The frontend browser-level smoke check was attempted, but native browser automation approval timed out before a window could be opened. No visual interaction result is claimed from that attempt. The executable frontend tests cover filter editing, submit/reset callbacks, loading-state controls, query serialization, successful API requests, and safe 503 propagation.

## Verified provisional earthquake statistics

The values below were recalculated from `backend/data/processed/cleaned_usgs_2025.csv` using the reusable `calculate_statistics` function. They are not copied from a report by assumption.

- Records: **794**
- UTC coverage: **2025-01-01T18:39:33.615000+00:00** through **2025-12-31T17:30:42.385000+00:00**
- Magnitude mean: **4.568**; median: **4.5**
- Depth mean: **61.742 km**
- Unique assigned provinces: **37**
- Geographic assignment counts: **120 assigned**, **652 offshore/unassigned**, **22 outside-study-scope candidates**
- Peak month: **2025-10**, with **234 records**
- Source names: **USGS** only
- Source network: **`us`** only
- Unique source event IDs: **794**

These remain historical, provisional USGS development statistics.

## Verified PHIVOLCS onboarding results

The PHIVOLCS adapter produced 557 retained records covering 2020-01-05 through 2026-09-01 UTC. ADM2 assignment produced 57 province-assigned records and 500 offshore/unassigned records. The selected canonical magnitude uses `Mw`, then `Ms`, then `Mb`, then `Ml`, while preserving every source scale and the intensity-report text. One below-stated-threshold record was retained and flagged for review.

The PHIVOLCS database import completed under `phivolcs-2020-2026-m5plus-v1` with 557 events and 557 cluster assignments. The USGS import remains separate with 794 events and 772 cluster assignments.

## Attribution and disclaimer review

- The active source dataset is identified in the UI and documentation as the supplied PHIVOLCS 2020-2026 M5+ catalogue; the USGS 2025 dataset is labelled separately as provisional development data.
- The geographic layer is identified as `geoBoundaries-PHL-ADM2.geojson` and described as ADM2/province-level input.
- The UI links to the USGS Earthquake Catalog, geoBoundaries, and PHIVOLCS websites.
- The UI states that the results do not predict earthquakes or measure hazard.
- The UI states that clusters are descriptive groupings, not rankings or final hazard conclusions.
- The dataset transition policy states that PHIVOLCS must be independently inspected and that USGS/PHIVOLCS records must not be automatically merged.
- The dashboard default import is PHIVOLCS and requests carry its import ID so USGS and PHIVOLCS records are not mixed in analytical views.
- The focused dashboard validation is recorded in [PHIVOLCS_DASHBOARD_VALIDATION.md](PHIVOLCS_DASHBOARD_VALIDATION.md), including scope confirmation, live endpoint checks, and the separate-source policy.

## Experimental forecasting validation

The separate monthly-count forecasting workflow was run against the cleaned PHIVOLCS dataset. It analyzed 556 strict M5+ records across 81 monthly observations, compared historical-average, previous-period, seasonal-naive, Poisson, and Negative Binomial methods using 57 rolling one-step test origins, and currently recommends the historical average because it has the lowest reported error scores under the selection rule. The Experimental Forecast page allows all three main outputs—Historical Average, Poisson Regression, and Negative Binomial Regression—to be inspected while preserving the recommendation label. These results are dataset-relative experimental count forecasts, not earthquake predictions, warnings, or hazard conclusions. Details are in [FORECASTING_METHODS.md](FORECASTING_METHODS.md), [FORECAST_API.md](FORECAST_API.md), and `forecast_phivolcs/FORECASTING_FINDINGS.md`.

## Known release limitations

1. PostgreSQL credentials were not guessed or stored. The configured local database was migrated, imported, and verified through `/api/v1/system/ready`.
2. The dashboard uses historical dataset-relative filters. It must not be described as current monitoring.
3. The map uses OpenStreetMap tiles for context and API-returned points; it is not a legal boundary or hazard map.
4. The USGS catalogue's original query parameters are not present in the downloaded CSV, so the observed magnitude/date coverage is documented as observed file coverage.
5. The supplied PHIVOLCS catalogue is still subject to the source provider's recalculation note and is not a complete 2026 calendar-year catalogue.

## Release decision

The project is locally runnable and documented. The PHIVOLCS source is imported as the active dashboard dataset, while all findings remain descriptive and provisional pending any future source revision or broader catalogue release.
