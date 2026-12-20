"""Database-backed Python and scikit-learn analytics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.eda import calculate_statistics
from app.api.filters import EarthquakeFilterParams, earthquake_filters, filtered_event_query
from app.api.query_helpers import dataframe_records, events_to_frame
from app.api.schemas import (
    ClusterAnalysisResponse,
    ForecastResponse,
    ProvinceActivityResponse,
    SummaryResponse,
)
from app.database.connection import get_db
from app.database.models import EarthquakeEvent
from app.services.clustering_service import (
    evaluate_candidate_k,
    fit_kmeans,
    prepare_geographical_coordinates,
    select_k,
    summarize_clusters,
)
from app.services.forecasting_service import (
    EXPERIMENTAL_FORECAST_MODELS,
    EXPECTED_PHIVOLCS_IMPORT_ID,
    EXPECTED_PHIVOLCS_SOURCE,
    ForecastConfig,
    forecast_from_frame,
)


router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


FORECAST_LIMITATIONS = [
    "This estimates the number of PHIVOLCS catalogue records, not whether an earthquake will happen, where it will happen, how strong it will be, or how much damage it may cause.",
    "The available catalogue is historical, limited to earthquakes of magnitude 5 and above, and ends in September 2026.",
    "Periods after the last available month are estimates based on this dataset, not live monitoring of current earthquake activity.",
    "Only Philippines-wide monthly estimates and yearly totals made from them are available. Other areas and weekly estimates are not available because the current records are not sufficient for a responsible estimate.",
]


def _all_filtered_events(session: Session, params: EarthquakeFilterParams) -> list[EarthquakeEvent]:
    return list(session.scalars(filtered_event_query(params)))


@router.get("/summary", response_model=SummaryResponse)
def summary(
    params: EarthquakeFilterParams = Depends(earthquake_filters),
    session: Session = Depends(get_db),
) -> SummaryResponse:
    events = _all_filtered_events(session, params)
    if not events:
        raise HTTPException(status_code=404, detail="No earthquake records match the filters")
    statistics = calculate_statistics(events_to_frame(events))
    return SummaryResponse.model_validate(statistics)


@router.get("/provinces", response_model=list[ProvinceActivityResponse])
def province_activity(
    params: EarthquakeFilterParams = Depends(earthquake_filters),
    session: Session = Depends(get_db),
) -> list[ProvinceActivityResponse]:
    events = _all_filtered_events(session, params)
    if not events:
        raise HTTPException(status_code=404, detail="No earthquake records match the filters")
    frame = events_to_frame(events)
    counts = (
        frame.loc[frame["province_name"].notna(), "province_name"]
        .value_counts()
        .rename_axis("province_name")
        .reset_index(name="earthquake_count")
    )
    return [ProvinceActivityResponse.model_validate(row) for row in dataframe_records(counts)]


@router.get("/forecast", response_model=ForecastResponse)
def experimental_forecast(
    import_id: str = Query(...),
    geography: str = Query("philippines"),
    area: str = Query("Philippines"),
    time_scale: str = Query("month"),
    horizon: int = Query(6, ge=1, le=12),
    model: str | None = Query(None),
    session: Session = Depends(get_db),
) -> ForecastResponse:
    """Return only approved PHIVOLCS-wide experimental count forecasts."""

    if import_id != EXPECTED_PHIVOLCS_IMPORT_ID:
        raise HTTPException(
            status_code=422,
            detail="Forecasting is restricted to the separate PHIVOLCS research import; USGS is not supported.",
        )
    if geography.lower() != "philippines" or area.strip().lower() != "philippines":
        raise HTTPException(
            status_code=422,
            detail="Only Philippines-wide forecasting is currently supported; region, province, and city forecasts are unavailable.",
        )
    if time_scale.lower() not in {"month", "year"}:
        raise HTTPException(
            status_code=422,
            detail="Weekly forecasting is experimental and unavailable. Use month or year.",
        )
    if time_scale.lower() == "year" and horizon > 3:
        raise HTTPException(
            status_code=422,
            detail="Yearly requests support at most three 12-month periods derived from monthly forecasts.",
        )
    if model is not None and model not in EXPERIMENTAL_FORECAST_MODELS:
        allowed = ", ".join(EXPERIMENTAL_FORECAST_MODELS)
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported forecast model; choose one of: {allowed}",
        )

    params = EarthquakeFilterParams(import_id=import_id)
    events = _all_filtered_events(session, params)
    if not events:
        raise HTTPException(status_code=404, detail="No PHIVOLCS records are available for forecasting")
    frame = events_to_frame(events)
    try:
        result = forecast_from_frame(
            frame,
            ForecastConfig(horizon_months=horizon if time_scale.lower() == "month" else horizon * 12),
            model_name=model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    monthly = result["monthly"]
    evaluation = result["evaluation"]
    selected_model = result["selected_model"]
    recommended_model = result["recommended_model"]
    future = result["future"].copy()
    if time_scale.lower() == "year":
        future["year_group"] = [index // 12 for index in range(len(future))]
        grouped_rows = []
        for _, group in future.groupby("year_group", sort=True):
            grouped_rows.append(
                {
                    "month": f"{group.iloc[0]['month']}–{group.iloc[-1]['month']}",
                    "forecast_count": group["forecast_count"].sum(),
                    "lower_95": group["lower_95"].sum(),
                    "upper_95": group["upper_95"].sum(),
                    "historical_mean_baseline": group["historical_mean_baseline"].sum(),
                    "previous_period_baseline": group["previous_period_baseline"].sum(),
                    "seasonal_naive_baseline": group["seasonal_naive_baseline"].sum(),
                    "model": group.iloc[0]["model"],
                    "uncertainty_method": group.iloc[0]["uncertainty_method"],
                }
            )
        forecast_rows = grouped_rows
    else:
        forecast_rows = future.to_dict(orient="records")

    def point_row(row: dict[str, object]) -> dict[str, object]:
        return {
            "period": str(row["month"]),
            "expected_count": float(row["forecast_count"]),
            "lower_95": float(row["lower_95"]),
            "upper_95": float(row["upper_95"]),
            "historical_mean_baseline": float(row["historical_mean_baseline"]),
            "previous_period_baseline": float(row["previous_period_baseline"]),
            "seasonal_naive_baseline": float(row["seasonal_naive_baseline"]),
            "model": str(row["model"]),
            "uncertainty_method": str(row["uncertainty_method"]),
            "source_name": EXPECTED_PHIVOLCS_SOURCE,
            "import_id": EXPECTED_PHIVOLCS_IMPORT_ID,
            "observed_start_month": monthly["month"].min().strftime("%Y-%m"),
            "observed_end_month": monthly["month"].max().strftime("%Y-%m"),
            "forecast_scope": "historical dataset-relative PHIVOLCS M5+ catalogue count",
            "scientific_disclaimer": "Experimental count forecast; not an earthquake prediction, warning, or hazard estimate.",
        }

    return ForecastResponse(
        source_name=EXPECTED_PHIVOLCS_SOURCE,
        import_id=EXPECTED_PHIVOLCS_IMPORT_ID,
        geography="philippines",
        area="Philippines",
        time_scale=time_scale.lower(),
        horizon=horizon,
        target="Strict PHIVOLCS catalogue records with canonical magnitude >= 5.0",
        observed_start_month=monthly["month"].min().strftime("%Y-%m"),
        observed_end_month=monthly["month"].max().strftime("%Y-%m"),
        input_record_count=len(events),
        analyzed_m5_plus_record_count=int(monthly["earthquake_count"].sum()),
        selected_model=selected_model,
        recommended_model=recommended_model,
        selected_model_is_recommended=selected_model == recommended_model,
        selected_model_reason=evaluation["selected_model_reason"],
        historical_comparison={
            "historical_mean_monthly_count": float(monthly["earthquake_count"].mean()),
            "last_observed_month_count": int(monthly["earthquake_count"].iloc[-1]),
            "same_month_previous_year_count": int(
                monthly["earthquake_count"].iloc[-12]
            ),
        },
        metrics=evaluation["metrics"],
        candidate_consistency=evaluation["candidate_consistency"],
        overdispersion_check=evaluation["overdispersion_check"],
        forecast=[point_row(row) for row in forecast_rows],
        availability_rules={
            "philippines_wide_monthly": "supported",
            "philippines_wide_yearly": "aggregate monthly forecasts only",
            "philippines_wide_weekly": "experimental and unavailable",
            "region": "unsupported",
            "province": "unsupported unless sufficiency gate passes",
            "city": "disabled",
        },
        limitations=FORECAST_LIMITATIONS,
    )


@router.get("/clusters", response_model=ClusterAnalysisResponse)
def geographic_clusters(
    params: EarthquakeFilterParams = Depends(earthquake_filters),
    min_k: int = Query(2, ge=2, le=12),
    max_k: int = Query(8, ge=2, le=12),
    include_assignments: bool = Query(False),
    session: Session = Depends(get_db),
) -> ClusterAnalysisResponse:
    if min_k > max_k:
        raise HTTPException(status_code=422, detail="min_k must not exceed max_k")
    events = _all_filtered_events(session, params)
    if not events:
        raise HTTPException(status_code=404, detail="No earthquake records match the filters")
    frame = events_to_frame(events)
    try:
        prepared = prepare_geographical_coordinates(frame)
        evaluation = evaluate_candidate_k(prepared, k_values=range(min_k, max_k + 1))
        selected_k = select_k(evaluation)
        clustered, metadata = fit_kmeans(prepared, n_clusters=selected_k)
        summaries = summarize_clusters(clustered)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    assignments = None
    if include_assignments:
        assignments = dataframe_records(
            clustered.loc[
                clustered["cluster_label"].notna(),
                [
                    "event_id",
                    "source_event_id",
                    "cluster_label",
                    "latitude",
                    "longitude",
                    "occurred_at",
                    "magnitude",
                    "depth_km",
                    "province_name",
                    "geographic_assignment_status",
                ],
            ]
        )
    return ClusterAnalysisResponse(
        selected_k=selected_k,
        eligible_record_count=int(clustered["cluster_label"].notna().sum()),
        excluded_record_count=int(clustered["cluster_label"].isna().sum()),
        silhouette_score=metadata.get("silhouette_score"),
        evaluation=dataframe_records(evaluation),
        summaries=dataframe_records(summaries),
        assignments=assignments,
    )
