import re
import unicodedata
from typing import Iterable, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from scraper_core.engine import DEFAULT_HEADERS
from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource

MAP_URL = "https://www.skaping.com/camera/map"
BASE_URL = "https://www.skaping.com"

# Contour polygonal approximatif du département de la Savoie (73), au format (lat, lon).
SAVOIE_POLYGON: list[tuple[float, float]] = [
    (45.92, 5.92),  # Nord-Ouest (nord Aix-les-Bains / Albens)
    (45.88, 5.83),  # Yenne / Chanaz / nord lac du Bourget
    (45.77, 5.75),  # Bourget-du-Lac / Novalaise
    (45.60, 5.62),  # Avant-Pays savoyard / Saint-Genix / Entre-Deux-Guiers
    (45.45, 5.75),  # Chartreuse / Entremont-le-Vieux
    (45.28, 5.95),  # Belledonne nord / La Rochette
    (45.14, 6.13),  # Entrée Maurienne / Aiguebelle / Grandes Rousses
    (45.11, 6.32),  # Arvan-Villards / Saint-Sorlin-d'Arves
    (45.13, 6.53),  # Valloire / Valmeinier (sud Maurienne)
    (45.20, 6.72),  # Modane / Aussois / Bramans
    (45.38, 6.95),  # Haute-Maurienne (Bessans / Bonneval-sur-Arc)
    (45.48, 7.05),  # Val-d'Isère / Tignes (est)
    (45.65, 6.92),  # Sainte-Foy-Tarentaise / Bourg-Saint-Maurice
    (45.78, 6.68),  # Beaufortain (Beaufort / Hauteluce)
    (45.85, 6.45),  # Val d'Arly / Crest-Voland / Ugine
    (45.91, 6.12),  # Nord Bauges / sud lac d'Annecy
]

SAVOIE_COMMUNES_ET_STATIONS = {
    "aix-les-bains",
    "aiguebelle",
    "aigueblanche",
    "albiez",
    "albiez-montrond",
    "aussois",
    "avrieux",
    "beaufort",
    "bellentre",
    "bessans",
    "bonneval-sur-arc",
    "bourg-saint-maurice",
    "brides-les-bains",
    "chambery",
    "champ-laurent",
    "champagny-en-vanoise",
    "courchevel",
    "entre-deux-guiers",
    "feissons-sur-salins",
    "fourneaux",
    "fontcouverte-la-toussuire",
    "grand-nombard",
    "jarrier",
    "la chambotte",
    "la feclaz",
    "la lechere",
    "la motte-servolex",
    "la plagne",
    "la rosiere",
    "la toussuire",
    "lanslebourg-mont-cenis",
    "lanslevillard",
    "les allues",
    "les arcs",
    "les avanchers-valmorel",
    "les belleville",
    "les cherelles",
    "les menuires",
    "macot-la-plagne",
    "meribel",
    "modane",
    "montaimont",
    "montgilbert",
    "montsapey",
    "montvalezan",
    "motte-servolex",
    "moute",
    "novalaise",
    "orelle",
    "peisey-nancroix",
    "plagne-belcote",
    "pontamafrey-montpascal",
    "pralognan-la-vanoise",
    "saint-alban-leysse",
    "saint-francois-longchamp",
    "saint-jean-de-maurienne",
    "saint-julien-mont-denis",
    "saint-martin-de-belleville",
    "saint-michel-de-maurienne",
    "sainte-foy-tarentaise",
    "savoie",
    "seez",
    "sollieres-sardieres",
    "tignes",
    "val cenis",
    "val d'isere",
    "val-d'isere",
    "val thorens",
    "val-thorens",
    "valmorel",
    "valloire",
    "valmeinier",
    "villarembert",
    "villargondran",
    "yennes",
}


def normalize_text(value: str) -> str:
    """Normalise une chaîne (minuscules, sans accents, espaces compacts) pour la comparaison."""
    decomposed = unicodedata.normalize("NFD", value.lower())
    without_accents = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    cleaned = "".join(
        ch if ch.isalnum() or ch in {"-", " ", "'"} else " " for ch in without_accents
    )
    return " ".join(cleaned.split())


NORMALIZED_SAVOIE_PLACES = {
    normalize_text(item) for item in SAVOIE_COMMUNES_ET_STATIONS
}


def is_valid_lat_lon(lat: Optional[float], lon: Optional[float]) -> bool:
    """Vérifie que les coordonnées sont des flottants finis dans les bornes géographiques."""
    if lat is None or lon is None:
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0


