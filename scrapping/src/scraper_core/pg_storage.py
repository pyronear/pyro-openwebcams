import json
import os
import uuid
from pathlib import Path
from typing import Iterable, Optional

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# Remonte jusqu'à la racine du projet parent (ex. .../Projet/.env)
# Ajuste le nombre de `.parent` selon l'emplacement exact de `pg_storage.py` :
# .../projet/scrapping/src/scraper_core/pg_storage.py -> 4 niveaux pour atteindre .../projet
PROJECT_ROOT = Path(__file__).resolve().parents[4]
ROOT_ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ROOT_ENV_PATH, override=False)

from scraper_core.models import ScrapedItem

load_dotenv()

WEBCAM_TABLE = '"Webcam"'
STATUS_TABLE = '"IntegrationStatus"'


def get_pg_connection() -> psycopg.Connection:
    """Ouvre une connexion PostgreSQL à partir de DATABASE_URL."""
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL manquant dans l'environnement (.env)")
    return psycopg.connect(dsn, row_factory=dict_row)


class PostgresWebcamStore:
    """Couche de persistance PostgreSQL alignée sur `"Webcam"` et `"IntegrationStatus"`."""

    def __init__(self, conn: Optional[psycopg.Connection] = None) -> None:
        self._owns_conn = conn is None
        self.conn = conn if conn is not None else get_pg_connection()
        self._enum_labels: Optional[list[str]] = None

    def _get_camera_type_enum_labels(self, cur: psycopg.Cursor) -> list[str]:
        """Récupère les valeurs autorisées par l'enum PostgreSQL de `Webcam.cameraType`."""
        if self._enum_labels is None:
            try:
                cur.execute(
                    """
                    SELECT e.enumlabel
                    FROM pg_enum e
                    JOIN pg_attribute a ON a.atttypid = e.enumtypid
                    JOIN pg_class c ON a.attrelid = c.oid
                    JOIN pg_namespace n ON c.relnamespace = n.oid
                    WHERE n.nspname = 'public'
                      AND c.relname = 'Webcam'
                      AND a.attname = 'cameraType'
                    ORDER BY e.enumsortorder;
                    """
                )
                self._enum_labels = [row["enumlabel"] for row in cur.fetchall()]
            except psycopg.Error:
                self.conn.rollback()
                self._enum_labels = []
        return self._enum_labels

    def _resolve_camera_type(self, cur: psycopg.Cursor, desired: str) -> str:
        """Adapte `camera_type` à la casse exacte attendue par l'enum PostgreSQL si disponible."""
        labels = self._get_camera_type_enum_labels(cur)
        if not labels:
            return desired

        for lbl in labels:
            if lbl.lower() == desired.lower():
                return lbl

        return labels[0]

    def _resolve_integration_status_id(self, cur: psycopg.Cursor, code: str) -> str:
        """Résout un `id` (`text`) valide dans `"IntegrationStatus"`, ou en crée un par défaut."""
        cur.execute(
            f"SELECT id FROM {STATUS_TABLE} WHERE lower(code) = lower(%s) LIMIT 1;",
            (code,),
        )
        row = cur.fetchone()
        if row:
            return str(row["id"])

        cur.execute(f"SELECT id FROM {STATUS_TABLE} LIMIT 1;")
        fallback = cur.fetchone()
        if fallback:
            return str(fallback["id"])

        new_id = str(uuid.uuid4())
        safe_code = code or "pending"
        cur.execute(
            f"""
            INSERT INTO {STATUS_TABLE} (id, code, "labelKey")
            VALUES (%s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            RETURNING id;
            """,
            (new_id, safe_code, f"integration_status.{safe_code}"),
        )
        inserted = cur.fetchone()
        if inserted:
            return str(inserted["id"])

        cur.execute(f"SELECT id FROM {STATUS_TABLE} LIMIT 1;")
        after = cur.fetchone()
        if after:
            return str(after["id"])

        raise RuntimeError('Impossible de résoudre ou créer un statut dans "IntegrationStatus".')

    def _find_existing_webcam_id(
        self, cur: psycopg.Cursor, url: Optional[str], name: str, lat: float, lon: float
    ) -> Optional[str]:
        """Cherche une ligne existante par `url`, puis par `name`, puis par `(name, lat, lon)`."""
        if url:
            cur.execute(
                f"SELECT id FROM {WEBCAM_TABLE} WHERE url = %s LIMIT 1;",
                (url,),
            )
            row = cur.fetchone()
            if row:
                return str(row["id"])

        cur.execute(
            f"SELECT id FROM {WEBCAM_TABLE} WHERE name = %s LIMIT 1;",
            (name,),
        )
        row = cur.fetchone()
        if row:
            return str(row["id"])

        cur.execute(
            f"""
            SELECT id FROM {WEBCAM_TABLE}
            WHERE name = %s
              AND latitude = %s
              AND longitude = %s
            LIMIT 1;
            """,
            (name, lat, lon),
        )
        row = cur.fetchone()
        if row:
            return str(row["id"])

        return None

    def upsert(self, item: ScrapedItem) -> str:
        """Alias d'interface vers `upsert_item`."""
        return self.upsert_item(item)

    def upsert_item(self, item: ScrapedItem) -> str:
        """Insère ou met à jour une webcam dans `"Webcam"` et retourne son `id` (`text`)."""
        clean_name = (item.name or item.title or item.url).strip()[:255]
        angle = float(item.angle_of_view) if item.angle_of_view and item.angle_of_view > 0 else 90.0

        comment_parts = [p for p in (item.comments, item.description) if p]
        comments = " | ".join(dict.fromkeys(comment_parts)) if comment_parts else None

        with self.conn.cursor() as cur:
            status_id = self._resolve_integration_status_id(cur, item.integration_status_code)
            camera_type = self._resolve_camera_type(cur, item.camera_type)

            existing_id = self._find_existing_webcam_id(
                cur, item.url, clean_name, float(item.latitude), float(item.longitude)
            )

            if existing_id is not None:
                cur.execute(
                    f"""
                    UPDATE {WEBCAM_TABLE}
                    SET
                        name = %s,
                        url = COALESCE(%s, url),
                        "cameraType" = %s,
                        "angleOfView" = %s,
                        elevation = COALESCE(%s, elevation),
                        latitude = %s,
                        longitude = %s,
                        "refreshSeconds" = COALESCE(%s, "refreshSeconds"),
                        comments = COALESCE(%s, comments),
                        "integrationStatusId" = COALESCE("integrationStatusId", %s)
                    WHERE id = %s
                    RETURNING id;
                    """,
                    (
                        clean_name,
                        item.url,
                        camera_type,
                        angle,
                        item.elevation,
                        float(item.latitude),
                        float(item.longitude),
                        item.refresh_seconds,
                        comments,
                        status_id,
                        existing_id,
                    ),
                )
                updated = cur.fetchone()
                self.conn.commit()
                return str(updated["id"])

            new_webcam_id = str(uuid.uuid4())
            cur.execute(
                f"""
                INSERT INTO {WEBCAM_TABLE} (
                    id,
                    name,
                    url,
                    "cameraType",
                    "angleOfView",
                    elevation,
                    latitude,
                    longitude,
                    "refreshSeconds",
                    comments,
                    "integrationStatusId"
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    new_webcam_id,
                    clean_name,
                    item.url,
                    camera_type,
                    angle,
                    item.elevation,
                    float(item.latitude),
                    float(item.longitude),
                    item.refresh_seconds,
                    comments,
                    status_id,
                ),
            )
            inserted = cur.fetchone()

        self.conn.commit()
        return str(inserted["id"])

    def get_latest_snapshot_meta(self, webcam_id: str) -> Optional[dict]:
        """Récupère les métadonnées du dernier snapshot enregistré pour une webcam."""
        sql = """
        SELECT sha256, etag, last_modified, image_path, captured_at
        FROM snapshots
        WHERE webcam_id = %s
        ORDER BY captured_at DESC, id DESC
        LIMIT 1;
        """
        with self.conn.cursor() as cur:
            cur.execute(sql, (webcam_id,))
            return cur.fetchone()

    def insert_snapshot(
        self,
        webcam_id: str,
        image_path: str,
        sha256: str,
        file_size_bytes: int,
        etag: Optional[str] = None,
        last_modified: Optional[str] = None,
    ) -> int:
        """Insère un nouvel enregistrement de capture dans la table `snapshots`."""
        sql = """
        INSERT INTO snapshots (
            webcam_id, image_path, sha256, file_size_bytes, etag, last_modified
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id;
        """
        with self.conn.cursor() as cur:
            cur.execute(
                sql,
                (webcam_id, image_path, sha256, file_size_bytes, etag, last_modified),
            )
            row = cur.fetchone()
        self.conn.commit()
        return int(row["id"])

    def export_json(self, items: Iterable[ScrapedItem], output_path: str | Path) -> None:
        """Exporte les éléments collectés au format JSON."""
        payload = [item.__dict__ for item in items]
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def close(self) -> None:
        """Ferme la connexion PostgreSQL si elle a été ouverte par ce store."""
        if self._owns_conn and not self.conn.closed:
            self.conn.close()