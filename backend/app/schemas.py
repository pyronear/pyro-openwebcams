from pydantic import AnyUrl, BaseModel, ConfigDict, Field

from app.models import ActivityStatus, CameraType, MediaType


class IntegrationStatusRead(BaseModel):
    id: str
    code: str
    labelKey: str = Field(validation_alias="label_key")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class WebcamRead(BaseModel):
    id: str
    name: str
    url: str | None
    cameraType: CameraType = Field(validation_alias="camera_type")
    angleOfView: float = Field(validation_alias="angle_of_view")
    elevation: int | None
    latitude: float
    longitude: float
    refreshMinutes: int | None = Field(validation_alias="refresh_minutes")
    mediaType: MediaType | None = Field(validation_alias="media_type")
    activityStatus: ActivityStatus | None = Field(
        validation_alias="activity_status"
    )
    comments: str | None
    integrationStatus: IntegrationStatusRead = Field(
        validation_alias="integration_status"
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HomeWebcamRead(BaseModel):
    id: str
    name: str
    url: str | None
    cameraType: CameraType = Field(validation_alias="camera_type")
    latitude: float
    longitude: float
    integrationStatus: IntegrationStatusRead = Field(
        validation_alias="integration_status"
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HomeDataRead(BaseModel):
    integratedPercentage: int
    totalWebcams: int
    webcams: list[HomeWebcamRead]


class WebcamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    url: AnyUrl
    angleOfView: float = Field(gt=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    elevation: int | None = None
    refreshMinutes: int | None = Field(default=None, gt=0)
    mediaType: MediaType | None = None
    activityStatus: ActivityStatus | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class WebcamUpdate(BaseModel):
    """Partial update of the fields a scraper measures on a known webcam.

    Only the fields present in the request are changed; an explicit null clears
    a value. Identity, position and integration status cannot be changed here,
    and any other field is rejected.
    """

    refreshMinutes: int | None = Field(default=None, gt=0)
    mediaType: MediaType | None = None
    activityStatus: ActivityStatus | None = None

    model_config = ConfigDict(extra="forbid")
