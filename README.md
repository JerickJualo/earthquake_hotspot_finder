# Earthquake Hotspot Finder

A web-based geospatial analytics system for exploring Philippine earthquake records. The project uses a Python/FastAPI backend and a React/Vite frontend. It is an analytical application, not an earthquake prediction system.

## Current status

Phase 1 dataset auditing is complete. The original source inspections are documented in:

- `docs/DATA_INSPECTION_REPORT_CURRENT.md`
- `docs/DATA_DICTIONARY_CURRENT.md`

The active PHIVOLCS source inspection and dashboard validation are documented in `docs/PHIVOLCS_DATA_INSPECTION_REPORT.md`, `docs/PHIVOLCS_DATA_DICTIONARY.md`, and `docs/PHIVOLCS_DASHBOARD_VALIDATION.md`.

Phase 2 now provides a minimal backend, frontend, local environment configuration, and development verification commands.

Phase 3 now provides the source-independent data pipeline, canonical mapping, validation, cleaning, streaming ADM2 province assignment, cleaned development output, and a data-quality report.

Phase 4 now provides a reproducible Jupyter EDA notebook, descriptive statistics, six exploratory figures, and documented interpretation limits. The results are provisional USGS development findings.

Phase 5 now provides a reusable geographical K-Means service, projected-coordinate preparation, candidate-K evaluation, cluster summaries, edge-case tests, and cluster visualizations. The clusters are descriptive spatial groupings, not predictions or final hazard conclusions.

Phase 6 now provides the PostgreSQL schema, Alembic migration, SQLAlchemy models, controlled processed-data importer, indexes, and verification command. PostgreSQL credentials remain local-only in `.env`.

Phase 7 now provides database-backed FastAPI endpoints for earthquake records, shared filtering, descriptive summaries, province activity, on-demand K-Means analysis, readiness checks, safe error handling, and backend tests. See [the API documentation](docs/API.md).

Phase 8 now provides the responsive React dashboard: shared filters, summary cards, server-derived charts, a map-first Spatial View, side-peek analytical panels, provincial rankings, source references, and scientific disclaimers.

Phase 9 now connects the dashboard to FastAPI through one shared filter state, uses Leaflet for the geographic view and Recharts for analytical charts, and verifies the frontend production integration. Copy `frontend/.env.example` to `frontend/.env` only when the API is running at a non-default URL.

Phase 10 finalizes the test and documentation workflow. Backend tests, frontend tests, production build, API integration checks, provisional-statistics verification, source attribution review, and scientific-disclaimer review are documented in [FINAL_VALIDATION.md](docs/FINAL_VALIDATION.md). The system architecture is documented in [ARCHITECTURE.md](docs/ARCHITECTURE.md).

The PHIVOLCS onboarding pathway is now implemented. The PHIVOLCS workbook is loaded through a separate Excel adapter, validated, mapped to the canonical schema, assigned to ADM2 provinces, analyzed independently, clustered independently, and imported under `phivolcs-2020-2026-m5plus-v1`. The frontend defaults to that import through `frontend/.env.example`; the USGS import remains stored separately.

The PHIVOLCS results are still descriptive historical catalogue results, not earthquake predictions or hazard conclusions. The supplied PHIVOLCS parameters may be recalculated and the file ends on September 1, 2026. The application keeps source provenance, canonical schema mapping, raw/processed/imported data separation, and controlled dataset replacement independent of any one provider.

The predictive-model phase is now formally defined separately from K-Means: forecast strict PHIVOLCS M5+ catalogue record counts by month using simple baselines, Poisson regression, and an overdispersion-checked Negative Binomial comparison. The target, forecast period, evaluation protocol, provenance safeguards, and limitations are recorded in [PREDICTIVE_MODEL_PHASE.md](docs/PREDICTIVE_MODEL_PHASE.md). These are dataset-relative count forecasts, not earthquake predictions or warnings. See [FORECASTING_METHODS.md](docs/FORECASTING_METHODS.md) and [forecast findings](docs/forecast_phivolcs/FORECASTING_FINDINGS.md).

The forecasting control gate is also documented in [SCOPE_AUDIT.md](docs/forecast_phivolcs/SCOPE_AUDIT.md). The initial supported controls are Philippines-wide monthly forecasts and controlled yearly aggregates; weekly, region, province, and city controls are deferred until they pass a new sufficiency and evaluation review.

