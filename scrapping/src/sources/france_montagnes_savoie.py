import logging
import re
import unicodedata
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from scraper_core.geo import accepts_savoie
from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource

logger = logging.getLogger(__name__)

BASE_URL = "https://www.france-montagnes.com"
LISTING_URL = f"{BASE_URL}/les-stations-en-savoie-fr/"
MAX_LISTING_PAGES = 50

ELEVATION_RE = re.compile(
    r"(?:alt\.?\s*(\d{3,4})\s*m?\b|\b(\d{3,4})\s*m\b)",
    re.IGNORECASE,
)


def _strip_accents(text: str) -> str:
    """Supprime les accents pour comparer des noms de stations de manière tolérante."""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _normalize_for_match(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", _strip_accents(text).lower()).strip()


def format_station_name(raw_name: str) -> str:
    """Met en forme un nom de station souvent écrit en majuscules sur France Montagnes."""
    cleaned = " ".join(raw_name.split())
    if not cleaned:
        return ""
    if cleaned.isupper():
        cleaned = cleaned.title()
        cleaned = re.sub(
            r"(?<=\s)([DdLl])'(?=[A-Za-zÀ-ÿ])",
            lambda m: f"{m.group(1).lower()}'",
            cleaned,
        )
    return cleaned


def clean_webcam_url(raw_url: str, base_url: str = BASE_URL) -> Optional[str]:
    """Nettoie et normalise une URL de webcam extraite d'une fiche station."""
    url = raw_url.strip()
    if not url or url.startswith(("#", "javascript:", "mailto:", "tel:")):
        return None
    # Certaines fiches HTML contiennent un guillemet encodé parasite en fin d'attribut href.
    while url.endswith(("%22", '"')):
        url = url[:-3] if url.endswith("%22") else url[:-1]
    url = url.strip()
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("/"):
        url = urljoin(base_url, url)

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    if "france-montagnes.com/webcams-des-stations-de-ski" in url:
        return None
    return url


def canonical_url_key(url: str) -> str:
    """Clé canonique d'URL pour éviter de soumettre plusieurs fois la même webcam."""
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}{query}"


def parse_elevation(label: Optional[str]) -> Optional[int]:
    """Extrait l'altitude en mètres depuis un libellé de webcam (ex. `1650m`, `Alt. 1450 m`)."""
    if not label:
        return None
    match = ELEVATION_RE.search(label)
    if not match:
        return None
    value = int(match.group(1) or match.group(2))
    # Plage plausible pour les stations alpines françaises (évite années ou nombres parasites).
    if 300 <= value <= 4810:
        return value
    return None


def parse_listing_station_urls(html: str, base_url: str = BASE_URL) -> list[str]:
    """Extrait les URLs uniques des fiches stations (`/sit/...`) d'une page de liste."""
    soup = BeautifulSoup(html, "html.parser")
    urls: list[str] = []
    seen: set[str] = set()
    for tag in soup.find_all("a", href=True):
        href = urljoin(base_url, tag["href"].strip())
        path = urlparse(href).path
        if "/sit/" not in path:
            continue
        normalized = href.rstrip("/") + "/"
        if normalized not in seen:
            seen.add(normalized)
            urls.append(normalized)
    return urls


def _extract_station_external_id(station_url: str) -> Optional[str]:
    parts = [p for p in urlparse(station_url).path.split("/") if p]
    return parts[-1] if parts else None


def _extract_coords(soup: BeautifulSoup) -> Optional[tuple[float, float]]:
    node = soup.find(attrs={"data-lat": True, "data-lng": True})
    if node is None:
        return None
    try:
        lat = float(str(node["data-lat"]).strip())
        lon = float(str(node["data-lng"]).strip())
    except (TypeError, ValueError):
        return None
    return lat, lon


def _clean_label(raw_label: str) -> str:
    text = " ".join(raw_label.split()).strip(" .")
    # Ferme une parenthèse ouvrante restée orpheline sur le site (ex. `TS Mollaret (2000m`).
    if text.count("(") > text.count(")"):
        text += ")"
    return text


