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
def client():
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


def test_health_does_not_require_database():
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok"}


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
    assert response.json()["detail"] == {
        "code": "duplicate",
        "field": "name",
    }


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

