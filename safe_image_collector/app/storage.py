from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from app.models import ImageRecord, Settings, Source


class Storage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS source (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    source_type TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1
                )
                """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS image_record (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    page_url TEXT NOT NULL,
                    image_url TEXT NOT NULL UNIQUE,
                    page_title TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    mime_type TEXT,
                    width INTEGER,
                    height INTEGER,
                    hash TEXT,
                    local_path TEXT,
                    notes TEXT NOT NULL DEFAULT ''
                )
                """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY CHECK(id = 1),
                    request_interval_seconds REAL NOT NULL,
                    max_pages_per_run INTEGER NOT NULL,
                    max_images_per_run INTEGER NOT NULL,
                    allowed_download_domains TEXT NOT NULL,
                    user_agent TEXT NOT NULL
                )
                """)
            existing = conn.execute("SELECT id FROM settings WHERE id = 1").fetchone()
            if not existing:
                defaults = Settings()
                conn.execute(
                    """
                    INSERT INTO settings (
                        id, request_interval_seconds, max_pages_per_run,
                        max_images_per_run, allowed_download_domains, user_agent
                    ) VALUES (1, ?, ?, ?, ?, ?)
                    """,
                    (
                        defaults.request_interval_seconds,
                        defaults.max_pages_per_run,
                        defaults.max_images_per_run,
                        json.dumps(defaults.allowed_download_domains, ensure_ascii=False),
                        defaults.user_agent,
                    ),
                )

    def list_sources(self) -> list[Source]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM source ORDER BY id DESC").fetchall()
        return [
            Source(
                id=row["id"],
                name=row["name"],
                url=row["url"],
                source_type=row["source_type"],
                enabled=bool(row["enabled"]),
            )
            for row in rows
        ]

    def add_source(self, source: Source) -> None:
        with self._connect() as conn:
            conn.execute(
                (
                    "INSERT OR IGNORE INTO source "
                    "(name, url, source_type, enabled) VALUES (?, ?, ?, ?)"
                ),
                (source.name, source.url, source.source_type, int(source.enabled)),
            )

    def list_images(self) -> list[ImageRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM image_record ORDER BY datetime(fetched_at) DESC"
            ).fetchall()
        return [
            ImageRecord(
                id=row["id"],
                page_url=row["page_url"],
                image_url=row["image_url"],
                page_title=row["page_title"],
                domain=row["domain"],
                fetched_at=datetime.fromisoformat(row["fetched_at"]),
                mime_type=row["mime_type"],
                width=row["width"],
                height=row["height"],
                hash=row["hash"],
                local_path=row["local_path"],
                notes=row["notes"],
            )
            for row in rows
        ]

    def has_image_url(self, image_url: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM image_record WHERE image_url = ?", (image_url,)
            ).fetchone()
        return row is not None

    def has_image_hash(self, hash_value: str) -> bool:
        if not hash_value:
            return False
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM image_record WHERE hash = ?", (hash_value,)
            ).fetchone()
        return row is not None

    def save_image_record(self, record: ImageRecord) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO image_record (
                    page_url, image_url, page_title, domain, fetched_at, mime_type,
                    width, height, hash, local_path, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.page_url,
                    record.image_url,
                    record.page_title,
                    record.domain,
                    record.fetched_at.isoformat(),
                    record.mime_type,
                    record.width,
                    record.height,
                    record.hash,
                    record.local_path,
                    record.notes,
                ),
            )

    def get_settings(self) -> Settings:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
        return Settings(
            request_interval_seconds=row["request_interval_seconds"],
            max_pages_per_run=row["max_pages_per_run"],
            max_images_per_run=row["max_images_per_run"],
            allowed_download_domains=json.loads(row["allowed_download_domains"]),
            user_agent=row["user_agent"],
        )

    def save_settings(self, settings: Settings) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE settings SET
                    request_interval_seconds = ?,
                    max_pages_per_run = ?,
                    max_images_per_run = ?,
                    allowed_download_domains = ?,
                    user_agent = ?
                WHERE id = 1
                """,
                (
                    settings.request_interval_seconds,
                    settings.max_pages_per_run,
                    settings.max_images_per_run,
                    json.dumps(settings.allowed_download_domains, ensure_ascii=False),
                    settings.user_agent,
                ),
            )
