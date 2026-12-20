# Experimental Forecast API

## Endpoint

`GET /api/v1/analytics/forecast`

The endpoint returns an experimental forecast of PHIVOLCS catalogue-record counts. It does not predict earthquake occurrence, location, magnitude, damage, hazard, or warnings.

Example monthly request:

```text
/api/v1/analytics/forecast?import_id=phivolcs-2020-2026-m5plus-v1&geography=philippines&area=Philippines&time_scale=month&horizon=6
```

To display a particular approved method, add `model`:

```text
/api/v1/analytics/forecast?import_id=phivolcs-2020-2026-m5plus-v1&time_scale=month&horizon=6&model=poisson_regression
```

The approved model values are `historical_mean`, `poisson_regression`, and `negative_binomial`.

Example yearly request:

```text
/api/v1/analytics/forecast?import_id=phivolcs-2020-2026-m5plus-v1&geography=philippines&area=Philippines&time_scale=year&horizon=1
```

## Request rules

- `import_id` is required and must be `phivolcs-2020-2026-m5plus-v1`.
- `geography=philippines` and `area=Philippines` are currently the only supported area.
- `time_scale=month` is supported for one to twelve future months.
- `time_scale=year` is supported for one to three 12-month aggregates derived from the monthly forecast.
- `model` is optional. If omitted, the current recommended method is displayed. If supplied, the requested approved method is displayed for comparison.
- Weekly, region, province, and city requests are rejected with HTTP 422 until their separate data-sufficiency and validation gates pass.
- A missing PHIVOLCS import returns HTTP 404. A sparse series that cannot meet the minimum 25 monthly observations returns HTTP 422.
- USGS import IDs are rejected and are never combined with PHIVOLCS records.

## Response meaning

Each forecast point includes expected catalogue count, a 95% predictive count range, historical baseline comparison values, model and uncertainty metadata, source/import provenance, observed coverage, and the scientific disclaimer. The response also identifies the currently recommended method and whether the displayed method is recommended.

The response also includes rolling evaluation metrics, candidate consistency, the overdispersion check, availability rules, and limitations. Yearly values are sums of twelve monthly outputs; their ranges are aggregated count ranges, not independent annual confidence intervals.

## Model selection

The service evaluates historical mean, previous period, seasonal naive, Poisson regression, and Negative Binomial regression with time-ordered one-step testing. A candidate must beat the strongest baseline on MAE and win at least half of rolling comparisons before recommendation. Otherwise the best simple baseline is recommended. The current PHIVOLCS run recommends the historical mean. Poisson and Negative Binomial can still be selected for transparent comparison, but selecting them does not change the recommendation.

## Safety boundary

The endpoint is intentionally conservative. It reports dataset-relative catalogue counts after the observed source period and must not be used for emergency decisions, public warnings, engineering decisions, or claims about earthquake probability.