def is_in_savoie_polygon(
    lat: Optional[float],
    lon: Optional[float],
    polygon: list[tuple[float, float]] = SAVOIE_POLYGON,
) -> bool:
    """Détermine si un point (lat, lon) se situe dans le polygone par lancer de rayon (ray-casting)."""
    if not is_valid_lat_lon(lat, lon) or len(polygon) < 3:
        return False

    inside = False
    n = len(polygon)
    j = n - 1

    for i in range(n):
        lat_i, lon_i = polygon[i]
        lat_j, lon_j = polygon[j]

        intersects = ((lon_i > lon) != (lon_j > lon)) and (
            lat < (lat_j - lat_i) * (lon - lon_i) / ((lon_j - lon_i) or 1e-12) + lat_i
        )
        if intersects:
            inside = not inside
        j = i

    return inside


def matches_savoie_label(*labels: Optional[str]) -> bool:
    """Retourne True si au moins un libellé normalisé contient un toponyme savoyard connu."""
    combined = " ".join(normalize_text(lbl) for lbl in labels if lbl)
    if not combined:
        return False
    return any(place in combined for place in NORMALIZED_SAVOIE_PLACES if place)


def is_savoie_webcam(
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    labels: Iterable[Optional[str]] = (),
) -> tuple[bool, str]:
    """Évalue l'appartenance d'une webcam à la Savoie et retourne (accepté, motif)."""
    label_list = list(labels)
    has_coords = is_valid_lat_lon(lat, lon)
    in_poly = is_in_savoie_polygon(lat, lon) if has_coords else False
    in_labels = matches_savoie_label(*label_list)

    reasons: list[str] = []
    if in_poly:
        reasons.append("poly")
    if in_labels:
        reasons.append("label")

    # Exige des coordonnées valides pour respecter `WebcamCreate` (latitude/longitude obligatoires).
    if not has_coords:
        return False, ""

    matched = in_poly or in_labels
    return matched, "+".join(reasons)


def normalize_url(raw_url: str) -> str:
    """Nettoie les délimiteurs parasites et normalise une URL relative ou protocole-relative en HTTPS."""
    url = raw_url.strip('"\'`\\ \t\r\n')
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("http://"):
        url = "https://" + url[len("http://") :]
    elif url.startswith("/"):
        url = urljoin(BASE_URL, url)
    return url.rstrip("/\\")


def parse_slugs(url: str) -> tuple[Optional[str], Optional[str]]:
    """Extrait `(zone, cam_slug)` depuis une URL de page caméra Skaping."""
    path = url.replace("https://www.skaping.com/", "").replace(
        "http://www.skaping.com/", ""
    )
    parts = [p for p in path.split("/") if p]
    zone = parts[0] if len(parts) >= 1 else None
    cam = "/".join(parts[1:]) if len(parts) >= 2 else None
    return zone, cam


def _infer_camera_type(url: str, title: Optional[str]) -> str:
    """Déduit le type de caméra (`video` ou `still`) à partir de l'URL et du titre."""
    haystack = f"{url} {title or ''}".lower()
    if any(token in haystack for token in ("/video", "video", "/live", "stream")):
        return "video"
    return "still"


def _infer_angle_of_view(title: Optional[str], description: Optional[str]) -> float:
    """Déduit l'angle de vue en degrés (360° si mentionné, sinon 90° par défaut)."""
    text = f"{title or ''} {description or ''}".lower()
    if "360" in text:
        return 360.0
    return 90.0


def _build_display_name(
    title: Optional[str], zone: Optional[str], cam_slug: Optional[str], fallback_url: str
) -> str:
    """Construit un nom non vide (1..255 caractères) compatible avec `WebcamCreate.name`."""
    if title and title.strip():
        return title.strip()[:255]
    parts = [p.replace("-", " ").title() for p in (zone, cam_slug) if p]
    if parts:
        return " - ".join(parts)[:255]
    return fallback_url[:255]