Orders 9-12 are now implemented: `GET /api/v1/analytics/forecast` provides safe PHIVOLCS-only monthly forecasts and controlled yearly aggregates, while the separate `Experimental Forecast` page provides area, time-scale, and model controls; comparison metrics for Historical Average, Poisson Regression, and Negative Binomial Regression; uncertainty ranges; model explanations; and limitations. Unsupported geography, weekly requests, non-PHIVOLCS imports, invalid model values, missing imports, and insufficient series are rejected. See [FORECAST_API.md](docs/FORECAST_API.md) and [EXPERIMENTAL_FORECAST_FEATURE.md](docs/EXPERIMENTAL_FORECAST_FEATURE.md).

The interface is designed for beginners: the dashboard includes an expandable plain-language guide, technical terms are explained beside the visuals, and advanced model names are kept in an optional technical section.

For a complete beginner-friendly explanation and presentation guide, see [BEGINNER_SYSTEM_GUIDE.md](docs/BEGINNER_SYSTEM_GUIDE.md).

## Technology foundation

- Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL
- Pandas, NumPy, GeoPandas, Shapely, PyProj, scikit-learn
- React, Vite, JavaScript, Leaflet, React-Leaflet, Recharts

## Local setup

1. Copy `.env.example` to `.env`.
2. Replace `CHANGE_ME` in `DATABASE_URL` with the local PostgreSQL password. Do not commit `.env`.
3. Activate the backend environment:

   ```powershell
   .\backend\.venv\Scripts\Activate.ps1
   ```

4. Start the backend from the project root:

   ```powershell
   uvicorn app.main:app --app-dir backend --reload
   ```

5. In a second terminal, start the frontend:

   ```powershell
   cd frontend
   npm.cmd run dev
   ```

   The frontend defaults to `http://localhost:8000` for FastAPI and the PHIVOLCS import ID shown in `frontend/.env.example`. Copy `frontend/.env.example` to `frontend/.env` and change the API URL or controlled import ID only when intentionally switching datasets.

6. Open the Vite URL shown in the terminal. The dashboard checks FastAPI health and database readiness, then loads the filtered analytical view.

## Verification

Backend tests:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Backend health endpoint:

```text
http://localhost:8000/health
```

Frontend production build:

```powershell
cd frontend
npm.cmd run build
```

Frontend tests:

```powershell
cd frontend
npm.cmd test
```

Run the Phase 3 data pipeline from the backend directory:

```powershell
cd backend
.\\.venv\\Scripts\\python.exe -m app.data_pipeline.run_pipeline
```

The pipelines read the raw source and ADM2 files without modifying them and write source-specific cleaned datasets and quality reports under `backend/data/processed/`. See [the processing rules](docs/DATA_PROCESSING_RULES.md) for the decisions and replacement-data expectations.

Run the PHIVOLCS pipeline:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.data_pipeline.run_phivolcs_pipeline
```

Compare source coverage without merging records:

```powershell
.\.venv\Scripts\python.exe -m app.data_pipeline.compare_sources
```

Run Phase 4 EDA from the backend directory:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.analysis.run_eda
```

See [EDA methods](docs/EDA_METHODS.md), [EDA findings](docs/eda/EDA_FINDINGS.md), and the [Jupyter notebook](backend/notebooks/phase4_eda_usgs_2025.ipynb).

Run Phase 5 clustering from the backend directory:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.services.run_clustering
```

See [clustering methods](docs/CLUSTERING_METHODS.md) and [clustering findings](docs/clustering/CLUSTERING_FINDINGS.md).

See [database documentation](docs/DATABASE.md) for migration, import, replacement, and verification commands.

See [API documentation](docs/API.md) for endpoint parameters, response behavior, error handling, and API test commands.

See [final validation](docs/FINAL_VALIDATION.md) for verified provisional statistics, test results, attribution review, limitations, and release status. See [architecture documentation](docs/ARCHITECTURE.md) for the data flow and component responsibilities.

The database schema, migration, and import commands are implemented. Live PostgreSQL execution remains a local setup step until `.env` contains the user's PostgreSQL password. `/health` verifies that the API process is running; `/api/v1/system/ready` verifies database readiness.
