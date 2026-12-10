import json
import sqlite3
from pathlib import Path
from typing import Iterable

from scraper_core.models import ScrapedItem


class SqliteItemStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                url TEXT NOT NULL,
                external_id TEXT,
                lat REAL,
                lon REAL,
                category TEXT,
                name TEXT,
                title TEXT,
                description TEXT,
                embed_url TEXT,
                http_status INTEGER,
                is_reachable INTEGER NOT NULL DEFAULT 0,
                match_reason TEXT,
                extra_json TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_name, url)
            )
            """
        )
        self.conn.commit()

    def upsert(self, item: ScrapedItem) -> None:
        self.conn.execute(
            """
            INSERT INTO items (
                source_name, url, external_id, lat, lon, category, name,
                title, description, embed_url, http_status, is_reachable,
                match_reason, extra_json, scraped_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(source_name, url) DO UPDATE SET
                external_id = COALESCE(excluded.external_id, items.external_id),
                lat = COALESCE(excluded.lat, items.lat),
                lon = COALESCE(excluded.lon, items.lon),
                category = COALESCE(excluded.category, items.category),
                name = COALESCE(excluded.name, items.name),
                title = COALESCE(excluded.title, items.title),
                description = COALESCE(excluded.description, items.description),
                embed_url = COALESCE(excluded.embed_url, items.embed_url),
                http_status = excluded.http_status,
                is_reachable = excluded.is_reachable,
                match_reason = excluded.match_reason,
                extra_json = COALESCE(excluded.extra_json, items.extra_json),
                scraped_at = CURRENT_TIMESTAMP
            """,
            (
                item.source_name,
                item.url,
                item.external_id,
                item.lat,
                item.lon,
                item.category,
                item.name,
                item.title,
                item.description,
                item.embed_url,
                item.http_status,
                int(item.is_reachable),
                item.match_reason,
                json.dumps(item.extra, ensure_ascii=False) if item.extra else None,
            ),
        )
        self.conn.commit()

    def export_json(self, items: Iterable[ScrapedItem], output_path: str | Path) -> None:
        payload = [item.__dict__ for item in items]
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def close(self) -> None:
        self.conn.close()