from enum import StrEnum

import requests

from scraper_core.models import ScrapedItem

WEBCAMS_PATH = "/api/v1/webcams"


class SubmitOutcome(StrEnum):
    CREATED = "créée"
    DUPLICATE_URL = "déjà en base (même URL)"
    DUPLICATE_NAME = "déjà en base (même nom)"
    SKIPPED = "non envoyée (dry run)"


def to_webcam_create(item: ScrapedItem) -> dict:
    """Corps de requête attendu par `POST /api/v1/webcams` (`WebcamCreate`)."""
    return {
        "name": item.name,
        "url": item.url,
        "angleOfView": item.angle_of_view,
        "latitude": item.latitude,
        "longitude": item.longitude,
        "elevation": item.elevation,
        "refreshMinutes": item.refresh_minutes,
        "mediaType": item.media_type,
        "activityStatus": item.activity_status,
    }


class ApiWebcamStore:
    """Soumet les webcams au backend FastAPI, qui valide et enregistre.

    Le backend crée chaque webcam en `COMMUNAUTAIRE` / `EVALUATION` et refuse les
    doublons (409) : relancer le scraper n'écrase donc jamais une webcam existante.
    """

    def __init__(self, api_url: str, session: requests.Session | None = None) -> None:
        self.endpoint = api_url.rstrip("/") + WEBCAMS_PATH
        self.session = session or requests.Session()

    def submit(self, item: ScrapedItem) -> SubmitOutcome:
        resp = self.session.post(self.endpoint, json=to_webcam_create(item), timeout=15)
        if resp.status_code == 409:
            field = resp.json().get("detail", {}).get("field")
            if field == "name":
                return SubmitOutcome.DUPLICATE_NAME
            return SubmitOutcome.DUPLICATE_URL
        resp.raise_for_status()
        return SubmitOutcome.CREATED


class DryRunStore:
    """N'envoie rien : pour tester le scraping sans backend."""

    def submit(self, item: ScrapedItem) -> SubmitOutcome:
        return SubmitOutcome.SKIPPED