class SkapingSavoieSource(BaseWebSource):
    """Adaptateur Skaping ciblant les webcams situées en Savoie (73)."""

    name = "skaping"

    def __init__(self, html_fallback_file: Optional[str] = None) -> None:
        self.html_fallback_file = html_fallback_file

    def discover_candidates(self, session: requests.Session) -> list[dict]:
        """Extrait les marqueurs Leaflet et leurs URLs associées depuis la carte Skaping."""
        if self.html_fallback_file:
            with open(self.html_fallback_file, "r", encoding="utf-8", errors="ignore") as f:
                html = f.read()
        else:
            resp = session.get(MAP_URL, timeout=20)
            resp.raise_for_status()
            html = resp.text

        block_pattern = re.compile(
            r"markers\[(\d+)\]\s*=\s*L\.marker\(\s*\[\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\](.*?)(?=markers\[\d+\]\s*=|\Z)",
            re.DOTALL,
        )

        markers: list[dict] = []

        for match in block_pattern.finditer(html):
            marker_id = match.group(1)
            lat = float(match.group(2))
            lon = float(match.group(3))
            body = match.group(4)

            soup = BeautifulSoup(body, "html.parser")
            iframe = soup.find("iframe")
            embed_url = normalize_url(iframe["src"]) if iframe and iframe.get("src") else None

            link = soup.find("a", href=True)
            cam_url = normalize_url(link["href"]) if link else None

            if not cam_url:
                urls = re.findall(
                    r"(?:https?:)?//(?:www\.)?skaping\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_\-/]+",
                    body,
                )
                if urls:
                    cam_url = normalize_url(urls[0])
                elif embed_url:
                    cam_url = embed_url

            if cam_url and "/camera/map" not in cam_url:
                zone, cam_slug = parse_slugs(cam_url)
                markers.append(
                    {
                        "external_id": marker_id,
                        "lat": lat,
                        "lon": lon,
                        "url": cam_url,
                        "embed_url": embed_url,
                        "zone": zone,
                        "cam_slug": cam_slug,
                    }
                )

        dedup: dict[str, dict] = {}
        for m in markers:
            u = m["url"]
            if u not in dedup:
                dedup[u] = m
            elif not is_valid_lat_lon(dedup[u].get("lat"), dedup[u].get("lon")) and is_valid_lat_lon(
                m.get("lat"), m.get("lon")
            ):
                dedup[u]["lat"] = m["lat"]
                dedup[u]["lon"] = m["lon"]

        return list(dedup.values())

    def accepts(self, candidate: dict) -> tuple[bool, Optional[str]]:
        """Filtre les candidats selon la géographie et les libellés savoyards."""
        return is_savoie_webcam(
            lat=candidate.get("lat"),
            lon=candidate.get("lon"),
            labels=[
                candidate.get("url"),
                candidate.get("zone"),
                candidate.get("cam_slug"),
            ],
        )

    def build_item(
        self, session: requests.Session, candidate: dict, reason: Optional[str]
    ) -> ScrapedItem:
        """Récupère les métadonnées HTML de la page caméra et construit un `ScrapedItem`."""
        url = normalize_url(candidate["url"])
        embed_url = (
            normalize_url(candidate["embed_url"])
            if candidate.get("embed_url")
            else None
        )
        lat = float(candidate["lat"])
        lon = float(candidate["lon"])
        zone = candidate.get("zone")
        cam_slug = candidate.get("cam_slug")

        title: Optional[str] = None
        description: Optional[str] = None
        snapshot_url = embed_url or url
        http_status: Optional[int] = None
        is_reachable = False

        try:
            try:
                resp = session.get(url, headers=DEFAULT_HEADERS, timeout=25)
            except requests.ConnectionError:
                resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=25)

            http_status = resp.status_code
            if http_status < 400:
                is_reachable = True
                soup = BeautifulSoup(resp.text, "html.parser")

                if soup.title and soup.title.string:
                    title = soup.title.string.strip()

                og_title = soup.find("meta", property="og:title")
                if og_title and og_title.get("content"):
                    title = og_title["content"].strip()

                meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find(
                    "meta", property="og:description"
                )
                if meta_desc and meta_desc.get("content"):
                    description = meta_desc["content"].strip()

                og_image = soup.find("meta", property="og:image")
                if og_image and og_image.get("content"):
                    snapshot_url = normalize_url(og_image["content"])

        except requests.RequestException as exc:
            err_detail = f"{type(exc).__name__}: {exc}"
            description = f"Erreur requête: {err_detail}"
            print(f"    [!] {url} -> {err_detail}")

        display_name = _build_display_name(title, zone, cam_slug, url)
        camera_type = _infer_camera_type(url, title)
        angle_of_view = _infer_angle_of_view(title, description)

        return ScrapedItem(
            source_name=self.name,
            url=url,
            name=display_name,
            latitude=lat,
            longitude=lon,
            external_id=candidate.get("external_id"),
            category=zone,
            title=title,
            description=description,
            embed_url=embed_url,
            snapshot_url=snapshot_url,
            camera_type=camera_type,
            angle_of_view=angle_of_view,
            elevation=None,
            refresh_seconds=None,
            comments=description,
            integration_status_code="active" if is_reachable else "pending",
            http_status=http_status,
            is_reachable=is_reachable,
            is_active=is_reachable,
            match_reason=reason,
            extra={"page_url": url},
        )