import pandas as pd
import pytest

from app.services.forecasting_service import (
    ForecastConfig,
    evaluate_models,
    forecast_future,
    load_monthly_counts,
    run_forecast,
)


def _monthly_frame(months=36):
    dates = pd.date_range("2020-01-01", periods=months, freq="MS", tz="UTC")
    return pd.DataFrame(
        {
            "month": dates,
            "earthquake_count": [5 + (index % 12) for index in range(months)],
        }
    )


def test_forecast_evaluation_is_time_ordered_and_returns_both_models():
    result = evaluate_models(
        _monthly_frame(), ForecastConfig(minimum_training_months=24)
    )
    assert result["evaluation_period"]["first_test_month"] == "2022-01"
    assert result["evaluation_period"]["one_step_origins"] == 12
    assert set(result["metrics"]) == {
        "historical_mean",
        "previous_period",
        "seasonal_naive",
        "poisson_regression",
        "negative_binomial",
    }
    assert result["selected_model"] in result["metrics"]
    assert set(result["candidate_consistency"]) == {
        "poisson_regression",
        "negative_binomial",
    }
    assert result["overdispersion_check"]["negative_binomial_justified"]


def test_forecast_future_returns_dataset_relative_months():
    result = forecast_future(
        _monthly_frame(), ForecastConfig(horizon_months=3), "seasonal_naive"
    )
    assert result["month"].tolist() == ["2023-01", "2023-02", "2023-03"]
    assert (result["forecast_count"] >= 0).all()
    assert (result["lower_95"] <= result["upper_95"]).all()
    assert "historical_mean_baseline" in result


def test_load_monthly_counts_fills_missing_months(tmp_path):
    input_path = tmp_path / "cleaned.csv"
    pd.DataFrame(
        {
            "occurred_at": ["2020-01-02T00:00:00Z", "2020-03-02T00:00:00Z"],
            "magnitude": [5.1, 5.2],
        }
    ).to_csv(input_path, index=False)
    result = load_monthly_counts(input_path)
    assert result["month"].dt.strftime("%Y-%m").tolist() == ["2020-01", "2020-02", "2020-03"]
    assert result["earthquake_count"].tolist() == [1, 0, 1]


def test_evaluation_rejects_short_series():
    with pytest.raises(ValueError, match="monthly observations"):
        evaluate_models(_monthly_frame(12), ForecastConfig(minimum_training_months=24))


def test_run_forecast_rejects_non_phivolcs_or_mixed_import(tmp_path):
    dates = pd.date_range("2020-01-01", periods=36, freq="MS", tz="UTC")
    input_path = tmp_path / "cleaned.csv"
    pd.DataFrame(
        {
            "occurred_at": dates,
            "magnitude": [5.1] * 36,
            "source_name": ["USGS"] * 36,
            "import_id": ["usgs-2025-development-v1"] * 36,
        }
    ).to_csv(input_path, index=False)
    with pytest.raises(ValueError, match="PHIVOLCS source"):
        run_forecast(input_path, tmp_path / "outputs")
