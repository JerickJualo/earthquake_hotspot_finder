# Experimental PHIVOLCS Monthly Count Forecast

This report forecasts the number of catalogue records in a calendar month. It does not predict whether an earthquake will occur, where it will occur, its magnitude, damage, hazard, or a warning.

## Task definition

- Source: **PHIVOLCS**
- Input rows: **557**
- Strict target rows analyzed: **556** with canonical magnitude >= 5.0
- Below-stated-threshold rows excluded from the target: **1**
- Observed monthly range: **2020-01** through **2026-09**
- Future horizon: **6 dataset-relative months**

## Models compared

1. **Seasonal-naive baseline:** predicts each month using the count from the same month in the previous year.
2. **Poisson regression:** models non-negative monthly counts using a linear trend and annual sine/cosine seasonality features.

Both models were evaluated using rolling one-step-ahead forecasts. No future observations were used to train an earlier forecast.

## Evaluation

| Model | MAE | RMSE | Mean Poisson deviance |
|---|---:|---:|---:|
| Seasonal-naive | 4.842 | 8.919 | 6.772 |
| Poisson regression | 4.671 | 7.275 | 4.899 |

The selected model by lowest rolling MAE was **poisson_regression**. This selection is an experimental model-comparison result, not evidence of predictive skill for future earthquakes.

## Dataset-relative forecast

| Month | Forecast count | Model |
|---|---:|---|
| 2026-10 | 8.18 | poisson_regression |
| 2026-11 | 8.63 | poisson_regression |
| 2026-12 | 9.02 | poisson_regression |
| 2027-01 | 9.23 | poisson_regression |
| 2027-02 | 9.20 | poisson_regression |
| 2027-03 | 8.95 | poisson_regression |

## Limitations

- The source catalogue ends in September 2026, so forecast months after that point are dataset-relative and must not be presented as current real-world activity.
- The catalogue contains only the supplied PHIVOLCS M5+ scope; it is not an all-magnitude earthquake catalogue.
- One 4.8 record was retained in the cleaned source for provenance but excluded from the strict M5+ forecasting target.
- Province-level prediction was not attempted because only 57 records intersected ADM2 provinces and the provincial series would be sparse.
- K-Means remains a separate descriptive spatial-clustering method; it is not used as a predictive model.
- This model must not be used for emergency decisions, hazard claims, or earthquake warnings.
