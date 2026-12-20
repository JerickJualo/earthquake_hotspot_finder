# Experimental Forecast Feature — Research Record

## Target variable

The target is the number of strict PHIVOLCS catalogue records with canonical magnitude `>= 5.0` in a calendar period. The active workbook has 557 cleaned rows; 556 satisfy the strict threshold. The 4.8 row is retained for provenance but excluded from the forecast target.

## Scope and time meaning

The active source covers January 2020 through September 2026. Forecast periods after September 2026 are dataset-relative future periods, not current real-world monitoring. Event timestamps are interpreted in UTC, matching the provider's stated convention.

The feature supports Philippines-wide monthly forecasts. Yearly selections are sums of monthly forecasts. Weekly forecasts are not exposed because the scope audit did not establish sufficient validation support. Region, province, and city forecasts are rejected; city is explicitly disabled.

## Assumptions and models

- Missing months are represented as zero-count months in the complete monthly series.
- Offshore or unassigned events remain included in the Philippines-wide catalogue count because the task forecasts the supplied catalogue, not only ADM2-assigned land events.
- Historical mean, previous-period count, and same-month-previous-year seasonal-naive rules are required baselines.
- Poisson regression uses a time trend and annual sine/cosine features.
- Negative Binomial regression is compared when the count series is overdispersed.
- A candidate is selected only if it beats the strongest baseline on MAE and wins at least half of rolling one-step comparisons.
- K-Means is a separate descriptive spatial analysis and is not used as a predictive feature.

## Current evaluation result

The current PHIVOLCS series has 81 monthly observations and a variance-to-mean ratio of approximately 5.08. The rolling evaluation uses 24 months of initial training and 57 one-step test origins. Current metrics are recorded in `docs/forecast_phivolcs/forecast_results.json` and `docs/forecast_phivolcs/FORECASTING_FINDINGS.md`.

The historical-mean baseline is the safe selected output because neither Poisson nor Negative Binomial consistently beats the best baseline. The service uses an empirical Negative Binomial predictive count range around that baseline to reflect historical dispersion; this range is not a confidence interval for earthquake occurrence.

## Why this is not exact prediction

Earthquakes are not deterministically predictable from this catalogue, and the available source is a limited, provider-supplied M5+ record set that may be recalculated. The feature estimates future counts under a simple historical model. It does not identify a future epicenter, exact date, magnitude, impact, hazard level, or warning condition.

## Data limitations

- The source is not an all-magnitude catalogue and 2026 is incomplete.
- The catalogue is small for high-resolution or geographic prediction.
- Only 57 records intersected ADM2 provinces; provincial monthly series are too sparse for a defensible initial model.
- Offshore and unassigned records cannot support province-level conclusions.
- USGS is stored separately and is not merged, reconciled, or used by this feature.

## User interface and API

The separate `Experimental Forecast` page calls `GET /api/v1/analytics/forecast`. It contains area, time-scale, and model controls; expected counts; uncertainty ranges; a historical-baseline comparison chart; a comparison table for Historical Average, Poisson Regression, and Negative Binomial Regression; model explanations; source/import labels; and limitations. The Historical Average remains the default recommended method, while the other two methods can be selected for inspection. See [FORECAST_API.md](FORECAST_API.md).
