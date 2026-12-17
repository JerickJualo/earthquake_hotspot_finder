# PHIVOLCS Dashboard Validation

**Validation date:** 2026-12-17  
**Active import:** `phivolcs-2020-2026-m5plus-v1`

## Scope confirmation

The generated PHIVOLCS quality report and cleaned dataset confirm:

- **557** retained event records.
- Observed coverage from **2020-01-05 18:58:50 UTC** through **2026-09-01 13:22:28 UTC**.
- A source scope described by PHIVOLCS as a **magnitude 5.0-and-above catalogue** at all depths within the requested geographic window.
- **57** records assigned to an ADM2 province.
- **500** records retained as offshore or unassigned because no ADM2 polygon intersection was found.
- **0** outside-study-scope candidates and **0** multiple-polygon matches.
- **1** record below the stated M5+ threshold, retained and explicitly flagged for provenance review.

This scope is acceptable for the current dashboard as a historical PHIVOLCS catalogue view. It must not be described as a complete all-magnitude catalogue, a complete 2026 calendar-year catalogue, live monitoring, or a hazard/prediction product.

## Local application checks

The following local services were checked using the active PHIVOLCS import:

| Area | Check | Result |
|---|---|---|
| Frontend | Vite page response | HTTP 200 |
| Backend | `/health` | `ok` |
| Database | `/api/v1/system/ready` | `ready` |
| Summary cards | `/api/v1/analytics/summary` | 557 records |
| Spatial map data | `/api/v1/analytics/clusters?include_assignments=true` | 557 assignments, K=2 |
| Province rankings | `/api/v1/analytics/provinces` | 24 represented provinces |
| Event filters | Import/date/magnitude/status filters | Passed |
| Source label | Frontend source text | PHIVOLCS M5+ catalogue |
| Scientific disclaimer | Frontend disclaimer text | Present; no prediction/hazard claim |

The map uses the cluster endpoint's complete assignment set. The records side peek intentionally displays only the latest eight records, while summary, province, chart, and cluster views use their complete filtered analytical results.

Frontend component tests also verify filter editing, apply/reset controls, loading-state controls, and side-peek open/close behavior. The production Vite build passed.

## Dataset separation policy

PHIVOLCS and USGS remain separate imports:

- PHIVOLCS: `phivolcs-2020-2026-m5plus-v1`
- USGS: `usgs-2025-development-v1`

The application does not automatically merge or deduplicate records across providers. The dashboard explicitly requests the PHIVOLCS import ID. Any future reconciliation requires an approved matching rule, a separate comparison/review report, a new dataset version, and a controlled re-import.

The original raw files remain unchanged. The PHIVOLCS seismicity PNG, if retained, is a visual reference only; the Excel catalogue remains the machine-readable source used by the pipeline.
