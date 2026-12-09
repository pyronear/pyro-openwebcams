import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import CameraType, IntegrationStatus, Webcam

STATUSES = {
    "INTEGRATED": "integrationStatus.integrated",
    "EVALUATION": "integrationStatus.evaluation",
    "REJECTED": "integrationStatus.rejected",
}
SAMPLE_WEBCAMS_PATH = Path(__file__).with_name("sample_webcams.json")


def seed_database(session: Session) -> None:
    for code, label_key in STATUSES.items():
        status = session.scalar(
            select(IntegrationStatus).where(IntegrationStatus.code == code)
        )
        if status is None:
            session.add(
                IntegrationStatus(
                    id=uuid4().hex,
                    code=code,
                    label_key=label_key,
                )
            )

    session.flush()
    status_ids = {
        status.code: status.id
        for status in session.scalars(select(IntegrationStatus)).all()
    }

    sample_webcams = json.loads(SAMPLE_WEBCAMS_PATH.read_text())
    for sample in sample_webcams:
        existing_id = session.scalar(
            select(Webcam.id).where(Webcam.name == sample["name"])
        )
        if existing_id is not None:
            continue

        session.add(
            Webcam(
                id=uuid4().hex,
                name=sample["name"],
                url=None,
                camera_type=CameraType.PYRONEAR,
                angle_of_view=sample["angleOfView"],
                elevation=sample.get("elevation"),
                latitude=sample["latitude"],
                longitude=sample["longitude"],
                comments=sample.get("comments"),
                integration_status_id=status_ids[
                    sample["integrationStatusCode"]
                ],
            )
        )
    session.commit()


def run_seed() -> None:
    with Session(get_engine()) as session:
        seed_database(session)


if __name__ == "__main__":
    run_seed()
