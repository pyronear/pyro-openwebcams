from math import floor
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import CameraType, IntegrationStatus, Webcam
from app.schemas import (
    HomeDataRead,
    HomeWebcamRead,
    IntegrationStatusRead,
    WebcamCreate,
    WebcamRead,
    WebcamUpdate,
)
from app.urls import normalize_webcam_url, url_variants

router = APIRouter(prefix="/api/v1/webcams", tags=["webcams"])
HOME_STATUS_CODES = {"INTEGRATED", "EVALUATION", "REJECTED"}
# WebcamUpdate field -> Webcam attribute.
UPDATABLE_FIELDS = {
    "refreshMinutes": "refresh_minutes",
    "mediaType": "media_type",
    "activityStatus": "activity_status",
}


def _webcams_with_status(db: Session) -> list[Webcam]:
    return list(
        db.scalars(
            select(Webcam)
            .options(joinedload(Webcam.integration_status))
            .order_by(Webcam.name.asc())
        ).all()
    )


@router.get("", response_model=list[WebcamRead])
def list_webcams(db: Session = Depends(get_db)) -> list[Webcam]:
    return _webcams_with_status(db)


@router.get("/home", response_model=HomeDataRead)
def get_home_data(db: Session = Depends(get_db)) -> HomeDataRead:
    webcams = [
        webcam
        for webcam in _webcams_with_status(db)
        if webcam.integration_status.code in HOME_STATUS_CODES
    ]
    integrated_count = sum(
        webcam.integration_status.code == "INTEGRATED" for webcam in webcams
    )
    total_webcams = len(webcams)
    percentage = (
        floor(integrated_count / total_webcams * 100 + 0.5)
        if total_webcams
        else 0
    )

    home_webcams = [
        HomeWebcamRead(
            id=webcam.id,
            name=webcam.name,
            url=webcam.url,
            cameraType=webcam.camera_type,
            latitude=webcam.latitude,
            longitude=webcam.longitude,
            integrationStatus=IntegrationStatusRead.model_validate(
                webcam.integration_status
            ),
        )
        for webcam in webcams
    ]
    return HomeDataRead(
        integratedPercentage=percentage,
        totalWebcams=total_webcams,
        webcams=home_webcams,
    )


@router.post("", response_model=WebcamRead, status_code=status.HTTP_201_CREATED)
def create_webcam(
    payload: WebcamCreate, db: Session = Depends(get_db)
) -> Webcam:
    url = normalize_webcam_url(str(payload.url))

    # The URL is checked first: it identifies the camera, the name is a label.
    # The conflict names the existing webcam (id and url), so that a client can
    # tell whether it is the same camera and update it with PATCH.
    for field, condition in (
        ("url", Webcam.url.in_(url_variants(url))),
        ("name", Webcam.name == payload.name),
    ):
        existing = db.execute(
            select(Webcam.id, Webcam.url).where(condition)
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "duplicate",
                    "field": field,
                    "id": existing.id,
                    "url": existing.url,
                },
            )

    evaluation_status = db.scalar(
        select(IntegrationStatus).where(IntegrationStatus.code == "EVALUATION")
    )
    if evaluation_status is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "integration_statuses_not_seeded"},
        )

    webcam = Webcam(
        id=uuid4().hex,
        name=payload.name.strip(),
        url=url,
        camera_type=CameraType.COMMUNAUTAIRE,
        angle_of_view=payload.angleOfView,
        latitude=payload.latitude,
        longitude=payload.longitude,
        elevation=payload.elevation,
        refresh_minutes=payload.refreshMinutes,
        media_type=payload.mediaType,
        activity_status=payload.activityStatus,
        integration_status=evaluation_status,
    )
    db.add(webcam)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        constraint_name = getattr(
            getattr(error.orig, "diag", None), "constraint_name", None
        )
        field = {
            "Webcam_name_key": "name",
            "Webcam_url_key": "url",
        }.get(constraint_name, "unknown")
        if field == "unknown":
            raise error

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "duplicate", "field": field},
        ) from error

    db.refresh(webcam)
    return webcam


@router.patch("/{webcam_id}", response_model=WebcamRead)
def update_webcam(
    webcam_id: str, payload: WebcamUpdate, db: Session = Depends(get_db)
) -> Webcam:
    webcam = db.get(Webcam, webcam_id)
    if webcam is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found"},
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(webcam, UPDATABLE_FIELDS[field], value)
    db.commit()
    db.refresh(webcam)
    return webcam
