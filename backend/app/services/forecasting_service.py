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
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, mean_squared_error


EXPECTED_PHIVOLCS_SOURCE = "PHIVOLCS"
EXPECTED_PHIVOLCS_IMPORT_ID = "phivolcs-2020-2026-m5plus-v1"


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


def load_monthly_counts(input_path: Path, *, minimum_magnitude: float = 5.0) -> pd.DataFrame:
    """Aggregate strict M5+ catalogue rows into a complete monthly series."""

    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")
    frame = pd.read_csv(input_path)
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


def evaluate_models(monthly: pd.DataFrame, config: ForecastConfig) -> dict[str, Any]:
    """Evaluate baseline and Poisson count regression with rolling one-step forecasts."""

    values = monthly["earthquake_count"].to_numpy(dtype=float)
    months = pd.DatetimeIndex(monthly["month"])
    minimum_origin = max(config.minimum_training_months, config.seasonal_period_months)
    if len(values) <= minimum_origin:
        raise ValueError(
            f"At least {minimum_origin + 1} monthly observations are required; received {len(values)}"
        )

    actual: list[float] = []
    seasonal_predictions: list[float] = []
    poisson_predictions: list[float] = []
    origins: list[str] = []
    for origin in range(minimum_origin, len(values)):
        train_months = months[:origin]
        test_month = months[origin : origin + 1]
        model = PoissonRegressor(alpha=config.poisson_alpha, max_iter=2000)
        model.fit(_feature_frame(train_months), values[:origin])
        actual.append(values[origin])
        seasonal_predictions.append(
            _seasonal_naive_value(values, origin, config.seasonal_period_months)
        )
        poisson_predictions.append(
            float(model.predict(_feature_frame(test_month, start_index=origin))[0])
        )
        origins.append(test_month[0].strftime("%Y-%m"))

    actual_array = np.asarray(actual)
    seasonal_array = np.asarray(seasonal_predictions)
    poisson_array = np.asarray(poisson_predictions)
    metrics = {
        "seasonal_naive": _metrics(actual_array, seasonal_array),
        "poisson_regression": _metrics(actual_array, poisson_array),
    }
    selected_model = min(
        metrics,
        key=lambda name: (metrics[name]["mae"], metrics[name]["rmse"], name),
    )
    return {
        "evaluation_period": {
            "first_test_month": origins[0],
            "last_test_month": origins[-1],
            "one_step_origins": len(origins),
            "minimum_training_months": config.minimum_training_months,
        },
        "metrics": metrics,
        "selected_model_by_mae": selected_model,
        "rolling_predictions": pd.DataFrame(
            {
                "month": origins,
                "actual_count": actual_array.astype(int),
                "seasonal_naive_prediction": seasonal_array,
                "poisson_regression_prediction": poisson_array,
            }
        ),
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
    if model_name == "seasonal_naive":
        predictions = np.resize(values[-config.seasonal_period_months :], config.horizon_months)
    elif model_name == "poisson_regression":
        model = PoissonRegressor(alpha=config.poisson_alpha, max_iter=2000)
        model.fit(_feature_frame(months), values)
        predictions = model.predict(
            _feature_frame(future_months, start_index=len(values))
        )
    else:
        raise ValueError(f"Unsupported forecasting model: {model_name}")
    return pd.DataFrame(
        {
            "month": future_months.strftime("%Y-%m"),
            "forecast_count": np.clip(predictions, 0, None),
            "model": model_name,
        }
    )


def run_forecast(
    input_path: Path,
    output_dir: Path,
    *,
    config: ForecastConfig = ForecastConfig(),
) -> dict[str, Any]:
    """Run evaluation, future forecasting, and machine-readable exports."""

    monthly = load_monthly_counts(
        input_path, minimum_magnitude=config.target_minimum_magnitude
    )
    evaluation = evaluate_models(monthly, config)
    selected_model = evaluation["selected_model_by_mae"]
    future = forecast_future(monthly, config, selected_model)
    output_dir.mkdir(parents=True, exist_ok=True)
    monthly.to_csv(output_dir / "monthly_counts.csv", index=False)
    evaluation["rolling_predictions"].to_csv(output_dir / "rolling_predictions.csv", index=False)
    future.to_csv(output_dir / "future_forecast.csv", index=False)

    below_threshold_count = 0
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
        "model_selection_rule": "lowest rolling one-step MAE; RMSE then model name break ties",
        "evaluation": {
            key: value for key, value in evaluation.items() if key != "rolling_predictions"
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
        "1. **Seasonal-naive baseline:** predicts each month using the count from the same month in the previous year.",
        "2. **Poisson regression:** models non-negative monthly counts using a linear trend and annual sine/cosine seasonality features.",
        "",
        "Both models were evaluated using rolling one-step-ahead forecasts. No future observations were used to train an earlier forecast.",
        "",
        "## Evaluation",
        "",
        "| Model | MAE | RMSE | Mean Poisson deviance |",
        "|---|---:|---:|---:|",
        f"| Seasonal-naive | {metrics['seasonal_naive']['mae']:.3f} | {metrics['seasonal_naive']['rmse']:.3f} | {metrics['seasonal_naive']['mean_poisson_deviance']:.3f} |",
        f"| Poisson regression | {metrics['poisson_regression']['mae']:.3f} | {metrics['poisson_regression']['rmse']:.3f} | {metrics['poisson_regression']['mean_poisson_deviance']:.3f} |",
        "",
        f"The selected model by lowest rolling MAE was **{report['evaluation']['selected_model_by_mae']}**. This selection is an experimental model-comparison result, not evidence of predictive skill for future earthquakes.",
        "",
        "## Dataset-relative forecast",
        "",
        "| Month | Forecast count | Model |",
        "|---|---:|---|",
    ]
    findings.extend(
        f"| {row['month']} | {row['forecast_count']:.2f} | {row['model']} |"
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
            "- This model must not be used for emergency decisions, hazard claims, or earthquake warnings.",
        ]
    )
    (output_dir / "FORECASTING_FINDINGS.md").write_text("\n".join(findings) + "\n", encoding="utf-8")
    return report
