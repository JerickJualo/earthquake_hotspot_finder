import json

import pandas as pd

from app.data_pipeline.cleaning import clean_phivolcs_data, clean_usgs_data
from app.data_pipeline.geographic_processing import assign_adm2_provinces
from app.data_pipeline.schema import transform_phivolcs_to_canonical, transform_usgs_to_canonical
from app.data_pipeline.validation import validate_phivolcs_frame, validate_usgs_frame


def _source_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": ["2025-01-01T00:00:00.000Z", "2025-01-02T00:00:00.000Z"],
            "latitude": [10.0, 20.0],
            "longitude": [120.0, 130.0],
            "depth": [10.0, 20.0],
            "mag": [4.0, 5.0],
            "magType": ["mb", "mb"],
            "id": ["event-a", "event-b"],
            "updated": ["2025-01-01T01:00:00.000Z", "2025-01-02T01:00:00.000Z"],
            "place": ["10 km east of Test, Philippines", "100 km west of Test"],
            "type": ["earthquake", "earthquake"],
            "status": ["reviewed", "reviewed"],
            "net": ["us", "us"],
            "locationSource": ["us", "us"],
            "magSource": ["us", "us"],
        }
    )


def test_validation_and_canonical_mapping():
    source = _source_frame()
    report = validate_usgs_frame(source)
    assert report["row_count"] == 2
    assert report["validation_errors"] == []

    canonical = transform_usgs_to_canonical(
        source, source_name="USGS", import_id="test-import"
    )
    assert canonical.loc[0, "source_event_id"] == "event-a"
    assert canonical.loc[0, "depth_km"] == 10.0
    assert bool(canonical.loc[0, "source_place_is_philippines_label"])
    assert "source__place" in canonical.columns


def test_streaming_adm2_assignment(tmp_path):
    boundary = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "shapeName": "Test Province",
                    "shapeID": "PHL.1_1",
                    "shapeType": "ADM2",
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [[119.0, 9.0], [121.0, 9.0], [121.0, 11.0], [119.0, 11.0], [119.0, 9.0]]
                    ],
                },
            }
        ],
    }
    boundary_path = tmp_path / "test-adm2.geojson"
    boundary_path.write_text(json.dumps(boundary), encoding="utf-8")

    cleaned, _ = clean_usgs_data(
        _source_frame(), source_name="USGS", import_id="test-import"
    )
    processed, report = assign_adm2_provinces(cleaned, boundary_path)

    assert processed.loc[0, "province_name"] == "Test Province"
    assert processed.loc[0, "province_id"] == "PHL.1_1"
    assert processed.loc[0, "geographic_assignment_status"] == "assigned"
    assert processed.loc[1, "geographic_assignment_status"] == "outside_study_scope_candidate"
    assert report["assigned_rows"] == 1


def _phivolcs_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "source_row_number": [12, 13],
            "Year": [2020, 2026],
            "Month": [1, 9],
            "Day": [5, 1],
            "Hour": [18, 13],
            "Minute": [58, 22],
            "Second": [50, 28],
            "North": [6.01, 5.28],
            "East": [126.35, 126.01],
            "Depth": [58, 77],
            "Ml": [None, None],
            "Mb": [None, None],
            "Ms": [None, 4.9],
            "Mw": [5.4, 4.8],
            "Intensity Reports": ["Intensity IV - Test", None],
        }
    )


def test_phivolcs_validation_mapping_and_derived_ids():
    source = _phivolcs_frame()
    report = validate_phivolcs_frame(source)
    assert report["row_count"] == 2
    assert report["invalid_timestamp_count"] == 0
    assert report["below_source_threshold_count"] == 1

    canonical = transform_phivolcs_to_canonical(
        source, source_name="PHIVOLCS", import_id="phivolcs-test"
    )
    assert canonical.loc[0, "magnitude"] == 5.4
    assert canonical.loc[0, "magnitude_type"] == "Mw"
    assert canonical.loc[1, "magnitude"] == 4.8
    assert canonical.loc[1, "source_event_id_is_derived"]
    assert canonical["source_event_id"].is_unique
    assert canonical.loc[0, "magnitude_mw"] == 5.4
    assert canonical.loc[0, "intensity_reports"] == "Intensity IV - Test"
    assert "source__Mw" in canonical.columns

    cleaned, cleaning_report = clean_phivolcs_data(
        source, source_name="PHIVOLCS", import_id="phivolcs-test"
    )
    assert cleaning_report["retained_rows"] == 2
    assert cleaning_report["derived_source_event_id_rows"] == 2
    assert cleaned["record_validation_status"].eq("valid_required_fields").all()

