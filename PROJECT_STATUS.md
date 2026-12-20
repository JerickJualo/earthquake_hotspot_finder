# Project Status

**Last updated:** 2026-12-17
**Current phase:** Phase 11 - Predictive-model phase and Experimental Forecast feature complete
**Frontend development:** Introduction landing page, Map Dashboard, Experimental Forecast page, and production build verified
**Database status:** Local PostgreSQL migration, separate USGS/PHIVOLCS imports, and verification completed successfully

## Authoritative dataset policy

The PHIVOLCS 2020-2026 M5+ catalogue is the active research-source dashboard dataset after independent inspection, validation, ADM2 processing, and controlled import. The USGS 2025 dataset remains an isolated provisional development/comparison dataset.

The project must preserve raw files, processed datasets, database imports, source names, source event IDs, and dataset provenance. It must use a canonical source-independent earthquake schema, avoid automatic USGS/PHIVOLCS merging, and provide a controlled replacement and re-import procedure. USGS-derived statistics, rankings, and K-Means clusters must be labelled provisional development results rather than final research conclusions.

See [DATASET_TRANSITION_POLICY.md](docs/DATASET_TRANSITION_POLICY.md) for the complete policy.

## Current active datasets

- USGS: `backend/data/raw/usgs/accurate_2025_usgs_dataset.csv`
- PHIVOLCS: `backend/data/raw/phivolcs/Earthquake Catalogue of Philippines (2020-2026).xlsx`
- Boundaries: `backend/data/boundaries/geoBoundaries-PHL-ADM2.geojson`
- Current audit reports: `docs/PHIVOLCS_DATA_INSPECTION_REPORT.md`, `docs/PHIVOLCS_DATA_DICTIONARY.md`, and `docs/PHIVOLCS_USGS_COMPARISON.md`

## Final dataset policy decision

PHIVOLCS and USGS remain separate source imports. The application does not merge or deduplicate their event records automatically. The dashboard explicitly requests `phivolcs-2020-2026-m5plus-v1`; the USGS import remains available through its own import ID. Any future reconciliation requires a separately approved matching rule, review report, and controlled re-import.

## Completed

