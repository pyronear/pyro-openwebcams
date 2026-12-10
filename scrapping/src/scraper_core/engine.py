import time
from typing import Optional
import requests

from scraper_core.models import ScrapedItem
from scraper_core.storage import SqliteItemStore
from sources.base import BaseWebSource

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


class ScraperEngine:
    def __init__(
        self,
        source: BaseWebSource,
        store: SqliteItemStore,
        delay_seconds: float = 1.0,
        headers: Optional[dict[str, str]] = None,
    ) -> None:
        self.source = source
        self.store = store
        self.delay_seconds = delay_seconds
        self.session = requests.Session()
        self.session.headers.update(headers or DEFAULT_HEADERS)

    def run(self, export_json_path: Optional[str] = None) -> list[ScrapedItem]:
        print(f"[{self.source.name}] Découverte des candidats...")
        candidates = self.source.discover_candidates(self.session)
        print(f"[{self.source.name}] {len(candidates)} candidats trouvés.")

        collected: list[ScrapedItem] = []

        for cand in candidates:
            accepted, reason = self.source.accepts(cand)
            if not accepted:
                continue

            item = self.source.build_item(self.session, cand, reason)
            self.store.upsert(item)
            collected.append(item)
            print(f"  [+] {item.url} ({reason or 'ok'}) -> HTTP {item.http_status}")

            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)

        print(f"[{self.source.name}] {len(collected)} éléments enregistrés en base.")

        if export_json_path:
            self.store.export_json(collected, export_json_path)
            print(f"[{self.source.name}] Export JSON : {export_json_path}")

        return collected