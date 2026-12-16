import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import Base, CameraType, IntegrationStatus, Webcam
from app.seed import seed_database


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "false")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                IntegrationStatus(
                    id="status-integrated",
                    code="INTEGRATED",
                    label_key="integrationStatus.integrated",
                ),
                IntegrationStatus(
                    id="status-evaluation",
                    code="EVALUATION",
                    label_key="integrationStatus.evaluation",
                ),
                IntegrationStatus(
                    id="status-rejected",
                    code="REJECTED",
                    label_key="integrationStatus.rejected",
                ),
            ]
        )
        session.commit()

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_health_does_not_require_database(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "false")
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok"}


def test_carbon_status_is_available_and_disabled_by_default(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "false")
    with TestClient(app) as client:
        status = client.get("/api/v1/carbon").json()

    assert status["enabled"] is False
    assert status["tracking"] is False
    assert status["projectName"] == "pyro-openwebcams-backend"


def test_carbon_summary_returns_latest_or_total_csv_data(client, tmp_path, monkeypatch):
    monkeypatch.setenv("CODECARBON_OUTPUT_DIR", str(tmp_path))
    (tmp_path / "emissions.csv").write_text(
        "timestamp,run_id,duration,emissions,energy_consumed,cpu_energy,"
        "gpu_energy,ram_energy,water_consumed,tracking_mode\n"
        "2026-12-16T12:00:00,run-1,10,0.001,0.002,0.001,0,0.001,0.1,machine\n"
        "2026-12-16T12:01:00,run-2,20,0.003,0.004,0.002,0.001,0.001,0.2,machine\n",
        encoding="utf-8",
    )

    latest = client.get("/api/v1/carbon/summary")
    total = client.get("/api/v1/carbon/summary?mode=total")

    assert latest.status_code == 200
    assert latest.json()["runId"] == "run-2"
    assert latest.json()["energyBreakdownKwh"]["cpu"] == 0.002
    assert total.status_code == 200
    assert total.json()["timestamp"] == "2026-12-16T12:00:00"
    assert total.json()["emissionsKg"] == pytest.approx(0.001)
    assert total.json()["energyKwh"] == pytest.approx(0.002)
    assert total.json()["energyBreakdownPercent"]["cpu"] == pytest.approx(50)


def test_carbon_summary_returns_not_found_without_csv(client, tmp_path, monkeypatch):
    monkeypatch.setenv("CODECARBON_OUTPUT_DIR", str(tmp_path))

    response = client.get("/api/v1/carbon/summary")

    assert response.status_code == 404


def test_seed_preserves_legacy_samples_and_is_idempotent():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_database(session)
        assert session.scalar(select(func.count()).select_from(Webcam)) == 70
        assert (
            session.scalar(select(func.count()).select_from(IntegrationStatus))
            == 3
        )
        laluque = session.scalar(
            select(Webcam).where(Webcam.name == "laluque-01")
        )
        assert laluque is not None
        assert laluque.longitude == -1.00233491890109

        seed_database(session)
        assert session.scalar(select(func.count()).select_from(Webcam)) == 70

    Base.metadata.drop_all(engine)
    engine.dispose()


def test_create_webcam_and_list(client):
    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "community-cam-01",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
            "elevation": 100,
            "refreshMinutes": 10,
            "mediaType": "IMAGE",
            "activityStatus": "SUSPECTED_INACTIVE",
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["cameraType"] == "COMMUNAUTAIRE"
    assert created["refreshMinutes"] == 10
    assert created["mediaType"] == "IMAGE"
    assert created["activityStatus"] == "SUSPECTED_INACTIVE"
    assert created["integrationStatus"]["code"] == "EVALUATION"
    assert len(created["id"]) == 32

    list_response = client.get("/api/v1/webcams")
    assert list_response.status_code == 200
    assert [webcam["name"] for webcam in list_response.json()] == [
        "community-cam-01"
    ]