def parse_station_page(html: str, station_url: str) -> list[dict]:
    """Extrait les candidats webcams et les coordonnées depuis une fiche station."""
    soup = BeautifulSoup(html, "html.parser")
    coords = _extract_coords(soup)
    if coords is None:
        logger.warning("    [!] Coordonnées absentes sur %s", station_url)
        return []
    lat, lon = coords

    h1 = soup.find("h1")
    raw_station_name = h1.get_text(" ", strip=True) if h1 else ""
    station_name = format_station_name(raw_station_name) or (
        _extract_station_external_id(station_url) or station_url
    )
    external_id = _extract_station_external_id(station_url)

    section = soup.find(id="section-webcams")
    if section is None:
        return []

    raw_links: list[tuple[str, str]] = []
    for link in section.find_all("a", href=True):
        cam_url = clean_webcam_url(link["href"], base_url=station_url)
        if not cam_url:
            continue
        label = _clean_label(link.get_text(" ", strip=True))
        raw_links.append((label, cam_url))

    if not raw_links:
        return []

    # Si une station liste ses webcams individuelles ET un lien générique « Toutes les webcams »,
    # on ne garde que les liens individuels.
    specific_links = [
        (label, url) for label, url in raw_links if "toutes les webcams" not in label.lower()
    ]
    selected_links = specific_links or raw_links

    candidates: dict[str, dict] = {}
    for label, cam_url in selected_links:
        key = canonical_url_key(cam_url)
        if key in candidates:
            continue
        candidates[key] = {
            "url": cam_url,
            "label": label,
            "station_name": station_name,
            "station_url": station_url,
            "external_id": external_id,
            "lat": lat,
            "lon": lon,
            "elevation": parse_elevation(label),
        }
    return list(candidates.values())


def _build_display_name(
    station_name: str,
    label: Optional[str],
    page_title: Optional[str],
    fallback_url: str,
) -> str:
    """Construit un nom unique et descriptif (1..255 caractères) pour `WebcamCreate.name`."""
    if label:
        if station_name and _normalize_for_match(station_name) not in _normalize_for_match(label):
            return f"{station_name} - {label}"[:255]
        return label[:255]
    if page_title and page_title.strip():
        title = page_title.strip()
        if station_name and _normalize_for_match(station_name) not in _normalize_for_match(title):
            return f"{station_name} - {title}"[:255]
        return title[:255]
    if station_name:
        return station_name[:255]
    return fallback_url[:255]


def _infer_angle_of_view(
    url: str, label: Optional[str], title: Optional[str], description: Optional[str]
) -> float:
    """Déduit l'angle de vue (360° pour Roundshot / Neos360 ou mention explicite, sinon 90°)."""
    lowered_url = url.lower()
    if "roundshot.com" in lowered_url or "neos360" in lowered_url:
        return 360.0
    text = f"{label or ''} {title or ''} {description or ''}".lower()
    return 360.0 if "360" in text else 90.0


def _meta(soup: BeautifulSoup, **attrs: str) -> Optional[str]:
    """Contenu d'une balise `<meta>` (ex. `property="og:title"`), ou None."""
    tag = soup.find("meta", attrs=attrs)
    content = tag.get("content") if tag else None
    return content.strip() if content and content.strip() else None


def _is_html_response(resp: requests.Response) -> bool:
    content_type = resp.headers.get("Content-Type", "")
    if not content_type:
        return True
    lowered = content_type.lower()
    return "html" in lowered or "xhtml" in lowered


