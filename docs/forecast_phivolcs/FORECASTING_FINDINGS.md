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

1. **Historical-mean baseline:** predicts the expanding historical average count.
2. **Previous-period baseline:** predicts the previous month's count.
3. **Seasonal-naive baseline:** predicts each month using the count from the same month in the previous year.
4. **Poisson regression:** models non-negative monthly counts using a linear trend and annual sine/cosine seasonality features.
5. **Negative Binomial regression:** models the same features while estimating extra count dispersion.

All baselines and candidate models were evaluated using rolling one-step-ahead forecasts. No future observations were used to train an earlier forecast.
The monthly count variance-to-mean ratio was **5.080**, so Negative Binomial comparison was justified for this source series.

## Evaluation

| Model | MAE | RMSE | Mean Poisson deviance |
|---|---:|---:|---:|
| Historical Mean | 3.850 | 6.921 | 4.449 |
| Previous Period | 5.596 | 9.574 | 7.280 |
| Seasonal Naive | 4.842 | 8.919 | 6.772 |
| Poisson Regression | 4.671 | 7.275 | 4.899 |
| Negative Binomial | 4.706 | 7.288 | 4.925 |

The best candidate by MAE was **poisson_regression**, but the safe selected output is **historical_mean**. Decision: No candidate model consistently beats the best baseline; use the best baseline. This is an experimental model-comparison result, not evidence of predictive skill for future earthquakes.

## Dataset-relative forecast

| Month | Expected count | 95% predictive range | Model |
|---|---:|---:|---|
| 2026-10 | 6.86 | 0-22 | historical_mean |
| 2026-11 | 6.86 | 0-22 | historical_mean |
| 2026-12 | 6.86 | 0-22 | historical_mean |
| 2027-01 | 6.86 | 0-22 | historical_mean |
| 2027-02 | 6.86 | 0-22 | historical_mean |
| 2027-03 | 6.86 | 0-22 | historical_mean |

## Limitations

- The source catalogue ends in September 2026, so forecast months after that point are dataset-relative and must not be presented as current real-world activity.
- The catalogue contains only the supplied PHIVOLCS M5+ scope; it is not an all-magnitude earthquake catalogue.
- One 4.8 record was retained in the cleaned source for provenance but excluded from the strict M5+ forecasting target.
- Province-level prediction was not attempted because only 57 records intersected ADM2 provinces and the provincial series would be sparse.
- K-Means remains a separate descriptive spatial-clustering method; it is not used as a predictive model.
- The 95% ranges are predictive count-distribution ranges, not confidence intervals for earthquake occurrence or hazard.
- A candidate model is selected over baselines only when it beats the strongest baseline on MAE and wins at least half of rolling one-step comparisons.
- This model must not be used for emergency decisions, hazard claims, or earthquake warnings.