- Created the initial backend, frontend, data, and documentation directories.
- Preserved the original USGS and geoBoundaries files in the workspace.
- Created a project-local Python virtual environment at `backend/.venv/`.
- Installed and verified the data-science, geospatial, backend, database, and testing dependencies.
- Inspected the USGS CSV structure and quality.
- Inspected the geoBoundaries file metadata, attributes, administrative level, geometry types, and extent.
- Created `docs/DATA_INSPECTION_REPORT.md`.
- Created `docs/DATA_DICTIONARY.md`.
- Created the FastAPI backend skeleton with `/` and `/health` endpoints.
- Created environment-driven PostgreSQL and CORS configuration.
- Created the React/Vite frontend skeleton and frontend API helper.
- Created `.env.example`, `README.md`, and `docs/SETUP.md`.
- Installed frontend dependencies and generated `frontend/package-lock.json`.
- Verified the backend test suite: 1 test passed.
- Verified the running backend health endpoint: HTTP 200.
- Verified the frontend production build: successful Vite build.
- Implemented source-independent canonical schema mapping with preserved `source__...` raw fields.
- Implemented USGS loading, validation, cleaning, provenance, and explicit quality flags.
- Implemented memory-conscious streaming ADM2 Polygon/MultiPolygon province assignment for the 444 MB boundary file.
- Generated the cleaned development dataset and Phase 3 quality report.
- Added data-pipeline unit tests; all 3 tests pass.
- Added JupyterLab and Matplotlib to the project environment for reproducible EDA.
- Created and executed the Phase 4 EDA notebook with descriptive statistics and six figures.
- Documented EDA methods, findings, and interpretation limitations.
- Implemented reusable projected-coordinate geographical K-Means service.
- Evaluated K=2 through K=8 with inertia, silhouette, Calinski-Harabasz, and Davies-Bouldin metrics.
- Generated cluster labels, summaries, metadata, visualizations, and clustering documentation.
- Added clustering edge-case tests.
- Designed the provenance-safe PostgreSQL schema with import, event, cluster-run, and assignment tables.
- Added the initial Alembic migration and SQLAlchemy models.
- Implemented controlled processed-data import, idempotency, replacement protection, and verification commands.
- Added SQLite-backed database integration tests; PostgreSQL migration SQL was validated offline.
- Implemented shared FastAPI filter validation and SQLAlchemy query construction.
- Implemented database-backed earthquake, summary, province-activity, cluster-analysis, and readiness endpoints.
- Integrated the existing Python EDA and scikit-learn clustering services without duplicating analytics logic.
- Added safe 404, 422, and 503 error handling that does not expose database credentials or connection details.
- Added API endpoint tests using an isolated SQLite database; all 9 backend tests pass.
- Built the responsive React dashboard with shared filters, summary cards, charts, coordinate map, cluster summaries, and provincial rankings.
- Added source references, scientific disclaimer, provisional-data labeling, loading states, and database-unavailable error handling.
- Added the PHIVOLCS workbook inspection report and data dictionary without modifying the original source file.
- Implemented the PHIVOLCS Excel loader, validation, canonical mapping, deterministic derived IDs, separate magnitude fields, intensity preservation, and ADM2 assignment.
- Generated `backend/data/processed/cleaned_phivolcs_2020_2026.csv` and `backend/data/processed/PHIVOLCS_DATA_QUALITY_REPORT.md`.
- Generated independent PHIVOLCS EDA and K-Means outputs under `docs/eda_phivolcs/` and `docs/clustering_phivolcs/`.
- Added a source-level USGS/PHIVOLCS coverage comparison without merging event records.
- Applied the PHIVOLCS database migration and imported 557 PHIVOLCS events with 557 separate cluster assignments under `phivolcs-2020-2026-m5plus-v1`.
- Updated the dashboard default import and source labels to the PHIVOLCS M5+ catalogue while retaining the USGS import separately.
- Completed the PHIVOLCS dashboard validation pass for scope, API-backed map/province/chart/cluster data, source labels, disclaimers, and dataset separation. See [PHIVOLCS_DASHBOARD_VALIDATION.md](docs/PHIVOLCS_DASHBOARD_VALIDATION.md).
- Defined and implemented the experimental monthly PHIVOLCS M5+ count-forecasting workflow with historical-mean, previous-period, seasonal-naive, Poisson, and overdispersion-checked Negative Binomial comparison. Province-level prediction remains intentionally unsupported. See [FORECASTING_METHODS.md](docs/FORECASTING_METHODS.md).
- Added the formal predictive-model phase definition, locked target/period/metrics/limitations, source/import safeguards, input hashing, and acceptance checklist in [PREDICTIVE_MODEL_PHASE.md](docs/PREDICTIVE_MODEL_PHASE.md).
- Completed the Order 1-4 scope/data-sufficiency/target/baseline audit. Only Philippines-wide monthly forecasting is approved for the initial interface; the audit and baseline artifacts are under `docs/forecast_phivolcs/`.
- Completed Orders 5-8: Poisson and overdispersion-justified Negative Binomial comparison, rolling metrics and coverage checks, availability rules, uncertainty ranges, historical baselines, provenance metadata, and scientific disclaimers. The safe selected output currently uses the historical-mean baseline because neither candidate consistently beats it.
- Completed Orders 9-12: added the PHIVOLCS-only forecast API with monthly and controlled yearly output, strict unsupported/sparse-data rejection, a separate Experimental Forecast frontend page, forecast comparison chart/table, source labels, reset and error states, focused backend/frontend tests, and final forecast research documentation.
- Added model inspection controls: users can display Historical Average, Poisson Regression, or Negative Binomial Regression forecasts, while the API continues to identify and preserve the currently recommended method based on historical evaluation.
- Added a beginner-friendly interface pass: plain-language filters and map labels, an expandable dashboard guide, explanations for location groups and count ranges, and optional technical forecast terminology.
- Added the detailed beginner and presentation guide in [BEGINNER_SYSTEM_GUIDE.md](docs/BEGINNER_SYSTEM_GUIDE.md), covering the system purpose, datasets, processing pipeline, machine-learning methods, forecast result, limitations, advantages, disadvantages, and presentation script.
- Extended the summary API response to preserve chart-ready magnitude, depth, and province distributions.
- Verified the frontend production build with Vite.
- Added Leaflet and React-Leaflet for the geographic map with clustered event popups.
- Added Recharts for monthly, magnitude, and depth distributions.
- Implemented and source-reviewed synchronized dashboard requests and reset behavior for the dataset-relative default range.
- Split mapping and chart vendor bundles for a cleaner production build.
- Refined the dashboard into a map-first workspace with side-peek controls so secondary visuals open without reflowing the Spatial View.
- Added an introduction landing page and a dedicated Map Dashboard navigation state.
- Made the Map Dashboard portrait-oriented with a Philippines-constrained Leaflet view and magnitude-aware, metadata-rich event popups.
- Kept secondary visuals in absolute side peeks so opening them does not move or resize the map canvas.
- Added executable frontend tests for API query serialization, safe API errors, filter edits, submit/reset callbacks, and loading states.
- Re-ran the backend suite, frontend suite, frontend production build, integration route checks, and repository whitespace validation.
- Recalculated and cross-checked the provisional USGS 2025 statistics from the cleaned dataset.
- Reviewed source attribution, scientific disclaimers, historical-date labeling, and PHIVOLCS transition safeguards.
- Finalized the README, architecture documentation, final validation report, and project status.

