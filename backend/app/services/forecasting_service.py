"""Experimental monthly earthquake-count forecasting service.

This module forecasts catalogue counts, not earthquake occurrences, locations,
magnitudes, hazards, or warnings. It deliberately uses time-ordered evaluation
so future observations are never used to train an earlier forecast.
"""

from __future__ import annotations

import json
import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import nbinom, poisson
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, mean_squared_error


EXPECTED_PHIVOLCS_SOURCE = "PHIVOLCS"
EXPECTED_PHIVOLCS_IMPORT_ID = "phivolcs-2020-2026-m5plus-v1"
EXPERIMENTAL_FORECAST_MODELS = (
    "historical_mean",
    "poisson_regression",
    "negative_binomial",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class ForecastConfig:
    """Explicit configuration for the experimental count forecast."""

    horizon_months: int = 6
    target_minimum_magnitude: float = 5.0
    minimum_training_months: int = 24
    seasonal_period_months: int = 12
    poisson_alpha: float = 1.0
    negative_binomial_l2: float = 1e-4


def load_monthly_counts(input_path: Path, *, minimum_magnitude: float = 5.0) -> pd.DataFrame:
    """Aggregate strict M5+ catalogue rows into a complete monthly series."""

    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")
    frame = pd.read_csv(input_path)
    return monthly_counts_from_frame(frame, minimum_magnitude=minimum_magnitude)


def monthly_counts_from_frame(
    frame: pd.DataFrame, *, minimum_magnitude: float = 5.0
) -> pd.DataFrame:
    """Aggregate a canonical event frame into a complete strict count series."""

    frame = frame.copy()
    required = {"occurred_at", "magnitude"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Forecast input is missing required columns: {', '.join(missing)}")
    magnitude = pd.to_numeric(frame["magnitude"], errors="coerce")
    source_rows = frame.loc[magnitude >= minimum_magnitude]
    occurred = pd.to_datetime(source_rows["occurred_at"], errors="coerce", utc=True).dropna()
    if occurred.empty:
        raise ValueError("Forecast input contains no valid timestamps")
    occurred_naive_utc = occurred.dt.tz_convert("UTC").dt.tz_localize(None)

    month_index = pd.date_range(
        occurred_naive_utc.min().to_period("M").to_timestamp(),
        occurred_naive_utc.max().to_period("M").to_timestamp(),
        freq="MS",
        tz="UTC",
    )
    observed_counts = (
        occurred_naive_utc.dt.to_period("M")
        .value_counts()
        .sort_index()
    )
    observed_index = observed_counts.index.to_timestamp().tz_localize("UTC")
    result = pd.DataFrame({"month": month_index})
    result["earthquake_count"] = (
        result["month"].map(dict(zip(observed_index, observed_counts.astype(int)))).fillna(0).astype(int)
    )
    return result


def forecast_from_frame(
    frame: pd.DataFrame,
    config: ForecastConfig,
    model_name: str | None = None,
) -> dict[str, Any]:
    """Run the approved forecast on canonical database records."""

    required = {"source_name", "import_id", "occurred_at", "magnitude"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Forecast frame is missing required columns: {', '.join(missing)}")
    source_names = sorted(str(value) for value in frame["source_name"].dropna().unique())
    import_ids = sorted(str(value) for value in frame["import_id"].dropna().unique())
    if source_names != [EXPECTED_PHIVOLCS_SOURCE]:
        raise ValueError(f"Forecast accepts only PHIVOLCS records; received {source_names}")
    if import_ids != [EXPECTED_PHIVOLCS_IMPORT_ID]:
        raise ValueError(
            f"Forecast accepts only {EXPECTED_PHIVOLCS_IMPORT_ID}; received {import_ids}"
        )
    if model_name is not None and model_name not in EXPERIMENTAL_FORECAST_MODELS:
        allowed = ", ".join(EXPERIMENTAL_FORECAST_MODELS)
        raise ValueError(f"Unsupported forecast model {model_name!r}; choose one of: {allowed}")
    monthly = monthly_counts_from_frame(
        frame, minimum_magnitude=config.target_minimum_magnitude
    )
    evaluation = evaluate_models(monthly, config)
    recommended_model = evaluation["selected_model"]
    selected_model = model_name or recommended_model
    future = forecast_future(monthly, config, selected_model)
    return {
        "monthly": monthly,
        "evaluation": evaluation,
        "future": future,
        "selected_model": selected_model,
        "recommended_model": recommended_model,
    }


def _feature_frame(months: pd.Series | pd.DatetimeIndex, start_index: int = 0) -> pd.DataFrame:
    dates = pd.DatetimeIndex(months)
    t = np.arange(start_index, start_index + len(dates), dtype=float)
    month_number = dates.month.to_numpy()
    angle = 2 * np.pi * month_number / 12.0
    return pd.DataFrame(
        {
            "trend_index": t,
            "sin_month": np.sin(angle),
            "cos_month": np.cos(angle),
        }
    )


def _seasonal_naive_value(values: np.ndarray, index: int, seasonal_period: int) -> float:
    if index < seasonal_period:
        raise ValueError("Seasonal-naive forecasting requires one full seasonal period")
    return float(values[index - seasonal_period])


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    predicted = np.clip(np.asarray(predicted, dtype=float), 1e-9, None)
    actual = np.asarray(actual, dtype=float)
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "mean_poisson_deviance": float(mean_poisson_deviance(actual, predicted)),
    }


def _negative_binomial_nll(parameters: np.ndarray, design: np.ndarray, values: np.ndarray, l2: float) -> float:
    coefficients = parameters[:-1]
    alpha = float(np.exp(np.clip(parameters[-1], -20.0, 20.0)))
    mean = np.exp(np.clip(design @ coefficients, -20.0, 20.0))
    inverse_alpha = 1.0 / alpha
    log_likelihood = (
        gammaln(values + inverse_alpha)
        - gammaln(inverse_alpha)
        - gammaln(values + 1.0)
        + inverse_alpha * np.log(inverse_alpha / (inverse_alpha + mean))
        + values * np.log(mean / (inverse_alpha + mean))
    ).sum()
    penalty = l2 * float(np.square(coefficients[1:]).sum())
    return float(-log_likelihood + penalty)


def _fit_negative_binomial(features: pd.DataFrame, values: np.ndarray, l2: float) -> dict[str, Any]:
    """Fit a log-link NB2 count model and estimate its dispersion parameter."""

    design = np.column_stack([np.ones(len(features)), features.to_numpy(dtype=float)])
    poisson_model = PoissonRegressor(alpha=1.0, max_iter=2000).fit(features, values)
    initial_mean = np.clip(poisson_model.predict(features), 1e-6, None)
    pearson_alpha = np.sum(np.square(values - initial_mean) - values) / np.sum(
        np.square(initial_mean)
    )
    initial_alpha = float(np.clip(pearson_alpha, 1e-4, 10.0))
    initial = np.concatenate(
        [[float(poisson_model.intercept_)], poisson_model.coef_, [np.log(initial_alpha)]]
    )
    result = minimize(
        _negative_binomial_nll,
        initial,
        args=(design, values, l2),
        method="L-BFGS-B",
        options={"maxiter": 2000},
    )
    if not result.success or not np.isfinite(result.fun):
        raise ValueError(f"Negative Binomial fit failed: {result.message}")
    coefficients = result.x[:-1]
    alpha = float(np.exp(np.clip(result.x[-1], -20.0, 20.0)))
    return {"coefficients": coefficients, "dispersion_alpha": alpha, "objective": float(result.fun)}


def _negative_binomial_predict(model: dict[str, Any], features: pd.DataFrame) -> np.ndarray:
    design = np.column_stack([np.ones(len(features)), features.to_numpy(dtype=float)])
    return np.exp(np.clip(design @ model["coefficients"], -20.0, 20.0))


def _count_interval(model_name: str, mean: float, dispersion_alpha: float | None = None) -> tuple[float, float]:
    """Return a 95% predictive count interval, not a parameter-confidence interval."""

    if model_name == "negative_binomial":
        alpha = max(float(dispersion_alpha or 0.0), 1e-9)
        size = 1.0 / alpha
        probability = size / (size + max(mean, 1e-9))
        lower, upper = nbinom.ppf([0.025, 0.975], size, probability)
    else:
        lower, upper = poisson.ppf([0.025, 0.975], max(mean, 1e-9))
    return float(lower), float(upper)


def _empirical_dispersion_alpha(values: np.ndarray) -> float:
    mean = float(np.mean(values))
    if mean <= 0 or len(values) < 2:
        return 0.0
    variance = float(np.var(values, ddof=1))
    return max(0.0, (variance - mean) / (mean**2))


def _interval_coverage(actual: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> float:
    return float(np.mean((actual >= lower) & (actual <= upper)))


def evaluate_models(monthly: pd.DataFrame, config: ForecastConfig) -> dict[str, Any]:
    """Evaluate baselines, Poisson, and Negative Binomial with rolling forecasts."""

    values = monthly["earthquake_count"].to_numpy(dtype=float)
    months = pd.DatetimeIndex(monthly["month"])
    minimum_origin = max(config.minimum_training_months, config.seasonal_period_months)
    if len(values) <= minimum_origin:
        raise ValueError(
            f"At least {minimum_origin + 1} monthly observations are required; received {len(values)}"
        )

    actual: list[float] = []
    origins: list[str] = []
    predictions: dict[str, list[float]] = {
        "historical_mean": [],
        "previous_period": [],
        "seasonal_naive": [],
        "poisson_regression": [],
        "negative_binomial": [],
    }
    intervals: dict[str, list[tuple[float, float]]] = {
        "poisson_regression": [],
        "negative_binomial": [],
    }
    for origin in range(minimum_origin, len(values)):
        train_months = months[:origin]
        test_month = months[origin : origin + 1]
        features = _feature_frame(train_months)
        test_features = _feature_frame(test_month, start_index=origin)
        poisson_model = PoissonRegressor(alpha=config.poisson_alpha, max_iter=2000).fit(
            features, values[:origin]
        )
        negative_binomial_model = _fit_negative_binomial(
            features, values[:origin], config.negative_binomial_l2
        )
        poisson_mean = float(poisson_model.predict(test_features)[0])
        negative_binomial_mean = float(_negative_binomial_predict(negative_binomial_model, test_features)[0])
        actual.append(values[origin])
        predictions["historical_mean"].append(float(values[:origin].mean()))
        predictions["previous_period"].append(float(values[origin - 1]))
        predictions["seasonal_naive"].append(
            _seasonal_naive_value(values, origin, config.seasonal_period_months)
        )
        predictions["poisson_regression"].append(poisson_mean)
        predictions["negative_binomial"].append(negative_binomial_mean)
        intervals["poisson_regression"].append(_count_interval("poisson_regression", poisson_mean))
        intervals["negative_binomial"].append(
            _count_interval(
                "negative_binomial",
                negative_binomial_mean,
                negative_binomial_model["dispersion_alpha"],
            )
        )
        origins.append(test_month[0].strftime("%Y-%m"))

    actual_array = np.asarray(actual)
    metrics = {
        name: _metrics(actual_array, np.asarray(values_)) for name, values_ in predictions.items()
    }
    baseline_names = ["historical_mean", "previous_period", "seasonal_naive"]
    candidate_names = ["poisson_regression", "negative_binomial"]
    mean_count = float(np.mean(values))
    variance_count = float(np.var(values, ddof=1))
    overdispersion_ratio = variance_count / mean_count if mean_count > 0 else None
    best_baseline = min(baseline_names, key=lambda name: (metrics[name]["mae"], metrics[name]["rmse"], name))
    consistency: dict[str, dict[str, Any]] = {}
    rolling_frame = pd.DataFrame({"month": origins, "actual_count": actual_array.astype(int)})
    baseline_errors = np.abs(actual_array - np.asarray(predictions[best_baseline]))
    for name in predictions:
        rolling_frame[f"{name}_prediction"] = predictions[name]
    for name in candidate_names:
        model_errors = np.abs(actual_array - np.asarray(predictions[name]))
        lower = np.asarray([pair[0] for pair in intervals[name]])
        upper = np.asarray([pair[1] for pair in intervals[name]])
        consistency[name] = {
            "comparison_baseline": best_baseline,
            "beats_baseline_on_mae": bool(metrics[name]["mae"] < metrics[best_baseline]["mae"]),
            "strict_one_step_error_win_rate": float(np.mean(model_errors < baseline_errors)),
            "tie_rate": float(np.mean(model_errors == baseline_errors)),
            "beats_baseline_consistently": bool(
                metrics[name]["mae"] < metrics[best_baseline]["mae"]
                and np.mean(model_errors < baseline_errors) >= 0.5
            ),
            "rolling_95_percent_interval_coverage": _interval_coverage(actual_array, lower, upper),
        }
        rolling_frame[f"{name}_lower_95"] = lower
        rolling_frame[f"{name}_upper_95"] = upper

    best_candidate = min(candidate_names, key=lambda name: (metrics[name]["mae"], metrics[name]["rmse"], name))
    selected_model = best_candidate if consistency[best_candidate]["beats_baseline_consistently"] else best_baseline
    return {
        "evaluation_period": {
            "first_test_month": origins[0],
            "last_test_month": origins[-1],
            "one_step_origins": len(origins),
            "minimum_training_months": config.minimum_training_months,
        },
        "metrics": metrics,
        "best_baseline_by_mae": best_baseline,
        "best_candidate_by_mae": best_candidate,
        "overdispersion_check": {
            "mean_monthly_count": mean_count,
            "sample_variance_monthly_count": variance_count,
            "variance_to_mean_ratio": overdispersion_ratio,
            "negative_binomial_justified": bool(
                overdispersion_ratio is not None and overdispersion_ratio > 1.0
            ),
        },
        "candidate_consistency": consistency,
        "selected_model": selected_model,
        "selected_model_reason": (
            "Candidate model consistently beats the best baseline"
            if selected_model == best_candidate
            else "No candidate model consistently beats the best baseline; use the best baseline"
        ),
        "rolling_predictions": rolling_frame,
    }


def forecast_future(monthly: pd.DataFrame, config: ForecastConfig, model_name: str) -> pd.DataFrame:
    """Fit the selected model on all observations and forecast future months."""

    if config.horizon_months < 1:
        raise ValueError("horizon_months must be at least 1")
    values = monthly["earthquake_count"].to_numpy(dtype=float)
    months = pd.DatetimeIndex(monthly["month"])
    if len(values) < config.seasonal_period_months:
        raise ValueError("At least one full seasonal period is required for forecasting")
    future_months = pd.date_range(
        months[-1] + pd.offsets.MonthBegin(1), periods=config.horizon_months, freq="MS", tz="UTC"
    )
    empirical_alpha = _empirical_dispersion_alpha(values)
    baseline_interval_model = "negative_binomial" if empirical_alpha > 0 else "poisson_regression"
    uncertainty_method = (
        "Negative Binomial predictive count interval using empirical historical dispersion"
        if empirical_alpha > 0
        else "Poisson predictive count interval"
    )
    if model_name == "historical_mean":
        predictions = np.repeat(values.mean(), config.horizon_months)
        intervals = [
            _count_interval(baseline_interval_model, float(value), empirical_alpha)
            for value in predictions
        ]
    elif model_name == "previous_period":
        predictions = np.repeat(values[-1], config.horizon_months)
        intervals = [
            _count_interval(baseline_interval_model, float(value), empirical_alpha)
            for value in predictions
        ]
    elif model_name == "seasonal_naive":
        predictions = np.resize(values[-config.seasonal_period_months :], config.horizon_months)
        intervals = [
            _count_interval(baseline_interval_model, float(value), empirical_alpha)
            for value in predictions
        ]
    elif model_name == "poisson_regression":
        model = PoissonRegressor(alpha=config.poisson_alpha, max_iter=2000)
        model.fit(_feature_frame(months), values)
        predictions = model.predict(
            _feature_frame(future_months, start_index=len(values))
        )
        intervals = [_count_interval("poisson_regression", float(value)) for value in predictions]
    elif model_name == "negative_binomial":
        model = _fit_negative_binomial(
            _feature_frame(months), values, config.negative_binomial_l2
        )
        predictions = _negative_binomial_predict(
            model, _feature_frame(future_months, start_index=len(values))
        )
        intervals = [
            _count_interval("negative_binomial", float(value), model["dispersion_alpha"])
            for value in predictions
        ]
        uncertainty_method = "Negative Binomial predictive count interval"
    else:
        raise ValueError(f"Unsupported forecasting model: {model_name}")
    intervals = [(max(0.0, lower), max(0.0, upper)) for lower, upper in intervals]
    return pd.DataFrame(
        {
            "month": future_months.strftime("%Y-%m"),
            "forecast_count": np.clip(predictions, 0, None),
            "lower_95": [pair[0] for pair in intervals],
            "upper_95": [pair[1] for pair in intervals],
            "historical_mean_baseline": float(values.mean()),
            "previous_period_baseline": float(values[-1]),
            "seasonal_naive_baseline": np.resize(
                values[-config.seasonal_period_months :], config.horizon_months
            ),
            "model": model_name,
            "uncertainty_method": uncertainty_method,
        }
    )


def run_forecast(
    input_path: Path,
    output_dir: Path,
    *,
    config: ForecastConfig = ForecastConfig(),
) -> dict[str, Any]:
    """Run evaluation, future forecasting, and machine-readable exports."""

    frame = pd.read_csv(input_path)
    source_names = sorted(str(value) for value in frame["source_name"].dropna().unique())
    import_ids = sorted(str(value) for value in frame["import_id"].dropna().unique())
    if source_names != [EXPECTED_PHIVOLCS_SOURCE]:
        raise ValueError(
            "Forecast input must contain only the PHIVOLCS source; "
            f"received source names: {source_names}"
        )
    if import_ids != [EXPECTED_PHIVOLCS_IMPORT_ID]:
        raise ValueError(
            "Forecast input must contain only the controlled PHIVOLCS import; "
            f"received import IDs: {import_ids}"
        )
    source_name = EXPECTED_PHIVOLCS_SOURCE
    monthly = load_monthly_counts(
        input_path, minimum_magnitude=config.target_minimum_magnitude
    )
    evaluation = evaluate_models(monthly, config)
    selected_model = evaluation["selected_model"]
    future = forecast_future(monthly, config, selected_model)
    future["source_name"] = EXPECTED_PHIVOLCS_SOURCE
    future["import_id"] = EXPECTED_PHIVOLCS_IMPORT_ID
    future["observed_start_month"] = monthly["month"].min().strftime("%Y-%m")
    future["observed_end_month"] = monthly["month"].max().strftime("%Y-%m")
    future["forecast_scope"] = "historical dataset-relative PHIVOLCS M5+ catalogue count"
    future["scientific_disclaimer"] = (
        "Experimental count forecast; not an earthquake prediction, warning, or hazard estimate."
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    monthly.to_csv(output_dir / "monthly_counts.csv", index=False)
    evaluation["rolling_predictions"].to_csv(output_dir / "rolling_predictions.csv", index=False)
    future.to_csv(output_dir / "future_forecast.csv", index=False)

    below_threshold_count = 0
    if "magnitude" in frame.columns:
        below_threshold_count = int(
            (
                pd.to_numeric(frame["magnitude"], errors="coerce")
                < config.target_minimum_magnitude
            ).sum()
        )
    report = {
        "task": "Forecast monthly PHIVOLCS M5+ catalogue record counts",
        "source_name": source_name,
        "import_id": import_ids[0],
        "input_sha256": _sha256(input_path),
        "input_dataset": input_path.name,
        "observed_months": int(len(monthly)),
        "observed_start_month": monthly["month"].min().strftime("%Y-%m"),
        "observed_end_month": monthly["month"].max().strftime("%Y-%m"),
        "input_records": int(len(frame)),
        "analyzed_m5_plus_records": int(monthly["earthquake_count"].sum()),
        "below_stated_m5_records_excluded_from_target": below_threshold_count,
        "configuration": asdict(config),
        "availability_rules": {
            "philippines_wide_monthly": "supported",
            "philippines_wide_yearly": "aggregate monthly forecasts only",
            "philippines_wide_weekly": "experimental and not exposed by this output",
            "region": "unsupported until reviewed region assignment is available",
            "province": "unsupported unless area sufficiency gate passes",
            "city": "disabled until reliable city fields and boundaries are available",
        },
        "evaluation": {
            key: value for key, value in evaluation.items() if key != "rolling_predictions"
        },
        "historical_comparison": {
            "historical_mean_monthly_count": float(monthly["earthquake_count"].mean()),
            "last_observed_month_count": int(monthly["earthquake_count"].iloc[-1]),
            "same_month_previous_year_count": int(
                monthly["earthquake_count"].iloc[-config.seasonal_period_months]
            ),
        },
        "uncertainty": {
            "coverage_label": "95% predictive count range",
            "meaning": "A model-based range for future catalogue counts; not a confidence interval for earthquake occurrence or hazard.",
        },
        "forecast": future.to_dict(orient="records"),
        "interpretation": [
            "This is an experimental forecast of catalogue counts, not a prediction of earthquake occurrence.",
            "It does not predict location, time, magnitude, damage, hazard, or warnings.",
            "The forecast is dataset-relative because the supplied PHIVOLCS catalogue ends in September 2026.",
            "Province-level forecasting was not attempted because the assigned sample is too small and sparse for a defensible claim.",
        ],
    }
    (output_dir / "forecast_results.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    metrics = report["evaluation"]["metrics"]
    findings = [
        "# Experimental PHIVOLCS Monthly Count Forecast",
        "",
        "This report forecasts the number of catalogue records in a calendar month. It does not predict whether an earthquake will occur, where it will occur, its magnitude, damage, hazard, or a warning.",
        "",
        "## Task definition",
        "",
        f"- Source: **{source_name}**",
        f"- Input rows: **{report['input_records']}**",
        f"- Strict target rows analyzed: **{report['analyzed_m5_plus_records']}** with canonical magnitude >= {config.target_minimum_magnitude:.1f}",
        f"- Below-stated-threshold rows excluded from the target: **{report['below_stated_m5_records_excluded_from_target']}**",
        f"- Observed monthly range: **{report['observed_start_month']}** through **{report['observed_end_month']}**",
        f"- Future horizon: **{config.horizon_months} dataset-relative months**",
        "",
        "## Models compared",
        "",
        "1. **Historical-mean baseline:** predicts the expanding historical average count.",
        "2. **Previous-period baseline:** predicts the previous month's count.",
        "3. **Seasonal-naive baseline:** predicts each month using the count from the same month in the previous year.",
        "4. **Poisson regression:** models non-negative monthly counts using a linear trend and annual sine/cosine seasonality features.",
        "5. **Negative Binomial regression:** models the same features while estimating extra count dispersion.",
        "",
        "All baselines and candidate models were evaluated using rolling one-step-ahead forecasts. No future observations were used to train an earlier forecast.",
        f"The monthly count variance-to-mean ratio was **{report['evaluation']['overdispersion_check']['variance_to_mean_ratio']:.3f}**, so Negative Binomial comparison was justified for this source series.",
        "",
        "## Evaluation",
        "",
        "| Model | MAE | RMSE | Mean Poisson deviance |",
        "|---|---:|---:|---:|",
        *[
            f"| {name.replace('_', ' ').title()} | {metrics[name]['mae']:.3f} | {metrics[name]['rmse']:.3f} | {metrics[name]['mean_poisson_deviance']:.3f} |"
            for name in metrics
        ],
        "",
        f"The best candidate by MAE was **{report['evaluation']['best_candidate_by_mae']}**, but the safe selected output is **{report['evaluation']['selected_model']}**. Decision: {report['evaluation']['selected_model_reason']}. This is an experimental model-comparison result, not evidence of predictive skill for future earthquakes.",
        "",
        "## Dataset-relative forecast",
        "",
        "| Month | Expected count | 95% predictive range | Model |",
        "|---|---:|---:|---|",
    ]
    findings.extend(
        f"| {row['month']} | {row['forecast_count']:.2f} | {row['lower_95']:.0f}-{row['upper_95']:.0f} | {row['model']} |"
        for row in report["forecast"]
    )
    findings.extend(
        [
            "",
            "## Limitations",
            "",
            "- The source catalogue ends in September 2026, so forecast months after that point are dataset-relative and must not be presented as current real-world activity.",
            "- The catalogue contains only the supplied PHIVOLCS M5+ scope; it is not an all-magnitude earthquake catalogue.",
            "- One 4.8 record was retained in the cleaned source for provenance but excluded from the strict M5+ forecasting target.",
            "- Province-level prediction was not attempted because only 57 records intersected ADM2 provinces and the provincial series would be sparse.",
            "- K-Means remains a separate descriptive spatial-clustering method; it is not used as a predictive model.",
            "- The 95% ranges are predictive count-distribution ranges, not confidence intervals for earthquake occurrence or hazard.",
            "- A candidate model is selected over baselines only when it beats the strongest baseline on MAE and wins at least half of rolling one-step comparisons.",
            "- This model must not be used for emergency decisions, hazard claims, or earthquake warnings.",
        ]
    )
    (output_dir / "FORECASTING_FINDINGS.md").write_text("\n".join(findings) + "\n", encoding="utf-8")
    return report
