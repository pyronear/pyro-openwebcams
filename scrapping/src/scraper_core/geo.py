from typing import Optional

import requests

GEO_API_COMMUNES_URL = "https://geo.api.gouv.fr/communes"

DEPARTEMENT_CODE = "73"
# Rectangle englobant la Savoie (calculé depuis les contours officiels des communes,
# arrondi vers l'extérieur). Sert de premier tri, sans appel réseau, avant de demander
# le département exact à geo.api.gouv.fr.
SAVOIE_BBOX = (45.0, 46.0, 5.6, 7.2)  # (lat_min, lat_max, lon_min, lon_max)


def in_bbox(lat: float, lon: float, bbox: tuple[float, float, float, float]) -> bool:
    """Indique si `(lat, lon)` se trouve dans le rectangle `(lat_min, lat_max, lon_min, lon_max)`."""
    lat_min, lat_max, lon_min, lon_max = bbox
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def commune_at(session: requests.Session, lat: float, lon: float) -> Optional[dict]:
    """Commune française contenant le point, via l'API officielle geo.api.gouv.fr."""
    resp = session.get(
        GEO_API_COMMUNES_URL,
        params={"lat": lat, "lon": lon, "fields": "nom,codeDepartement"},
        timeout=20,
    )
    resp.raise_for_status()
    communes = resp.json()
    return communes[0] if communes else None


def accepts_savoie(
    session: requests.Session, lat: float, lon: float
) -> tuple[bool, Optional[str]]:
    """Vérifie qu'un point `(lat, lon)` est en Savoie (73) et retourne `(accepte, motif)`."""
    if not in_bbox(lat, lon, SAVOIE_BBOX):
        return False, None
    commune = commune_at(session, lat, lon)
    if commune is None or commune["codeDepartement"] != DEPARTEMENT_CODE:
        return False, None
    return True, f"{commune['nom']} ({DEPARTEMENT_CODE})"