## Previous baseline audit findings

- The USGS dataset contains 612 records covering 2025.
- The USGS file has no missing values, duplicate complete rows, duplicate event IDs, invalid timestamps, or basic coordinate-range violations.
- All USGS location descriptions contain “Philippines,” but 227 coordinates lie east of the downloaded boundary layer's overall eastern extent. These should be treated as potential offshore events, not automatically discarded.
- The geoBoundaries file contains 17 `ADM1` features representing Philippine regions, not provinces.
- Provincial assignment and province ranking require an inspected ADM2/province boundary dataset.

## Current replacement-dataset findings

- The active USGS file contains 794 records covering 2025-01-01 through 2025-12-31 UTC.
- The active USGS file has no missing values, duplicate event IDs, invalid timestamps, or basic coordinate-range violations.
- 772 records mention the Philippines in the location description; 22 are labelled as Taiwan, Indonesia, or Malaysia.
- The active geoBoundaries file contains 86 ADM2 province features and is appropriate for province-level point-in-polygon assignment.
- Offshore events and nearby-country events must be handled through explicit, documented spatial-scope rules.

## Phase 3 result

The Phase 3 pipeline is operational. Run it from `backend/` with:

```powershell
.\.venv\Scripts\python.exe -m app.data_pipeline.run_pipeline
```

The generated development artifacts are:

- `backend/data/processed/cleaned_usgs_2025.csv`
- `backend/data/processed/DATA_QUALITY_REPORT.md`

The current run retained all 794 source records, found no required-field validation failures, assigned 120 records to 37 ADM2 provinces, marked 652 Philippine-labelled records as offshore/unassigned, and retained 22 nearby-country candidates for explicit review. These are provisional development-data results, not final research conclusions.

## Phase 4 result

The EDA is complete for the current USGS development dataset. It reports basic numeric summaries, magnitude and depth distributions, monthly activity, coordinate distribution, geographic assignment status, and province-level activity. The October 2025 count is the highest monthly count at 234 records; this descriptive result must not be interpreted as a forecast or a final hazard conclusion.

Artifacts:

- `backend/notebooks/phase4_eda_usgs_2025.ipynb`
- `docs/EDA_METHODS.md`
- `docs/eda/EDA_FINDINGS.md`
- `docs/eda/statistics/`
- `docs/eda/figures/`

## Phase 5 result

The clustering service is operational. The default run uses 772 in-scope records, excludes 22 nearby-country candidates by explicit status, selects K=2 using the highest silhouette score (0.6716), and writes the clustered development output and evaluation artifacts. Cluster labels describe geographic partitions only; they are not hotspot rankings or predictions.

Artifacts:

- `backend/app/services/clustering_service.py`
- `backend/data/processed/clustered_usgs_2025.csv`
- `docs/CLUSTERING_METHODS.md`
- `docs/clustering/CLUSTERING_FINDINGS.md`
- `docs/clustering/cluster_evaluation.csv`
- `docs/clustering/cluster_summaries.csv`
- `docs/clustering/figures/`

