import json
import logging
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Optional, Protocol

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from scraper_core.api_store import SubmitOutcome
from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource

logger = logging.getLogger(__name__)

# User-Agent honnête : les sites visités savent qui les interroge et comment nous joindre.
USER_AGENT = "pyro-openwebcams-scraper/0.1 (+https://github.com/pyronear/pyro-openwebcams)"


class WebcamStore(Protocol):
    def submit(self, item: ScrapedItem) -> SubmitOutcome: ...


def build_session() -> requests.Session:
    """Session HTTP partagée : User-Agent du projet et nouvelles tentatives sur erreurs transitoires."""
    session = requests.Session()
    session.headers.update(
        {"User-Agent": USER_AGENT, "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"}
    )
    retry = Retry(
        total=3,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def export_json(items: Iterable[ScrapedItem], output_path: str | Path) -> None:
    """Exporte les éléments collectés au format JSON."""
    payload = [asdict(item) for item in items]
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


class ScraperEngine:
    def __init__(
        self,
        source: BaseWebSource,
        store: WebcamStore,
        delay_seconds: float = 1.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.source = source
        self.store = store
        self.delay_seconds = delay_seconds
        self.session = session or build_session()

    def run(self, export_json_path: Optional[str | Path] = None) -> list[ScrapedItem]:
        logger.info("[%s] Découverte des candidats...", self.source.name)
        candidates = self.source.discover_candidates(self.session)
        logger.info("[%s] %d candidats trouvés.", self.source.name, len(candidates))

        collected: list[ScrapedItem] = []
        outcomes: Counter[str] = Counter()
        # Une même caméra peut être publiée sous plusieurs URLs (vue photo/vidéo,
        # version traduite...) : même nom et mêmes coordonnées = même caméra.
        seen: dict[tuple[str, float, float], str] = {}

        for cand in candidates:
            accepted, reason = self.source.accepts(self.session, cand)
            if not accepted:
                continue

            item = self.source.build_item(self.session, cand, reason)
            key = (item.name, item.latitude, item.longitude)
            if key in seen:
                label, detail = "ignorée, doublon", f"même caméra que {seen[key]}"
            else:
                seen[key] = item.url
                collected.append(item)
                label, detail = self._submit(item)
            outcomes[label] += 1
            logger.info("  %s -> %s%s", item.url, label, f" ({detail})" if detail else "")

            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)

        logger.info(
            "[%s] %d webcams retenues : %s",
            self.source.name,
            len(collected),
            ", ".join(f"{n} {label}" for label, n in outcomes.items()) or "aucune",
        )

        if export_json_path:
            export_json(collected, export_json_path)
            logger.info("[%s] Export JSON : %s", self.source.name, export_json_path)

        return collected

    def _submit(self, item: ScrapedItem) -> tuple[str, str]:
        """Envoie une webcam au store et retourne (résultat, détail) pour les logs."""
        if not item.is_reachable:
            # Une page qui ne répond pas n'est pas une webcam à proposer.
            return "ignorée, page inaccessible", item.error or f"HTTP {item.http_status}"
        try:
            return self.store.submit(item).value, ""
        except requests.HTTPError as exc:
            response = exc.response
            detail = response.text[:200] if response is not None else str(exc)
            return "refusée par l'API", detail
