import json
import logging
import re
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Callable, Optional
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from scraper_core.geo import (
    DEPARTEMENT_CODE,
    GEO_API_COMMUNES_URL,
    SAVOIE_BBOX,
    accepts_savoie,
    commune_at,
    in_bbox,
)
from scraper_core.media_timing import (
    MediaType,
    activity_status,
    measure_intervals,
    refresh_minutes_from,
)
from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource

logger = logging.getLogger(__name__)

MAP_URL = "https://www.skaping.com/camera/map"
BASE_URL = "https://www.skaping.com"

# Sur la carte Skaping, le contenu du popup `windows[N]` est déclaré AVANT `markers[N]`.
# On lit donc marqueurs et popups séparément, puis on les associe par leur indice N.
MARKER_RE = re.compile(
    r"markers\[(\d+)\]\s*=\s*L\.marker\(\s*\[\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\]"
)
POPUP_RE = re.compile(
    r'windows\[(\d+)\]\s*=\s*L\.popup\(.*?\)\s*\.setContent\(\s*("(?:[^"\\]|\\.)*")\s*\)',
    re.DOTALL,
)

# Les images Skaping sont rangées par date et heure de Paris :
# `.../AAAA/MM/JJ/large/HH-MM.jpg` (photos) ou `.../AAAA/MM/JJ/HH-MM.jpg` (vidéos).
SNAPSHOT_RE = re.compile(
    r"^(?P<base>.+)/(?P<date>\d{4}/\d{2}/\d{2})/(?P<size>[^/]+/)?(?P<time>\d{2}-\d{2})\.jpg$"
)
PARIS = ZoneInfo("Europe/Paris")
# La configuration du lecteur, dans la page caméra, liste ce que publie la webcam.
MEDIA_TYPES_RE = re.compile(r'"mediaTypes":\[([^\]]*)\]')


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


def parse_media_type(html: str) -> Optional[MediaType]:
    """Nature de la webcam d'après le champ `mediaTypes` du lecteur Skaping.

    `image` : photos, `video` : courtes vidéos, `frame` : direct (flux continu).
    """
    match = MEDIA_TYPES_RE.search(html)
    if match is None:
        return None
    types = set(json.loads(f"[{match.group(1)}]"))
    if "image" in types:
        return MediaType.IMAGE
    if "video" in types:
        return MediaType.VIDEO
    if "frame" in types:
        return MediaType.LIVE
    return None


def parse_snapshot_url(url: str) -> Optional[tuple[str, str, datetime]]:
    """Découpe l'URL d'une image Skaping en `(base, taille, date de prise de vue)`."""
    match = SNAPSHOT_RE.match(url)
    if match is None:
        return None
    taken_at = datetime.strptime(
        f"{match['date']} {match['time']}", "%Y/%m/%d %H-%M"
    ).replace(tzinfo=PARIS)
    return match["base"], match["size"] or "", taken_at


def snapshot_url_at(base: str, size: str, taken_at: datetime) -> str:
    """URL de l'image qu'aurait publiée la webcam à la minute `taken_at`."""
    return f"{base}/{taken_at:%Y/%m/%d}/{size}{taken_at:%H-%M}.jpg"


class SkapingSavoieSource(BaseWebSource):
    """Adaptateur Skaping ciblant les webcams situées en Savoie (73)."""

    name = "skaping"

    def __init__(
        self,
        html_fallback_file: Optional[str] = None,
        probe_delay_seconds: float = 0.1,
        now: Callable[[], datetime] = lambda: datetime.now(PARIS),
    ) -> None:
        self.html_fallback_file = html_fallback_file
        # Pause entre deux requêtes HEAD sur les images, pour ménager le serveur.
        self.probe_delay_seconds = probe_delay_seconds
        self.now = now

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
        return accepts_savoie(session, candidate["lat"], candidate["lon"])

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
        timing: dict = {}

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
                timing = self._media_timing(session, resp.text, snapshot_url)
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
            **timing,
        )

    def _media_timing(
        self, session: requests.Session, html: str, snapshot_url: Optional[str]
    ) -> dict:
        """Nature, activité et fréquence de la webcam, en champs de `ScrapedItem`."""
        media_type = parse_media_type(html)
        timing: dict = {"media_type": media_type}
        if media_type is None or snapshot_url is None:
            return timing

        try:
            if media_type == MediaType.LIVE:
                # Un direct n'a pas de fréquence ; sa vignette indique s'il tourne encore.
                self._set_activity(timing, self._last_modified(session, snapshot_url))
                return timing

            parsed = parse_snapshot_url(snapshot_url)
            if parsed is None:
                logger.warning("    [!] image au format inconnu : %s", snapshot_url)
                return timing
            base, size, last_media_at = parsed
            self._set_activity(timing, last_media_at)

            def exists(taken_at: datetime) -> bool:
                return self._image_exists(session, snapshot_url_at(base, size, taken_at))

            intervals = measure_intervals(exists, last_media_at)
            timing["refresh_intervals"] = intervals
            timing["refresh_minutes"] = refresh_minutes_from(intervals)
        except requests.RequestException as exc:
            logger.warning("    [!] fréquence non mesurée (%s: %s)", type(exc).__name__, exc)
        return timing

    def _set_activity(self, timing: dict, last_media_at: Optional[datetime]) -> None:
        if last_media_at is not None:
            timing["last_media_at"] = last_media_at.isoformat()
            timing["activity_status"] = activity_status(last_media_at, self.now())

    def _image_exists(self, session: requests.Session, url: str) -> bool:
        """Une image absente renvoie 403 ou 404 sur le stockage de Skaping."""
        if self.probe_delay_seconds > 0:
            time.sleep(self.probe_delay_seconds)
        resp = session.head(url, timeout=15, allow_redirects=True)
        if resp.status_code == 200:
            return True
        if resp.status_code in (403, 404):
            return False
        resp.raise_for_status()  # erreur serveur : ne pas la confondre avec une absence
        return False

    def _last_modified(self, session: requests.Session, url: str) -> Optional[datetime]:
        """Date de dernière modification d'une ressource (en-tête `Last-Modified`)."""
        resp = session.head(url, timeout=15, allow_redirects=True)
        header = resp.headers.get("Last-Modified") if resp.ok else None
        if not header:
            return None
        return parsedate_to_datetime(header).astimezone(PARIS)


def _meta(soup: BeautifulSoup, **attrs: str) -> Optional[str]:
    """Contenu d'une balise `<meta>` (ex. `property="og:title"`), ou None."""
    tag = soup.find("meta", attrs=attrs)
    content = tag.get("content") if tag else None
    return content.strip() if content and content.strip() else None