## Phase 6 result

The database implementation is complete. The migration creates four tables with foreign keys, uniqueness protection, and query indexes. The current local PostgreSQL database contains separate USGS and PHIVOLCS imports; PHIVOLCS has 557 events and 557 cluster assignments, while USGS has 794 events and 772 cluster assignments.

See [DATABASE.md](docs/DATABASE.md) for the safe setup and verification procedure.

## Phase 7 result

The FastAPI backend is operational at the application-code level. The shared filter dependency supports source/import, date, magnitude, depth, province, geographic-status, and cluster filters. Analytics routes reuse the Phase 4 statistics and Phase 5 K-Means services. The API contract and local verification instructions are documented in [API.md](docs/API.md).

The API tests use isolated SQLite and do not modify the original downloaded files. Live PostgreSQL readiness, both source imports, and API-backed PHIVOLCS checks have been verified locally; credentials remain local-only.

## Phase 8 result

The React dashboard is operational at the application-code level. It loads the Phase 7 API, keeps filter state in one place, renders server-derived statistics, plots returned event coordinates and cluster labels, and responds to narrow screens. When the API or database is unavailable, the interface explains the condition without fabricating statistics.

The production bundle was verified with `npm.cmd run build`. The frontend now defaults to the separately imported PHIVOLCS catalogue, while the USGS view remains isolated and provisional; the original downloaded files were not modified.

## Phase 9 result

The React and FastAPI integration is complete at the application-code level. Leaflet renders API-returned coordinates with popups and map controls; Recharts renders API-derived distributions; one applied filter object drives all event and analytics requests; and reset restores the default 2025 range. The frontend API base URL can be configured through `frontend/.env.example`.

Verification passed through the production build, backend regression suite, live local PostgreSQL checks, and direct frontend/API endpoint checks. A native browser smoke check was attempted separately, but the computer-use approval timed out before a browser window could be opened; no visual interaction result is claimed from that attempt.

## Phase 10 result

The project is locally runnable and documented. The backend suite passes 10 tests plus forecasting tests, the frontend suite passes 6 tests in 2 files, the Vite production build passes, the FastAPI SQLite integration checks pass, and the PHIVOLCS dashboard and forecast outputs were independently checked. Final architecture and validation details are in [ARCHITECTURE.md](docs/ARCHITECTURE.md) and [FINAL_VALIDATION.md](docs/FINAL_VALIDATION.md).

The remaining research limitation is methodological: the experimental monthly count forecast is not a prediction or warning system, and province-level prediction is not supported by the current sparse assigned sample.

## Historical Phase 2 result

The development environments were prepared before the data-processing and database phases. PostgreSQL connection configuration was present at that time; schema, migrations, and import were implemented in later phases.

## Dataset transition requirements to carry into later phases

- Build source adapters and canonical schema mapping rather than hardcoding USGS columns.
- Add dataset version/import references and duplicate-protection checks.
- Keep a controlled dataset replacement path for PHIVOLCS.
- Support historical dataset-relative date filters during development and label them clearly.
- Rerun analyses, clustering, API checks, frontend data checks, and relevant tests after final-data import.

## Jupyter Notebook decision

Jupyter Notebook is approved for effective and appropriate use in this project, especially for:

- Dataset inspection and exploratory data analysis
- Tables, charts, and geographic visual checks
- Testing analytical ideas on small, documented steps
- Beginner-friendly explanations of calculations and clustering
- Reproducible demonstrations using the cleaned development dataset

Reusable production logic should remain in Python modules or services. Notebooks should call those reusable functions rather than becoming the only location of data-cleaning or backend logic. Store notebooks in `backend/notebooks/`, keep raw files read-only, and clearly label generated figures and exploratory results.

## Current limitations and next actions

1. Review the Experimental Forecast page and its limitations before demonstrating results.
2. If PHIVOLCS issues a revised catalogue, rerun the adapter, strict M5+ monthly series, forecast evaluation, API checks, and frontend validation.
3. Do not enable weekly, region, province, or city forecasts without a new sufficiency audit and time-ordered evaluation.

