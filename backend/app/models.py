from enum import Enum

from sqlalchemy import Enum as SqlEnum
from sqlalchemy import Double, ForeignKey, Index, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class CameraType(str, Enum):
    PYRONEAR = "PYRONEAR"
    COMMUNAUTAIRE = "COMMUNAUTAIRE"


class MediaType(str, Enum):
    """What the webcam publishes."""

    IMAGE = "IMAGE"  # still pictures taken at a fixed interval
    VIDEO = "VIDEO"  # short clips recorded at a fixed interval
    LIVE = "LIVE"  # continuous live stream: no refresh interval


class ActivityStatus(str, Enum):
    """Whether the webcam still publishes, from the age of its latest media."""

    ACTIVE = "ACTIVE"  # latest media less than 1 day old
    SUSPECTED_INACTIVE = "SUSPECTED_INACTIVE"  # latest media 1 to 10 days old
    INACTIVE = "INACTIVE"  # latest media more than 10 days old


def _enum_values(enum_type: type[Enum]) -> list[str]:
    return [item.value for item in enum_type]


camera_type_enum = SqlEnum(
    CameraType, name="CameraType", values_callable=_enum_values
)
media_type_enum = SqlEnum(MediaType, name="MediaType", values_callable=_enum_values)
activity_status_enum = SqlEnum(
    ActivityStatus, name="ActivityStatus", values_callable=_enum_values
)


class IntegrationStatus(Base):
    __tablename__ = "IntegrationStatus"
    # Uniqueness is a unique index (not a constraint) named like the one Prisma
    # created, so databases created by Prisma and by Alembic are identical.
    __table_args__ = (
        Index("IntegrationStatus_code_key", "code", unique=True),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    label_key: Mapped[str] = mapped_column("labelKey", Text, nullable=False)

    webcams: Mapped[list["Webcam"]] = relationship(
        back_populates="integration_status"
    )


class Webcam(Base):
    __tablename__ = "Webcam"
    __table_args__ = (
        Index("Webcam_name_key", "name", unique=True),
        Index("Webcam_url_key", "url", unique=True),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    camera_type: Mapped[CameraType] = mapped_column(
        "cameraType", camera_type_enum, nullable=False
    )
    angle_of_view: Mapped[float] = mapped_column(
        "angleOfView", Double, nullable=False
    )
    elevation: Mapped[int | None] = mapped_column(Integer)
    latitude: Mapped[float] = mapped_column(Double, nullable=False)
    longitude: Mapped[float] = mapped_column(Double, nullable=False)
    refresh_minutes: Mapped[int | None] = mapped_column("refreshMinutes", Integer)
    media_type: Mapped[MediaType | None] = mapped_column(
        "mediaType", media_type_enum
    )
    activity_status: Mapped[ActivityStatus | None] = mapped_column(
        "activityStatus", activity_status_enum
    )
    comments: Mapped[str | None] = mapped_column(Text)
    integration_status_id: Mapped[str] = mapped_column(
        "integrationStatusId",
        ForeignKey(
            "IntegrationStatus.id",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    integration_status: Mapped[IntegrationStatus] = relationship(
        back_populates="webcams"
    )