def test_duplicate_name_returns_conflict(client):
    payload = {
        "name": "community-cam-01",
        "url": "https://example.org/camera",
        "angleOfView": 90,
        "latitude": 45,
        "longitude": 5,
    }

    assert client.post("/api/v1/webcams", json=payload).status_code == 201
    response = client.post(
        "/api/v1/webcams",
        json={**payload, "url": "https://example.org/another-camera"},
    )

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["code"] == "duplicate"
    assert detail["field"] == "name"
    assert detail["url"] == "https://example.org/camera"
    assert len(detail["id"]) == 32


def test_home_summary_counts_only_supported_statuses(client):
    client.post(
        "/api/v1/webcams",
        json={
            "name": "community-cam-01",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
        },
    )

    response = client.get("/api/v1/webcams/home")

    assert response.status_code == 200
    assert response.json()["totalWebcams"] == 1
    assert response.json()["integratedPercentage"] == 0


def test_home_percentage_rounds_half_up(client):
    session_generator = app.dependency_overrides[get_db]()
    session = next(session_generator)
    try:
        for index in range(8):
            status_id = "status-integrated" if index == 0 else "status-evaluation"
            session.add(
                Webcam(
                    id=f"webcam-{index}",
                    name=f"webcam-{index}",
                    url=None,
                    camera_type=CameraType.PYRONEAR,
                    angle_of_view=90,
                    latitude=45,
                    longitude=5,
                    integration_status_id=status_id,
                )
            )
        session.commit()
    finally:
        session_generator.close()

    response = client.get("/api/v1/webcams/home")

    assert response.status_code == 200
    assert response.json()["integratedPercentage"] == 13


def test_invalid_coordinates_are_rejected(client):
    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "invalid-cam",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 91,
            "longitude": 5,
        },
    )

    assert response.status_code == 422


def test_refresh_minutes_must_be_positive(client):
    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "zero-refresh-cam",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
            "refreshMinutes": 0,
        },
    )

    assert response.status_code == 422


def create_camera(client) -> dict:
    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "community-cam-01",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
            "refreshMinutes": 10,
            "mediaType": "IMAGE",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_patch_updates_only_the_fields_sent(client):
    webcam = create_camera(client)

    response = client.patch(
        f"/api/v1/webcams/{webcam['id']}",
        json={"activityStatus": "INACTIVE"},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["activityStatus"] == "INACTIVE"
    assert updated["refreshMinutes"] == 10
    assert updated["mediaType"] == "IMAGE"


def test_patch_null_clears_a_value(client):
    webcam = create_camera(client)

    response = client.patch(
        f"/api/v1/webcams/{webcam['id']}",
        json={"refreshMinutes": None, "mediaType": "LIVE"},
    )

    assert response.status_code == 200
    assert response.json()["refreshMinutes"] is None
    assert response.json()["mediaType"] == "LIVE"


def test_patch_rejects_other_fields_and_invalid_values(client):
    webcam = create_camera(client)
    url = f"/api/v1/webcams/{webcam['id']}"

    assert client.patch(url, json={"name": "renamed"}).status_code == 422
    assert client.patch(url, json={"refreshMinutes": 0}).status_code == 422
    assert client.get("/api/v1/webcams").json()[0]["name"] == "community-cam-01"


def test_patch_unknown_webcam_returns_404(client):
    response = client.patch(
        "/api/v1/webcams/unknown", json={"activityStatus": "ACTIVE"}
    )

    assert response.status_code == 404


def test_url_is_stored_normalized(client):
    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "community-cam-01",
            "url": "HTTPS://Example.org/camera/",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
        },
    )

    assert response.status_code == 201
    assert response.json()["url"] == "https://example.org/camera"


@pytest.mark.parametrize(
    "variant",
    [
        "https://example.org/camera/",
        "http://example.org/camera",
        "https://EXAMPLE.org/camera",
    ],
)
def test_url_variants_are_duplicates(client, variant):
    webcam = create_camera(client)

    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "another-name",
            "url": variant,
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"]["field"] == "url"
    assert response.json()["detail"]["id"] == webcam["id"]


def test_url_is_checked_before_name(client):
    create_camera(client)

    response = client.post(
        "/api/v1/webcams",
        json={
            "name": "community-cam-01",
            "url": "https://example.org/camera",
            "angleOfView": 90,
            "latitude": 45,
            "longitude": 5,
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"]["field"] == "url"
