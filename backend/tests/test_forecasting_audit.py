import pandas as pd
import pytest

from app.services.forecasting_audit import build_count_series, evaluate_baselines


def test_build_count_series_fills_missing_months_with_zero():
    frame = pd.DataFrame(
        {
            "occurred_at": pd.to_datetime(
                ["2020-01-02T00:00:00Z", "2020-03-02T00:00:00Z"], utc=True
            ),
            "magnitude": [5.1, 5.2],
        }
    )
    result = build_count_series(frame, "monthly")
    assert result["period"].tolist() == ["2020-01", "2020-02", "2020-03"]
    assert result["earthquake_count"].tolist() == [1, 0, 1]


def test_baselines_include_mean_previous_and_seasonal_models():
    months = pd.period_range("2020-01", periods=36, freq="M")
    series = pd.DataFrame(
        {
            "period": months.astype(str),
            "period_start": months.to_timestamp().tz_localize("UTC"),
            "earthquake_count": [5 + (index % 12) for index in range(36)],
        }
    )
    result = evaluate_baselines(
        series, minimum_training_periods=24, seasonal_periods=12
    )
    assert set(result["metrics"]) == {
        "historical_mean",
        "previous_period",
        "seasonal_naive",
    }
    assert result["evaluation_period"]["test_origins"] == 12
    assert result["next_period_baseline_values"]["seasonal_naive"] == 5.0


def test_baselines_reject_short_series():
    series = pd.DataFrame(
        {
            "period": ["2020-01"] * 2,
            "period_start": pd.to_datetime(["2020-01-01", "2020-02-01"], utc=True),
            "earthquake_count": [1, 2],
        }
    )
    with pytest.raises(ValueError, match="periods are required"):
        evaluate_baselines(series, minimum_training_periods=24, seasonal_periods=12)
