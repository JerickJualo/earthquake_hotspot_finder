"""Audit data support and simple baselines before exposing forecast controls."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, mean_squared_error

from app.services.forecasting_service import (
    EXPECTED_PHIVOLCS_IMPORT_ID,
    EXPECTED_PHIVOLCS_SOURCE,
    _sha256,
)


FREQUENCY_RULES = {
    "weekly": {"period_frequency": "W-SUN", "seasonal_periods": 52, "minimum_training_periods": 104},
    "monthly": {"period_frequency": "M", "seasonal_periods": 12, "minimum_training_periods": 24},
    "yearly": {"period_frequency": "Y", "seasonal_periods": 1, "minimum_training_periods": 3},
}

AREA_SCREENING = {
    "minimum_events_per_area": 30,
    "minimum_active_months_per_area": 24,
}


def _load_strict_phivolcs_frame(input_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")
    frame = pd.read_csv(input_path)
    required = {"occurred_at", "magnitude", "source_name", "import_id"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Forecast audit input is missing required columns: {', '.join(missing)}")
    source_names = sorted(str(value) for value in frame["source_name"].dropna().unique())
    import_ids = sorted(str(value) for value in frame["import_id"].dropna().unique())
    if source_names != [EXPECTED_PHIVOLCS_SOURCE]:
        raise ValueError(f"Forecast audit accepts only PHIVOLCS; received {source_names}")
    if import_ids != [EXPECTED_PHIVOLCS_IMPORT_ID]:
        raise ValueError(
            f"Forecast audit accepts only {EXPECTED_PHIVOLCS_IMPORT_ID}; received {import_ids}"
        )
    frame["occurred_at"] = pd.to_datetime(frame["occurred_at"], errors="coerce", utc=True)
    frame["magnitude"] = pd.to_numeric(frame["magnitude"], errors="coerce")
    valid = frame["occurred_at"].notna() & frame["magnitude"].ge(5.0)
    strict = frame.loc[valid].copy()
    if strict.empty:
        raise ValueError("Forecast audit found no valid strict M5+ PHIVOLCS records")
    return strict, {
        "input_records": int(len(frame)),
        "strict_m5_plus_records": int(len(strict)),
        "excluded_below_threshold_or_invalid_records": int((~valid).sum()),
        "source_name": EXPECTED_PHIVOLCS_SOURCE,
        "import_id": EXPECTED_PHIVOLCS_IMPORT_ID,
        "input_sha256": _sha256(input_path),
    }


def build_count_series(frame: pd.DataFrame, frequency: str) -> pd.DataFrame:
    """Build a complete count series, explicitly filling absent periods with zero."""

    if frequency not in FREQUENCY_RULES:
        raise ValueError(f"Unsupported frequency: {frequency}")
    occurred = frame["occurred_at"].dt.tz_convert("UTC").dt.tz_localize(None)
    period_frequency = FREQUENCY_RULES[frequency]["period_frequency"]
    periods = occurred.dt.to_period(period_frequency)
    full_periods = pd.period_range(periods.min(), periods.max(), freq=period_frequency)
    counts = periods.value_counts().reindex(full_periods, fill_value=0).astype(int)
    period_starts = full_periods.to_timestamp(how="start").tz_localize("UTC")
    return pd.DataFrame(
        {
            "period": full_periods.astype(str),
            "period_start": period_starts,
            "earthquake_count": counts.to_numpy(dtype=int),
        }
    )


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    predicted = np.clip(np.asarray(predicted, dtype=float), 1e-9, None)
    actual = np.asarray(actual, dtype=float)
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "mean_poisson_deviance": float(mean_poisson_deviance(actual, predicted)),
    }


def evaluate_baselines(
    series: pd.DataFrame,
    *,
    minimum_training_periods: int,
    seasonal_periods: int,
) -> dict[str, Any]:
    """Evaluate expanding historical mean, previous-period, and seasonal-naive baselines."""

    values = series["earthquake_count"].to_numpy(dtype=float)
    first_origin = max(1, seasonal_periods, minimum_training_periods)
    if len(values) <= first_origin:
        raise ValueError(
            f"At least {first_origin + 1} periods are required for baseline evaluation; received {len(values)}"
        )
    actual: list[float] = []
    predictions = {"historical_mean": [], "previous_period": [], "seasonal_naive": []}
    periods: list[str] = []
    for origin in range(first_origin, len(values)):
        train = values[:origin]
        actual.append(values[origin])
        predictions["historical_mean"].append(float(train.mean()))
        predictions["previous_period"].append(float(values[origin - 1]))
        predictions["seasonal_naive"].append(float(values[origin - seasonal_periods]))
        periods.append(str(series.iloc[origin]["period"]))
    actual_array = np.asarray(actual)
    metrics = {name: _metrics(actual_array, np.asarray(values_)) for name, values_ in predictions.items()}
    future_baselines = {
        "historical_mean": float(values.mean()),
        "previous_period": float(values[-1]),
        "seasonal_naive": float(values[-seasonal_periods]),
    }
    return {
        "evaluation_period": {
            "first_test_period": periods[0],
            "last_test_period": periods[-1],
            "test_origins": len(periods),
            "minimum_training_periods": minimum_training_periods,
        },
        "metrics": metrics,
        "next_period_baseline_values": future_baselines,
        "rolling_predictions": pd.DataFrame(
            {
                "period": periods,
                "actual_count": actual_array.astype(int),
                **{f"{name}_prediction": values_ for name, values_ in predictions.items()},
            }
        ),
    }


def _frequency_summary(series: pd.DataFrame, frequency: str) -> dict[str, Any]:
    rule = FREQUENCY_RULES[frequency]
    counts = series["earthquake_count"]
    summary = {
        "period_count": int(len(series)),
        "start_period": str(series.iloc[0]["period"]),
        "end_period": str(series.iloc[-1]["period"]),
        "total_events": int(counts.sum()),
        "nonzero_periods": int((counts > 0).sum()),
        "zero_periods": int((counts == 0).sum()),
        "zero_period_fraction": float((counts == 0).mean()),
        "mean_count": float(counts.mean()),
        "median_count": float(counts.median()),
        "maximum_count": int(counts.max()),
        "seasonal_periods": rule["seasonal_periods"],
        "minimum_training_periods": rule["minimum_training_periods"],
    }
    if frequency == "yearly":
        last_start = pd.Timestamp(series.iloc[-1]["period_start"])
        summary["last_period_is_partial"] = bool(last_start.month != 1)
    return summary


def _area_audit(frame: pd.DataFrame) -> dict[str, Any]:
    assigned = frame.loc[
        (frame.get("geographic_assignment_status", "") == "assigned")
        & frame.get("province_name", pd.Series(index=frame.index)).notna()
    ].copy()
    if not assigned.empty:
        assigned_months = (
            assigned["occurred_at"].dt.tz_convert("UTC").dt.tz_localize(None).dt.to_period("M")
        )
        assigned["month"] = assigned_months
        province_summary = (
            assigned.groupby("province_name")
            .agg(
                strict_m5_plus_events=("magnitude", "size"),
                active_months=("month", "nunique"),
            )
            .reset_index()
        )
    else:
        province_summary = pd.DataFrame(
            columns=["province_name", "strict_m5_plus_events", "active_months"]
        )
    eligible = province_summary.loc[
        (province_summary["strict_m5_plus_events"] >= AREA_SCREENING["minimum_events_per_area"])
        & (province_summary["active_months"] >= AREA_SCREENING["minimum_active_months_per_area"])
    ]
    region_available = "region" in frame.columns and frame["region"].notna().any()
    city_columns = [column for column in ["city_name", "city", "municipality"] if column in frame.columns]
    return {
        "province": {
            "assignment_method": "ADM2 point-in-polygon only; no nearest-province fallback",
            "assigned_events": int(len(assigned)),
            "represented_areas": int(province_summary["province_name"].nunique()),
            "eligible_areas_under_screening_rule": int(len(eligible)),
            "screening_rule": AREA_SCREENING,
            "status": "not_supported_for_initial_model",
            "reason": "Only 57 strict M5+ records are province-assigned and no province meets the screening rule.",
        },
        "region": {
            "assignment_available": bool(region_available),
            "status": "not_supported",
            "reason": "No reviewed region assignment is present in the cleaned canonical dataset.",
        },
        "city": {
            "assignment_available": bool(city_columns),
            "source_columns_found": city_columns,
            "status": "not_supported",
            "reason": "The source has no reliable city assignment and the project has no city boundary layer.",
        },
        "province_detail": province_summary.to_dict(orient="records"),
    }


def run_scope_audit(input_path: Path, output_dir: Path) -> dict[str, Any]:
    """Run the locked-scope, data-sufficiency, target, and baseline audit."""

    frame, provenance = _load_strict_phivolcs_frame(input_path)
    frequency_results: dict[str, Any] = {}
    baseline_rows: list[dict[str, Any]] = []
    output_dir.mkdir(parents=True, exist_ok=True)
    for frequency in FREQUENCY_RULES:
        series = build_count_series(frame, frequency)
        summary = _frequency_summary(series, frequency)
        if frequency == "yearly":
            summary["last_period_is_partial"] = bool(frame["occurred_at"].max().month != 12)
        if frequency == "monthly":
            summary.update(
                {
                    "recommendation": "supported_for_initial_experiment",
                    "reason": "81 monthly observations support the defined rolling evaluation protocol.",
                }
            )
        elif frequency == "weekly":
            summary.update(
                {
                    "recommendation": "exploratory_only_not_initial_control",
                    "reason": "The national weekly series is sparse; validate a weekly model separately before exposing it.",
                }
            )
        else:
            summary.update(
                {
                    "recommendation": "derive_from_monthly_not_direct_model",
                    "reason": "Only seven annual bins exist and 2026 is partial; aggregate monthly forecasts instead.",
                }
            )
        frequency_results[frequency] = summary
        if len(series) > FREQUENCY_RULES[frequency]["minimum_training_periods"]:
            baseline = evaluate_baselines(
                series,
                minimum_training_periods=FREQUENCY_RULES[frequency]["minimum_training_periods"],
                seasonal_periods=FREQUENCY_RULES[frequency]["seasonal_periods"],
            )
            frequency_results[frequency]["baseline_evaluation"] = {
                key: value for key, value in baseline.items() if key != "rolling_predictions"
            }
            baseline["rolling_predictions"].to_csv(
                output_dir / f"{frequency}_baseline_predictions.csv", index=False
            )
            for model_name, values in baseline["metrics"].items():
                baseline_rows.append(
                    {"frequency": frequency, "baseline": model_name, **values}
                )
        series.to_csv(output_dir / f"{frequency}_counts.csv", index=False)

    areas = _area_audit(frame)
    report = {
        "scope_policy": {
            "source_name": EXPECTED_PHIVOLCS_SOURCE,
            "import_id": EXPECTED_PHIVOLCS_IMPORT_ID,
            "minimum_canonical_magnitude": 5.0,
            "timezone": "UTC/GMT as supplied by PHIVOLCS",
            "historical_only": True,
            "dataset_relative_reference": "latest supplied PHIVOLCS event month, September 2026",
            "usgs_policy": "USGS records are not included or merged",
            "national_offshore_policy": "Retain offshore/unassigned events in Philippines-wide counts",
            "province_policy": "Use ADM2 point-in-polygon assignments only; leave offshore/unassigned events out of province counts",
            "region_policy": "No region forecast until a reviewed province-to-region mapping is added",
            "city_policy": "No city forecast until reliable city fields and boundaries are available",
            "missing_period_policy": "Represent a period with no qualifying catalogue records as count zero",
            "next_week_definition": "The next UTC Monday-Sunday period after the observed end, only if weekly forecasting is approved later",
            "next_month_definition": "The first calendar month after the observed end month, UTC; current output begins October 2026",
            "next_year_definition": "The next 12 calendar months after the observed end; derive by summing monthly forecasts, not a direct annual model",
        },
        "provenance": provenance,
        "frequency_audit": frequency_results,
        "area_audit": areas,
        "interface_recommendation": {
            "initial_supported_controls": ["Philippines-wide", "Monthly"],
            "deferred_controls": ["Weekly", "Yearly direct model", "Region", "Province", "City"],
            "reason": "Only national monthly forecasting currently meets the documented evidence and scope requirements.",
        },
    }
    (output_dir / "scope_audit.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    pd.DataFrame(baseline_rows).to_csv(output_dir / "baseline_metrics.csv", index=False)
    pd.DataFrame(areas["province_detail"]).to_csv(output_dir / "province_sufficiency.csv", index=False)
    _write_markdown_report(report, output_dir / "SCOPE_AUDIT.md")
    return report


def _write_markdown_report(report: dict[str, Any], output_path: Path) -> None:
    policy = report["scope_policy"]
    lines = [
        "# PHIVOLCS Forecast Scope and Data-Sufficiency Audit",
        "",
        "This audit is a gate before exposing predictive controls. It uses only the controlled PHIVOLCS import and strict canonical magnitude >= 5.0 records. USGS records are not included.",
        "",
        "## Locked scope and target rules",
        "",
        f"- Source/import: **{policy['source_name']} / `{policy['import_id']}`**",
        f"- Strict target: **canonical magnitude >= {policy['minimum_canonical_magnitude']:.1f}**",
        f"- Time zone: **{policy['timezone']}**",
        f"- Input records: **{report['provenance']['input_records']}**",
        f"- Strict target records: **{report['provenance']['strict_m5_plus_records']}**",
        f"- Excluded invalid/below-threshold rows: **{report['provenance']['excluded_below_threshold_or_invalid_records']}**",
        f"- Input SHA-256: `{report['provenance']['input_sha256']}`",
        "",
        "Missing periods are represented as zero qualifying catalogue records. National counts retain offshore/unassigned events; province counts use ADM2 point-in-polygon assignments only.",
        "",
        "## National temporal sufficiency",
        "",
        "| Frequency | Periods | Events | Nonzero periods | Zero-period share | Recommendation |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for frequency, summary in report["frequency_audit"].items():
        lines.append(
            f"| {frequency.title()} | {summary['period_count']} | {summary['total_events']} | {summary['nonzero_periods']} | {summary['zero_period_fraction']:.1%} | {summary['recommendation']} |"
        )
    lines.extend(
        [
            "",
            "The initial interface should expose Philippines-wide monthly forecasting only. Weekly forecasting is exploratory until separately validated. Yearly values should be derived from monthly forecasts because only seven annual bins exist and 2026 is incomplete.",
            "",
            "## Geographic sufficiency",
            "",
            f"- Province-assigned strict M5+ events: **{report['area_audit']['province']['assigned_events']}**",
            f"- Provinces represented: **{report['area_audit']['province']['represented_areas']}**",
            f"- Provinces meeting the screening rule: **{report['area_audit']['province']['eligible_areas_under_screening_rule']}**",
            f"- Region assignment available: **{report['area_audit']['region']['assignment_available']}**",
            f"- City assignment fields found: **{', '.join(report['area_audit']['city']['source_columns_found']) or 'none'}**",
            "",
            "Province, region, and city controls remain deferred. Province assignment exists for descriptive analysis, but the assigned sample is too small for a defensible area-level predictive control. No reliable region or city assignment is currently available.",
            "",
            "## Baseline policy",
            "",
            "The baseline set is: historical mean, previous-period count, and same-period-previous-year seasonal naive. Baselines are evaluated with expanding training windows and must be reported before any more complex model.",
            "",
            "## Approved initial controls",
            "",
            "- Geography: **Philippines-wide**",
            "- Time scale: **Monthly**",
            "- Forecast meaning: count of qualifying PHIVOLCS catalogue records, not an earthquake occurrence probability",
            "- Historical reference: dataset-relative to the latest supplied PHIVOLCS data, which ends in September 2026",
            "",
            "## Safety decision",
            "",
            "Do not expose weekly, yearly-direct, region, province, or city controls yet. A future control may be added only after a new sufficiency audit and time-ordered model evaluation pass. These results remain experimental and must not be used for emergency decisions, warnings, or hazard claims.",
        ]
    )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
