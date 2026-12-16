from enum import StrEnum

import requests

from scraper_core.models import ScrapedItem

WEBCAMS_PATH = "/api/v1/webcams"


class SubmitOutcome(StrEnum):
    CREATED = "créée"
    UPDATED = "déjà en base, mise à jour"
    DUPLICATE_URL = "déjà en base (même URL)"
    DUPLICATE_NAME = "nom déjà pris par une autre webcam"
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


def to_webcam_update(item: ScrapedItem) -> dict:
    """Corps de `PATCH /api/v1/webcams/{id}` (`WebcamUpdate`) : ce que le scraper mesure.

    Une valeur non mesurée cette fois-ci (None) n'est pas envoyée, pour ne pas effacer
    une mesure précédente ; seul un direct efface explicitement sa fréquence.
    """
    measured = {
        "refreshMinutes": item.refresh_minutes,
        "mediaType": item.media_type,
        "activityStatus": item.activity_status,
    }
    update = {key: value for key, value in measured.items() if value is not None}
    if item.media_type == "LIVE":
        update["refreshMinutes"] = None
    return update


class ApiWebcamStore:
    """Soumet les webcams au backend FastAPI, qui valide et enregistre.

    Le backend crée chaque webcam en `COMMUNAUTAIRE` / `EVALUATION` et refuse les
    doublons (409) en indiquant la webcam existante. Si c'est la même caméra (même
    URL), le scraper met à jour ce qu'il mesure (fréquence, nature, activité) avec
    PATCH ; le reste de la webcam (nom, position, statut d'intégration) n'est
    jamais modifié.
    """

    def __init__(self, api_url: str, session: requests.Session | None = None) -> None:
        self.endpoint = api_url.rstrip("/") + WEBCAMS_PATH
        self.session = session or requests.Session()

    def submit(self, item: ScrapedItem) -> SubmitOutcome:
        resp = self.session.post(self.endpoint, json=to_webcam_create(item), timeout=15)
        if resp.status_code == 409:
            return self._update_existing(item, resp.json().get("detail", {}))
        resp.raise_for_status()
        return SubmitOutcome.CREATED

    def _update_existing(self, item: ScrapedItem, conflict: dict) -> SubmitOutcome:
        existing_id = conflict.get("id")
        same_camera = conflict.get("field") == "url" or conflict.get("url") == item.url
        if not same_camera:
            # Même nom, autre URL : c'est une autre webcam, on n'y touche pas.
            return SubmitOutcome.DUPLICATE_NAME
        update = to_webcam_update(item)
        if not existing_id or not update:
            return SubmitOutcome.DUPLICATE_URL
        resp = self.session.patch(f"{self.endpoint}/{existing_id}", json=update, timeout=15)
        resp.raise_for_status()
        return SubmitOutcome.UPDATED


class DryRunStore:
    """N'envoie rien : pour tester le scraping sans backend."""

    def submit(self, item: ScrapedItem) -> SubmitOutcome:
        return SubmitOutcome.SKIPPED
