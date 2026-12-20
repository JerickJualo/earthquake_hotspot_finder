"""Pydantic response schemas for the public API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class EarthquakeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: int
    import_id: str
    source_name: str
    source_event_id: str
    occurred_at: datetime
    source_updated_at: datetime | None = None
    latitude: float
    longitude: float
    depth_km: float | None = None
    magnitude: float | None = None
    magnitude_type: str | None = None
    magnitude_ml: float | None = None
    magnitude_mb: float | None = None
    magnitude_ms: float | None = None
    magnitude_mw: float | None = None
    intensity_reports: str | None = None
    location_description: str | None = None
    province_name: str | None = None
    province_id: str | None = None
    geographic_assignment_status: str | None = None
    record_validation_status: str | None = None
    source_event_id_is_derived: bool | None = None


class EarthquakePage(BaseModel):
    data: list[EarthquakeResponse]
    page: int
    page_size: int
    total: int
    total_pages: int


class ProvinceActivityResponse(BaseModel):
    province_name: str
    earthquake_count: int


class SummaryResponse(BaseModel):
    record_count: int
    date_min_utc: str | None
    date_max_utc: str | None
    numeric_summary: dict[str, dict[str, Any]]
    magnitude_type_counts: dict[str, int]
    geographic_assignment_counts: dict[str, int]
    assigned_province_count: int
    monthly_activity: list[dict[str, Any]]
    province_activity: list[dict[str, Any]]
    magnitude_distribution: list[dict[str, Any]]
    depth_distribution: list[dict[str, Any]]


class ClusterAnalysisResponse(BaseModel):
    selected_k: int
    eligible_record_count: int
    excluded_record_count: int
    silhouette_score: float | None
    evaluation: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    assignments: list[dict[str, Any]] | None = None


class ForecastPointResponse(BaseModel):
    period: str
    expected_count: float
    lower_95: float
    upper_95: float
    historical_mean_baseline: float
    previous_period_baseline: float
    seasonal_naive_baseline: float
    model: str
    uncertainty_method: str
    source_name: str
    import_id: str
    observed_start_month: str
    observed_end_month: str
    forecast_scope: str
    scientific_disclaimer: str


class ForecastResponse(BaseModel):
    source_name: str
    import_id: str
    geography: str
    area: str
    time_scale: str
    horizon: int
    target: str
    observed_start_month: str
    observed_end_month: str
    input_record_count: int
    analyzed_m5_plus_record_count: int
    selected_model: str
    recommended_model: str
    selected_model_is_recommended: bool
    selected_model_reason: str
    historical_comparison: dict[str, Any]
    metrics: dict[str, dict[str, float]]
    candidate_consistency: dict[str, dict[str, Any]]
    overdispersion_check: dict[str, Any]
    forecast: list[ForecastPointResponse]
    availability_rules: dict[str, str]
    limitations: list[str]
