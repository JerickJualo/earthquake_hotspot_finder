# Experimental Forecasting Task

## Approved task

The project now defines a narrow, auditable machine-learning task:

> Forecast the number of PHIVOLCS catalogue records with canonical magnitude at least 5.0 in each future calendar month.

This is a count-forecasting exercise. It is not earthquake prediction. It does not estimate whether an earthquake will happen, where it will happen, its magnitude, damage, hazard, or a warning.

## Why monthly counts

The supplied PHIVOLCS workbook contains 557 records over January 2020 through September 2026. This is enough for a limited monthly series, but not enough to support reliable province-level models or high-resolution event prediction. Monthly aggregation reduces false precision and makes the task appropriate for an experimental comparison.

The forecast target uses strict canonical magnitude `>= 5.0`. The cleaned PHIVOLCS source contains one 4.8 record in a catalogue described as M5+; that row remains in the cleaned dataset for provenance and quality review but is excluded from the strict forecasting target.

## Models

### Seasonal-naive baseline

For each month, use the count from the same calendar month in the previous year. This is a necessary baseline because a more complex model should demonstrate improvement over a simple seasonal rule.

### Poisson regression

Monthly event counts are non-negative integers, so the comparison model is `sklearn.linear_model.PoissonRegressor`. It uses:

- a time trend index;
- annual sine seasonality;
- annual cosine seasonality.

It does not use province labels, coordinates, K-Means clusters, or future information. K-Means remains a separate descriptive spatial analysis.

### Negative Binomial regression

The monthly series is checked for overdispersion using the variance-to-mean ratio. The current ratio is approximately **5.08**, so a Negative Binomial comparison is justified. It uses the same trend and annual-seasonality features while estimating extra count dispersion. It is not automatically selected merely because it is more flexible.

## Evaluation design

The service uses rolling one-step-ahead evaluation:

1. Start with at least 24 months of training data.
2. Forecast the next month.
3. Move the cutoff forward by one month.
4. Repeat through the last observed month.

Models are compared using mean absolute error, root mean squared error, and mean Poisson deviance. Candidate models must first beat the strongest simple baseline on MAE and win at least half of the rolling one-step comparisons before they can be selected. Otherwise, the strongest baseline is used for the safe report output.

Forecast ranges are 95% predictive count-distribution ranges. They are not confidence intervals for earthquake occurrence, hazard, or warnings.

## Current interpretation safeguards

- Results are labelled experimental forecasts, not earthquake predictions or warnings.
- Forecast months after September 2026 are dataset-relative because that is the latest supplied PHIVOLCS event month.
- Results are not current monitoring and must not be used for emergency, engineering, or hazard decisions.
- Province-level prediction is intentionally not implemented because the ADM2-assigned sample is small and sparse.
- The current evaluation found that neither Poisson nor Negative Binomial regression consistently beats the historical-mean baseline, so the safe selected output uses the historical mean.
- If PHIVOLCS issues a revised catalogue, the forecasting series must be regenerated and evaluated again; USGS records must not be appended automatically.

Run the reproducible workflow from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.services.run_forecast
```

Outputs are written to `docs/forecast_phivolcs/`.
