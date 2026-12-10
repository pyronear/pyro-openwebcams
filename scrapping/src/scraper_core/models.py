from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ScrapedItem:
    """Représentation normalisée d'une webcam extraite par un adaptateur de source."""

    source_name: str
    url: str
    name: str
    latitude: float
    longitude: float
    external_id: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    embed_url: Optional[str] = None
    snapshot_url: Optional[str] = None
    camera_type: str = "still"
    angle_of_view: float = 90.0
    elevation: Optional[int] = None
    refresh_seconds: Optional[int] = None
    comments: Optional[str] = None
    integration_status_code: str = "pending"
    http_status: Optional[int] = None
    is_reachable: bool = False
    is_active: bool = True
    match_reason: Optional[str] = None
    extra: dict[str, Any] = field(default_factory=dict)