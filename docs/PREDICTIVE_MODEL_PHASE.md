# Predictive-Model Phase Definition and Release Record

## Phase decision

The predictive-model phase is approved as a narrow experimental count-forecasting phase. It is not an earthquake-prediction, hazard, warning, or real-time-monitoring phase.

## Locked task definition

Forecast the number of PHIVOLCS catalogue records with canonical magnitude `>= 5.0` in each future calendar month.

The target is deliberately catalogue-based because the supplied data contains 81 monthly observations from January 2020 through September 2026. The source contains 557 cleaned rows; 556 meet the strict M5.0 threshold. The one 4.8 row remains in the cleaned dataset for provenance but is excluded from this target.

## Locked forecast period

The current run forecasts six months after the latest supplied month:

- Observed data ends: **September 2026**
- Forecast period: **October 2026–March 2027**
- Meaning: **dataset-relative experimental forecast months**, not current real-world activity

If PHIVOLCS releases a revised catalogue, the observed end month and forecast period must be regenerated. Forecasts must never be described as current activity without a new, appropriate data source.

## Locked evaluation protocol

- Minimum training history: 24 monthly observations
- Evaluation: rolling one-step-ahead forecasts from January 2022 through September 2026
- Number of test origins: 57
- Baseline: seasonal-naive prediction using the same month in the previous year
- Candidate models: Poisson regression and Negative Binomial regression with trend, sine seasonality, and cosine seasonality
- Metrics: MAE, RMSE, and mean Poisson deviance
- Selection rule: candidate must beat the strongest simple baseline on MAE and win at least half of rolling one-step comparisons; otherwise use the strongest baseline

The protocol is time-ordered. A future month is never used to train an earlier forecast.

## Current result

The historical-mean baseline was selected for the safe output because neither candidate model consistently beat it:

| Model | MAE | RMSE | Mean Poisson deviance |
|---|---:|---:|---:|
| Seasonal-naive | 4.842 | 8.919 | 6.772 |
| Poisson regression | 4.671 | 7.275 | 4.899 |
| Negative Binomial | 4.706 | 7.288 | 4.925 |

The best candidate was Poisson regression, but it beat the historical-mean baseline on only 36.8% of rolling one-step comparisons. Negative Binomial won 38.6%. The historical-mean baseline had MAE 3.850.

The current forecast output therefore uses the historical mean, with a 95% Negative Binomial predictive count range based on empirical historical dispersion. This is a model-comparison result on one historical catalogue, not proof that any model can predict future earthquakes.

## Explicit limitations

- The model forecasts record counts, not earthquake occurrence.
- It does not predict location, time, magnitude, damage, hazard, or warnings.
- The PHIVOLCS catalogue is limited to its supplied M5+ scope and may be recalculated by the provider.
- The file is not a complete 2026 calendar-year catalogue.
- Province-level prediction is not implemented because only 57 records intersected ADM2 polygons and provincial monthly series would be sparse.
- K-Means is descriptive spatial clustering and is not used as a predictive model.
- USGS records are not appended to the PHIVOLCS forecast series.
- Forecasts are exposed only in a separate, clearly labelled Experimental Forecast page and API route; they are not part of the Spatial View or descriptive dashboard claims.
- Initial availability is Philippines-wide monthly, with yearly values aggregated from monthly forecasts. Weekly, region, province, and city outputs remain gated or disabled.

## Acceptance checklist

- [x] Target defined before model comparison
- [x] Forecast horizon defined and labelled dataset-relative
- [x] Seasonal-naive baseline included
- [x] Count-appropriate Poisson regression included
- [x] Time-ordered evaluation used
- [x] MAE, RMSE, and Poisson deviance reported
- [x] Source/import provenance and input hash recorded
- [x] Province-level prediction explicitly excluded
- [x] Scientific limitations documented
- [x] Backend tests and frontend regression/build checks passed
- [x] Forecast API rejects unsupported geography, weekly requests, non-PHIVOLCS imports, and insufficient data
- [x] Separate frontend forecast page includes area/time/model controls, comparison chart, model metrics, source labels, and limitations

Run the phase from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.services.run_forecast
```

The implementation is in `backend/app/services/forecasting_service.py`; generated outputs are in `docs/forecast_phivolcs/`.

Orders 5-12 are complete: both suitable count-model candidates were trained when justified by overdispersion, rolling evaluation and predictive coverage were reported, availability gates were applied, the safe forecast API and separate frontend feature were added, and each generated forecast row carries source, import, observed coverage, model, uncertainty, and disclaimer metadata.

Before adding another geography or time scale, rerun the scope gate:

```powershell
.\.venv\Scripts\python.exe -m app.services.run_forecasting_audit
```
