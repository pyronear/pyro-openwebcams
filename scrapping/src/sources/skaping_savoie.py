import json
import logging
import re
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource

logger = logging.getLogger(__name__)

MAP_URL = "https://www.skaping.com/camera/map"
BASE_URL = "https://www.skaping.com"
GEO_API_COMMUNES_URL = "https://geo.api.gouv.fr/communes"

DEPARTEMENT_CODE = "73"
# Rectangle englobant la Savoie (calculé depuis les contours officiels des communes,
# arrondi vers l'extérieur). Sert de premier tri, sans appel réseau, avant de demander
# le département exact à geo.api.gouv.fr.
SAVOIE_BBOX = (45.0, 46.0, 5.6, 7.2)  # (lat_min, lat_max, lon_min, lon_max)

# Sur la carte Skaping, le contenu du popup `windows[N]` est déclaré AVANT `markers[N]`.
# On lit donc marqueurs et popups séparément, puis on les associe par leur indice N.
MARKER_RE = re.compile(
    r"markers\[(\d+)\]\s*=\s*L\.marker\(\s*\[\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\]"
)
POPUP_RE = re.compile(
    r'windows\[(\d+)\]\s*=\s*L\.popup\(.*?\)\s*\.setContent\(\s*("(?:[^"\\]|\\.)*")\s*\)',
    re.DOTALL,
)


def decode_js_string(literal: str) -> str:
    """Décode une chaîne JavaScript entre guillemets doubles (`"..."`)."""
    return json.loads(literal.replace("\\'", "'"))


def normalize_url(raw_url: str) -> str:
    """Normalise une URL relative ou protocole-relative en HTTPS, sans `/` final."""
    url = raw_url.strip()
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("http://"):
        url = "https://" + url[len("http://") :]
    elif url.startswith("/"):
        url = urljoin(BASE_URL, url)
    return url.rstrip("/")


def parse_slugs(url: str) -> tuple[Optional[str], Optional[str]]:
    """Extrait `(zone, cam_slug)` depuis une URL de page caméra Skaping."""
    parts = [p for p in urlparse(url).path.split("/") if p]
    zone = parts[0] if parts else None
    cam = "/".join(parts[1:]) or None
    return zone, cam


def parse_map(html: str) -> list[dict]:
    """Associe chaque marqueur Leaflet (coordonnées) à l'URL de son popup."""
    popups = {idx: decode_js_string(literal) for idx, literal in POPUP_RE.findall(html)}

    candidates: dict[str, dict] = {}
    for idx, lat, lon in MARKER_RE.findall(html):
        content = popups.get(idx)
        if content is None:
            continue

        soup = BeautifulSoup(content, "html.parser")
        iframe = soup.find("iframe", src=True)
        link = soup.find("a", href=True)
        embed_url = normalize_url(iframe["src"]) if iframe else None
        cam_url = normalize_url(link["href"]) if link else embed_url
        if not cam_url or "/camera/map" in cam_url:
            continue

        # `/zone/cam/video` est la vue vidéo de la caméra `/zone/cam` (mêmes coordonnées) :
        # on ne garde qu'un candidat par caméra, de préférence la page principale.
        key = cam_url.removesuffix("/video")
        existing = candidates.get(key)
        if existing is not None and not existing["url"].endswith("/video"):
            continue

        zone, cam_slug = parse_slugs(cam_url)
        candidates[key] = {
            "external_id": idx,
            "lat": float(lat),
            "lon": float(lon),
            "url": cam_url,
            "embed_url": embed_url,
            "zone": zone,
            "cam_slug": cam_slug,
        }
    return list(candidates.values())


def in_bbox(lat: float, lon: float, bbox: tuple[float, float, float, float]) -> bool:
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


def _infer_angle_of_view(title: Optional[str], description: Optional[str]) -> float:
    """Déduit l'angle de vue en degrés (360° si mentionné, sinon 90° par défaut)."""
    text = f"{title or ''} {description or ''}".lower()
    return 360.0 if "360" in text else 90.0


def _build_display_name(
    title: Optional[str], zone: Optional[str], cam_slug: Optional[str], fallback_url: str
) -> str:
    """Construit un nom non vide (1..255 caractères) compatible avec `WebcamCreate.name`."""
    if title and title.strip():
        return title.strip()[:255]
    parts = [p.replace("-", " ").replace("/", " ").title() for p in (zone, cam_slug) if p]
    if parts:
        return " - ".join(parts)[:255]
    return fallback_url[:255]


class SkapingSavoieSource(BaseWebSource):
    """Adaptateur Skaping ciblant les webcams situées en Savoie (73)."""

    name = "skaping"

    def __init__(self, html_fallback_file: Optional[str] = None) -> None:
        self.html_fallback_file = html_fallback_file

    def discover_candidates(self, session: requests.Session) -> list[dict]:
        """Extrait les marqueurs et leurs URLs depuis la carte Skaping."""
        if self.html_fallback_file:
            with open(self.html_fallback_file, "r", encoding="utf-8", errors="ignore") as f:
                html = f.read()
        else:
            resp = session.get(MAP_URL, timeout=20)
            resp.raise_for_status()
            html = resp.text
        return parse_map(html)

    def accepts(
        self, session: requests.Session, candidate: dict
    ) -> tuple[bool, Optional[str]]:
        """Garde les candidats dont les coordonnées tombent dans une commune de Savoie."""
        lat, lon = candidate["lat"], candidate["lon"]
        if not in_bbox(lat, lon, SAVOIE_BBOX):
            return False, None
        commune = commune_at(session, lat, lon)
        if commune is None or commune["codeDepartement"] != DEPARTEMENT_CODE:
            return False, None
        return True, f"{commune['nom']} ({DEPARTEMENT_CODE})"

    def build_item(
        self, session: requests.Session, candidate: dict, reason: Optional[str]
    ) -> ScrapedItem:
        """Récupère les métadonnées HTML de la page caméra et construit un `ScrapedItem`."""
        url = candidate["url"]
        embed_url = candidate.get("embed_url")

        title: Optional[str] = None
        description: Optional[str] = None
        snapshot_url: Optional[str] = None
        http_status: Optional[int] = None
        error: Optional[str] = None

        try:
            resp = session.get(url, timeout=25)
            http_status = resp.status_code
            if resp.ok:
                soup = BeautifulSoup(resp.text, "html.parser")
                title = _meta(soup, property="og:title") or (
                    soup.title.string.strip() if soup.title and soup.title.string else None
                )
                description = _meta(soup, name="description") or _meta(
                    soup, property="og:description"
                )
                og_image = _meta(soup, property="og:image")
                snapshot_url = normalize_url(og_image) if og_image else None
        except requests.RequestException as exc:
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("    [!] %s -> %s", url, error)

        return ScrapedItem(
            source_name=self.name,
            url=url,
            name=_build_display_name(title, candidate.get("zone"), candidate.get("cam_slug"), url),
            latitude=candidate["lat"],
            longitude=candidate["lon"],
            angle_of_view=_infer_angle_of_view(title, description),
            external_id=candidate.get("external_id"),
            category=candidate.get("zone"),
            title=title,
            description=description,
            embed_url=embed_url,
            snapshot_url=snapshot_url,
            http_status=http_status,
            is_reachable=http_status is not None and http_status < 400,
            error=error,
            match_reason=reason,
        )


def _meta(soup: BeautifulSoup, **attrs: str) -> Optional[str]:
    """Contenu d'une balise `<meta>` (ex. `property="og:title"`), ou None."""
    tag = soup.find("meta", attrs=attrs)
    content = tag.get("content") if tag else None
    return content.strip() if content and content.strip() else None
