from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ScrapedItem:
    """Représentation normalisée d'une webcam extraite par un adaptateur de source.

    Les champs `name` à `activity_status` correspondent à `WebcamCreate` côté backend ;
    les autres servent au suivi du scraping (export JSON, logs).
    Le type de caméra et le statut d'intégration ne sont pas ici : c'est le backend
    qui les fixe (`COMMUNAUTAIRE`, `EVALUATION`).
    """

    source_name: str
    url: str
    name: str
    latitude: float
    longitude: float
    angle_of_view: float = 90.0
    elevation: Optional[int] = None
    refresh_minutes: Optional[int] = None
    media_type: Optional[str] = None
    activity_status: Optional[str] = None
    external_id: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    embed_url: Optional[str] = None
    snapshot_url: Optional[str] = None
    http_status: Optional[int] = None
    is_reachable: bool = False
    error: Optional[str] = None
    match_reason: Optional[str] = None
    # Suivi du calcul de fréquence : date du dernier média (heure de Paris, ISO 8601)
    # et écarts mesurés en minutes entre les derniers médias.
    last_media_at: Optional[str] = None
    refresh_intervals: list[int] = field(default_factory=list)
