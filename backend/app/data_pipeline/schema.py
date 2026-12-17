"""Canonical schema and source-column mappings."""

from __future__ import annotations

from collections.abc import Mapping
import hashlib

import pandas as pd


USGS_COLUMN_MAP: Mapping[str, str] = {
    "time": "occurred_at",
    "latitude": "latitude",
    "longitude": "longitude",
    "depth": "depth_km",
    "mag": "magnitude",
    "magType": "magnitude_type",
    "id": "source_event_id",
    "updated": "source_updated_at",
    "place": "location_description",
    "type": "event_type",
    "status": "review_status",
    "net": "source_network",
    "locationSource": "location_source",
    "magSource": "magnitude_source",
    "nst": "station_count",
    "gap": "azimuthal_gap",
    "dmin": "distance_to_nearest_station",
    "rms": "rms_residual",
    "horizontalError": "horizontal_error",
    "depthError": "depth_error",
    "magError": "magnitude_error",
    "magNst": "magnitude_station_count",
}

CANONICAL_COLUMNS = [
    "source_name",
    "source_event_id",
    "import_id",
    "occurred_at",
    "source_updated_at",
    "latitude",
    "longitude",
    "depth_km",
    "magnitude",
    "magnitude_type",
    "magnitude_ml",
    "magnitude_mb",
    "magnitude_ms",
    "magnitude_mw",
    "intensity_reports",
    "location_description",
    "event_type",
    "review_status",
    "source_network",
    "location_source",
    "magnitude_source",
    "station_count",
    "azimuthal_gap",
    "distance_to_nearest_station",
    "rms_residual",
    "horizontal_error",
    "depth_error",
    "magnitude_error",
    "magnitude_station_count",
    "province_name",
    "province_id",
    "region",
    "island_group",
    "geographic_assignment_status",
    "source_place_is_philippines_label",
    "source_event_id_is_derived",
    "source_event_id_derivation",
]