class FranceMontagnesSavoieSource(BaseWebSource):
    """Adaptateur France Montagnes ciblant les webcams des stations de Savoie (73)."""

    name = "france_montagnes"

    def __init__(
        self,
        html_fallback_file: Optional[str] = None,
        listing_url: str = LISTING_URL,
    ) -> None:
        self.html_fallback_file = html_fallback_file
        self.listing_url = listing_url.rstrip("/") + "/"
        self._geo_cache: dict[tuple[float, float], tuple[bool, Optional[str]]] = {}

    def _discover_station_urls(self, session: requests.Session) -> list[str]:
        """Parcourt la pagination de la liste des stations en Savoie."""
        station_urls: list[str] = []
        seen: set[str] = set()

        for page in range(1, MAX_LISTING_PAGES + 1):
            page_url = self.listing_url if page == 1 else f"{self.listing_url}page/{page}/"
            resp = session.get(page_url, timeout=20)
            if resp.status_code == 404:
                break
            resp.raise_for_status()

            found = parse_listing_station_urls(resp.text, base_url=self.listing_url)
            new_urls = [u for u in found if u not in seen]
            if not new_urls:
                break
            seen.update(new_urls)
            station_urls.extend(new_urls)

        return station_urls

    def discover_candidates(self, session: requests.Session) -> list[dict]:
        """Collecte toutes les webcams listées sur les fiches stations de Savoie."""
        all_candidates: dict[str, dict] = {}

        if self.html_fallback_file:
            with open(self.html_fallback_file, "r", encoding="utf-8", errors="ignore") as f:
                html = f.read()
            if 'id="section-webcams"' in html or "id='section-webcams'" in html:
                for cand in parse_station_page(html, self.listing_url):
                    all_candidates.setdefault(canonical_url_key(cand["url"]), cand)
                return list(all_candidates.values())
            station_urls = parse_listing_station_urls(html, base_url=self.listing_url)
        else:
            station_urls = self._discover_station_urls(session)

        for station_url in station_urls:
            try:
                resp = session.get(station_url, timeout=20)
                if not resp.ok:
                    logger.warning("    [!] %s -> HTTP %s", station_url, resp.status_code)
                    continue
            except requests.RequestException as exc:
                logger.warning("    [!] %s -> %s: %s", station_url, type(exc).__name__, exc)
                continue

            for cand in parse_station_page(resp.text, station_url):
                all_candidates.setdefault(canonical_url_key(cand["url"]), cand)

        return list(all_candidates.values())

    def accepts(
        self, session: requests.Session, candidate: dict
    ) -> tuple[bool, Optional[str]]:
        """Vérifie que les coordonnées de la station appartiennent à la Savoie (73)."""
        coords = (candidate["lat"], candidate["lon"])
        if coords not in self._geo_cache:
            self._geo_cache[coords] = accepts_savoie(session, *coords)
        return self._geo_cache[coords]

    def build_item(
        self, session: requests.Session, candidate: dict, reason: Optional[str]
    ) -> ScrapedItem:
        """Vérifie l'accessibilité de la webcam, lit ses métadonnées et construit `ScrapedItem`."""
        url = candidate["url"]
        station_name = candidate.get("station_name", "")
        label = candidate.get("label")

        title: Optional[str] = None
        description: Optional[str] = None
        snapshot_url: Optional[str] = None
        http_status: Optional[int] = None
        error: Optional[str] = None

        try:
            resp = session.get(url, timeout=25)
            http_status = resp.status_code
            if resp.ok:
                content_type = resp.headers.get("Content-Type", "").lower()
                if content_type.startswith("image/"):
                    snapshot_url = url
                elif _is_html_response(resp):
                    soup = BeautifulSoup(resp.text, "html.parser")
                    title = _meta(soup, property="og:title") or (
                        soup.title.string.strip() if soup.title and soup.title.string else None
                    )
                    description = _meta(soup, name="description") or _meta(
                        soup, property="og:description"
                    )
                    og_image = _meta(soup, property="og:image")
                    if og_image:
                        base_for_rel = getattr(resp, "url", None) or url
                        snapshot_url = clean_webcam_url(og_image, base_url=base_for_rel)
        except requests.RequestException as exc:
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("    [!] %s -> %s", url, error)

        return ScrapedItem(
            source_name=self.name,
            url=url,
            name=_build_display_name(station_name, label, title, url),
            latitude=candidate["lat"],
            longitude=candidate["lon"],
            angle_of_view=_infer_angle_of_view(url, label, title, description),
            elevation=candidate.get("elevation"),
            external_id=candidate.get("external_id"),
            category=station_name or None,
            title=title or label,
            description=description,
            snapshot_url=snapshot_url,
            http_status=http_status,
            is_reachable=http_status is not None and http_status < 400,
            error=error,
            match_reason=reason,
        )
