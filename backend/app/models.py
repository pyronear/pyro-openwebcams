from enum import Enum

from sqlalchemy import Enum as SqlEnum
from sqlalchemy import Double, ForeignKey, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class CameraType(str, Enum):
    PYRONEAR = "PYRONEAR"
    COMMUNAUTAIRE = "COMMUNAUTAIRE"


camera_type_enum = SqlEnum(
    CameraType,
    name="CameraType",
    values_callable=lambda enum_type: [item.value for item in enum_type],
)


class IntegrationStatus(Base):
    __tablename__ = "IntegrationStatus"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    label_key: Mapped[str] = mapped_column("labelKey", Text, nullable=False)

    webcams: Mapped[list["Webcam"]] = relationship(
        back_populates="integration_status"
    )


class Webcam(Base):
    __tablename__ = "Webcam"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    url: Mapped[str | None] = mapped_column(Text, unique=True)
    camera_type: Mapped[CameraType] = mapped_column(
        "cameraType", camera_type_enum, nullable=False
    )
    angle_of_view: Mapped[float] = mapped_column(
        "angleOfView", Double, nullable=False
    )
    elevation: Mapped[int | None] = mapped_column(Integer)
    latitude: Mapped[float] = mapped_column(Double, nullable=False)
    longitude: Mapped[float] = mapped_column(Double, nullable=False)
    refresh_seconds: Mapped[int | None] = mapped_column("refreshSeconds", Integer)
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
