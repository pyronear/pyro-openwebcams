from abc import ABC, abstractmethod
from typing import Optional

import requests

from scraper_core.models import ScrapedItem


class BaseWebSource(ABC):
    name: str = "base_source"

    @abstractmethod
    def discover_candidates(self, session: requests.Session) -> list[dict]:
        """Récupère la liste brute des éléments/URLs candidates depuis le site."""

    @abstractmethod
    def accepts(
        self, session: requests.Session, candidate: dict
    ) -> tuple[bool, Optional[str]]:
        """Filtre selon les critères métier/géographiques. Retourne (accepte, motif)."""

    @abstractmethod
    def build_item(
        self, session: requests.Session, candidate: dict, reason: Optional[str]
    ) -> ScrapedItem:
        """Enrichit le candidat et retourne un ScrapedItem."""