def transform_usgs_to_canonical(
    source_frame: pd.DataFrame,
    *,
    source_name: str,
    import_id: str,
) -> pd.DataFrame:
    """Create canonical fields while retaining every original source column."""

    frame = source_frame.copy()
    canonical = pd.DataFrame(index=frame.index)

    for source_column, canonical_column in USGS_COLUMN_MAP.items():
        if source_column not in frame.columns:
            canonical[canonical_column] = pd.NA
        else:
            canonical[canonical_column] = frame[source_column]

    canonical["source_name"] = source_name
    canonical["import_id"] = import_id
    canonical["source_event_id"] = canonical["source_event_id"].astype("string")
    canonical["occurred_at"] = pd.to_datetime(
        canonical["occurred_at"], errors="coerce", utc=True
    )
    canonical["source_updated_at"] = pd.to_datetime(
        canonical["source_updated_at"], errors="coerce", utc=True
    )

    canonical["province_name"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["province_id"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["region"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["island_group"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["geographic_assignment_status"] = "unassigned"
    for column in [
        "magnitude_ml",
        "magnitude_mb",
        "magnitude_ms",
        "magnitude_mw",
        "intensity_reports",
    ]:
        canonical[column] = pd.NA
    canonical["source_event_id_is_derived"] = False
    canonical["source_event_id_derivation"] = "source-provided identifier"
    canonical["source_place_is_philippines_label"] = (
        canonical["location_description"]
        .fillna("")
        .astype("string")
        .str.contains("Philippines", case=False, regex=False)
    )

    for column in [
        "latitude",
        "longitude",
        "depth_km",
        "magnitude",
    ]:
        canonical[column] = pd.to_numeric(canonical[column], errors="coerce")

    # Keep canonical fields first, followed by namespaced raw source columns.
    # Namespacing prevents duplicate labels such as canonical ``latitude`` and
    # the original USGS ``latitude`` from becoming ambiguous in pandas.
    raw_frame = frame.rename(columns={column: f"source__{column}" for column in frame.columns})
    return pd.concat([canonical[CANONICAL_COLUMNS], raw_frame], axis=1)


PHIVOLCS_MAGNITUDE_COLUMNS = ("Mw", "Ms", "Mb", "Ml")


def _stable_source_event_id(row: pd.Series) -> str:
    """Create a reproducible identifier when PHIVOLCS supplies no event ID."""

    values = []
    for column in [
        "occurred_at",
        "North",
        "East",
        "Depth",
        "Ml",
        "Mb",
        "Ms",
        "Mw",
    ]:
        value = row.get(column)
        if pd.isna(value):
            values.append("")
        elif isinstance(value, pd.Timestamp):
            values.append(value.isoformat())
        else:
            values.append(str(value).strip())
    digest = hashlib.sha256("|".join(values).encode("utf-8")).hexdigest()
    return f"phivolcs-derived-{digest[:40]}"


def transform_phivolcs_to_canonical(
    source_frame: pd.DataFrame,
    *,
    source_name: str,
    import_id: str,
) -> pd.DataFrame:
    """Map the inspected PHIVOLCS workbook rows into the canonical schema.

    PHIVOLCS does not provide a native event identifier in this workbook. The
    derived ID is deterministic and explicitly marked as derived. All source
    magnitude scales and intensity text remain available as canonical fields
    and namespaced raw source columns.
    """

    frame = source_frame.copy()
    numeric_columns = ["Year", "Month", "Day", "Hour", "Minute", "Second", "North", "East", "Depth", *PHIVOLCS_MAGNITUDE_COLUMNS]
    for column in numeric_columns:
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame["occurred_at"] = pd.to_datetime(
        {
            "year": frame["Year"],
            "month": frame["Month"],
            "day": frame["Day"],
            "hour": frame["Hour"],
            "minute": frame["Minute"],
            "second": frame["Second"],
        },
        errors="coerce",
        utc=True,
    )
    for column in PHIVOLCS_MAGNITUDE_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    selected_type = frame[list(PHIVOLCS_MAGNITUDE_COLUMNS)].notna().idxmax(axis=1)
    has_magnitude = frame[list(PHIVOLCS_MAGNITUDE_COLUMNS)].notna().any(axis=1)

    canonical = pd.DataFrame(index=frame.index)
    canonical["source_name"] = source_name
    canonical["source_event_id"] = frame.apply(_stable_source_event_id, axis=1)
    canonical["import_id"] = import_id
    canonical["occurred_at"] = frame["occurred_at"]
    canonical["source_updated_at"] = pd.NaT
    canonical["latitude"] = frame["North"]
    canonical["longitude"] = frame["East"]
    canonical["depth_km"] = frame["Depth"]
    canonical["magnitude"] = frame[list(PHIVOLCS_MAGNITUDE_COLUMNS)].bfill(axis=1).iloc[:, 0]
    canonical["magnitude"] = canonical["magnitude"].where(has_magnitude, pd.NA)
    canonical["magnitude_type"] = selected_type.where(has_magnitude, pd.NA)
    canonical["magnitude_ml"] = frame["Ml"]
    canonical["magnitude_mb"] = frame["Mb"]
    canonical["magnitude_ms"] = frame["Ms"]
    canonical["magnitude_mw"] = frame["Mw"]
    canonical["intensity_reports"] = frame["Intensity Reports"]
    canonical["location_description"] = pd.NA
    canonical["event_type"] = "earthquake"
    canonical["review_status"] = "catalogue_listed"
    canonical["source_network"] = source_name
    canonical["location_source"] = source_name
    canonical["magnitude_source"] = source_name
    for column in [
        "station_count",
        "azimuthal_gap",
        "distance_to_nearest_station",
        "rms_residual",
        "horizontal_error",
        "depth_error",
        "magnitude_error",
        "magnitude_station_count",
    ]:
        canonical[column] = pd.NA
    canonical["province_name"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["province_id"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["region"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["island_group"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    canonical["geographic_assignment_status"] = "candidate_philippines_unassigned"
    canonical["source_place_is_philippines_label"] = True
    canonical["source_event_id_is_derived"] = True
    canonical["source_event_id_derivation"] = (
        "sha256(occurred_at|North|East|Depth|Ml|Mb|Ms|Mw)"
    )

    raw_frame = frame.drop(columns=["occurred_at"], errors="ignore").rename(
        columns={column: f"source__{column}" for column in frame.columns if column != "occurred_at"}
    )
    return pd.concat([canonical[CANONICAL_COLUMNS], raw_frame], axis=1)
