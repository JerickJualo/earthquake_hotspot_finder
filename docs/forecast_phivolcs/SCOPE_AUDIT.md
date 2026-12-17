# PHIVOLCS Forecast Scope and Data-Sufficiency Audit

This audit is a gate before exposing predictive controls. It uses only the controlled PHIVOLCS import and strict canonical magnitude >= 5.0 records. USGS records are not included.

## Locked scope and target rules

- Source/import: **PHIVOLCS / `phivolcs-2020-2026-m5plus-v1`**
- Strict target: **canonical magnitude >= 5.0**
- Time zone: **UTC/GMT as supplied by PHIVOLCS**
- Input records: **557**
- Strict target records: **556**
- Excluded invalid/below-threshold rows: **1**
- Input SHA-256: `a8c66ac564a37bbee90a1995cbf03b92929c46e3b58794aa006c50eee40cb73d`

Missing periods are represented as zero qualifying catalogue records. National counts retain offshore/unassigned events; province counts use ADM2 point-in-polygon assignments only.

## National temporal sufficiency

| Frequency | Periods | Events | Nonzero periods | Zero-period share | Recommendation |
|---|---:|---:|---:|---:|---|
| Weekly | 349 | 556 | 239 | 31.5% | exploratory_only_not_initial_control |
| Monthly | 81 | 556 | 81 | 0.0% | supported_for_initial_experiment |
| Yearly | 7 | 556 | 7 | 0.0% | derive_from_monthly_not_direct_model |

The initial interface should expose Philippines-wide monthly forecasting only. Weekly forecasting is exploratory until separately validated. Yearly values should be derived from monthly forecasts because only seven annual bins exist and 2026 is incomplete.

## Geographic sufficiency

- Province-assigned strict M5+ events: **57**
- Provinces represented: **24**
- Provinces meeting the screening rule: **0**
- Region assignment available: **False**
- City assignment fields found: **none**

Province, region, and city controls remain deferred. Province assignment exists for descriptive analysis, but the assigned sample is too small for a defensible area-level predictive control. No reliable region or city assignment is currently available.

## Baseline policy

The baseline set is: historical mean, previous-period count, and same-period-previous-year seasonal naive. Baselines are evaluated with expanding training windows and must be reported before any more complex model.

## Approved initial controls

- Geography: **Philippines-wide**
- Time scale: **Monthly**
- Forecast meaning: count of qualifying PHIVOLCS catalogue records, not an earthquake occurrence probability
- Historical reference: dataset-relative to the latest supplied PHIVOLCS data, which ends in September 2026

## Safety decision

Do not expose weekly, yearly-direct, region, province, or city controls yet. A future control may be added only after a new sufficiency audit and time-ordered model evaluation pass. These results remain experimental and must not be used for emergency decisions, warnings, or hazard claims.
