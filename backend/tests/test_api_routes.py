from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, get_db
from app.database.models import DatasetImport, EarthquakeEvent
from app.main import app
from app.services.forecasting_service import EXPECTED_PHIVOLCS_IMPORT_ID, EXPECTED_PHIVOLCS_SOURCE


def _seed_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    now = datetime.now(timezone.utc)
    with factory() as session:
        session.add(
            DatasetImport(
                import_id="test-import",
                source_name="USGS",
                source_filename="test.csv",
                source_sha256="a" * 64,
                dataset_version="test",
                status="success",
                row_count=6,
                started_at=now,
                completed_at=now,
                created_at=now,
            )
        )
        for index, (latitude, longitude, province, status, magnitude) in enumerate(
            [
                (10.0, 120.0, "Test Province", "assigned", 4.0),
                (10.2, 120.2, "Test Province", "assigned", 4.5),
                (20.0, 125.0, "North Province", "assigned", 5.0),
                (20.2, 125.2, "North Province", "assigned", 5.2),
                (11.0, 126.0, None, "offshore_or_unassigned", 4.2),
                (21.0, 127.0, None, "outside_study_scope_candidate", 4.1),
            ],
            start=1,
        ):
            session.add(
                EarthquakeEvent(
                    import_id="test-import",
                    source_name="USGS",
                    source_event_id=f"event-{index}",
                    occurred_at=datetime(2025, 1, index, tzinfo=timezone.utc),
                    latitude=latitude,
                    longitude=longitude,
                    depth_km=10.0 + index,
                    magnitude=magnitude,
                    magnitude_type="mb",
                    province_name=province,
                    geographic_assignment_status=status,
                    source_place_is_philippines_label=status != "outside_study_scope_candidate",
                    record_validation_status="valid_required_fields",
                    source_payload={"id": f"event-{index}"},
                    created_at=now,
                )
            )
        session.commit()
    return engine, factory


def _seed_phivolcs_forecast_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    now = datetime.now(timezone.utc)
    with factory() as session:
        session.add(
            DatasetImport(
                import_id=EXPECTED_PHIVOLCS_IMPORT_ID,
                source_name=EXPECTED_PHIVOLCS_SOURCE,
                source_filename="phivolcs-test.csv",
                source_sha256="b" * 64,
                dataset_version="test",
                status="success",
                row_count=108,
                started_at=now,
                completed_at=now,
                created_at=now,
            )
        )
        event_index = 1
        for month_index in range(36):
            year = 2020 + month_index // 12
            month = month_index % 12 + 1
            for event_offset in range(month_index % 5 + 1):
                session.add(
                    EarthquakeEvent(
                        import_id=EXPECTED_PHIVOLCS_IMPORT_ID,
                        source_name=EXPECTED_PHIVOLCS_SOURCE,
                        source_event_id=f"phivolcs-event-{event_index}",
                        occurred_at=datetime(year, month, 15, tzinfo=timezone.utc),
                        latitude=12.0 + event_offset / 100,
                        longitude=122.0 + event_offset / 100,
                        depth_km=10.0,
                        magnitude=5.1,
                        magnitude_type="Mw",
                        province_name="Test Province",
                        geographic_assignment_status="assigned",
                        source_place_is_philippines_label=True,
                        record_validation_status="valid_required_fields",
                        source_payload={"id": f"phivolcs-event-{event_index}"},
                        created_at=now,
                    )
                )
                event_index += 1
        session.commit()
    return engine, factory


def test_api_filters_and_analytics():
    engine, factory = _seed_session()

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        response = client.get(
            "/api/v1/earthquakes",
            params={"min_magnitude": 4.5, "page_size": 2},
        )
        assert response.status_code == 200
        assert response.json()["total"] == 3
        assert len(response.json()["data"]) == 2

        detail = client.get("/api/v1/earthquakes/1")
        assert detail.status_code == 200
        assert detail.json()["source_event_id"] == "event-1"

        summary = client.get("/api/v1/analytics/summary", params={"import_id": "test-import"})
        assert summary.status_code == 200
        assert summary.json()["record_count"] == 6

        provinces = client.get("/api/v1/analytics/provinces")
        assert provinces.status_code == 200
        assert provinces.json()[0]["province_name"] == "Test Province"

        clusters = client.get(
            "/api/v1/analytics/clusters",
            params={"min_k": 2, "max_k": 3, "include_assignments": True},
        )
        assert clusters.status_code == 200
        assert clusters.json()["eligible_record_count"] == 5
        assert clusters.json()["excluded_record_count"] == 1
        assert clusters.json()["assignments"]

        ready = client.get("/api/v1/system/ready")
        assert ready.status_code == 200
        assert ready.json()["database"] == "ok"

        missing = client.get("/api/v1/earthquakes/9999")
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_forecast_endpoint_supports_only_approved_phivolcs_scope():
    engine, factory = _seed_phivolcs_forecast_session()

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        monthly = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "horizon": 2},
        )
        assert monthly.status_code == 200
        monthly_payload = monthly.json()
        assert monthly_payload["source_name"] == EXPECTED_PHIVOLCS_SOURCE
        assert monthly_payload["forecast"][0]["period"] == "2023-01"
        assert len(monthly_payload["forecast"]) == 2
        assert monthly_payload["forecast"][0]["lower_95"] >= 0
        assert monthly_payload["forecast"][0]["upper_95"] >= monthly_payload["forecast"][0]["expected_count"]

        poisson = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "model": "poisson_regression", "horizon": 2},
        )
        assert poisson.status_code == 200
        poisson_payload = poisson.json()
        assert poisson_payload["selected_model"] == "poisson_regression"
        assert poisson_payload["recommended_model"] == "historical_mean"
        assert poisson_payload["selected_model_is_recommended"] is False
        assert poisson_payload["forecast"][0]["model"] == "poisson_regression"

        invalid_model = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "model": "random_forest"},
        )
        assert invalid_model.status_code == 422

        yearly = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "time_scale": "year", "horizon": 1},
        )
        assert yearly.status_code == 200
        assert yearly.json()["forecast"][0]["period"] == "2023-01–2023-12"

        weekly = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "time_scale": "week"},
        )
        assert weekly.status_code == 422

        province = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": EXPECTED_PHIVOLCS_IMPORT_ID, "geography": "province", "area": "Test Province"},
        )
        assert province.status_code == 422

        usgs = client.get(
            "/api/v1/analytics/forecast",
            params={"import_id": "usgs-2025-development-v1"},
        )
        assert usgs.status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
