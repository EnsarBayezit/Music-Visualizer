"""Music Visualizer — SQLite Ortak Kütüphane ve Ayar Veritabanı.

PC masaüstü uygulaması ve Wi-Fi üzerinden bağlanan telefonlar aynı SQLite
veritabanını paylaşır; böylece beğenilen şarkılar, çalma listeleri ve tema
tercihleri tüm cihazlarda senkron kalır.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_SETTINGS: dict[str, Any] = {
    "themeIdx": 1,
    "animStyle": 0,
    "layoutMode": 0,
    "eqOn": True,
    "calmMode": False,
    "volume": 0.8,
}

LIKED_PLAYLIST_ID = "liked"
LIKED_PLAYLIST_NAME = "Beğenilen Şarkılar"


class LibraryDatabase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS playlists (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    position INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS playlist_tracks (
                    playlist_id TEXT NOT NULL,
                    track_key TEXT NOT NULL,
                    source TEXT NOT NULL,
                    track_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    duration INTEGER NOT NULL DEFAULT 0,
                    stream_url TEXT,
                    cover_url TEXT,
                    lrc_text TEXT,
                    position INTEGER NOT NULL DEFAULT 0,
                    added_at REAL NOT NULL,
                    PRIMARY KEY (playlist_id, track_key),
                    FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO playlists (id, name, position, created_at)
                VALUES (?, ?, 0, ?)
                """,
                (LIKED_PLAYLIST_ID, LIKED_PLAYLIST_NAME, time.time()),
            )
            for key, val in DEFAULT_SETTINGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (key, json.dumps(val)),
                )

    @staticmethod
    def _normalize_track(raw: dict[str, Any]) -> dict[str, Any] | None:
        source = str(raw.get("source") or "").strip()
        track_id = str(raw.get("id") or "").strip()
        if not source or not track_id:
            return None
        # Tarayıcı oturumuna özel blob:// yerel dosyaları DB'ye yazma
        if source == "local":
            return None

        stream_url = raw.get("streamUrl")
        cover_url = raw.get("coverUrl")
        if source == "youtube":
            stream_url = f"/api/stream/yt/{track_id}"
            if cover_url and not str(cover_url).startswith("/api/cover"):
                cover_url = f"/api/cover?url={cover_url}"

        return {
            "source": source,
            "id": track_id,
            "title": str(raw.get("title") or "Bilinmeyen"),
            "artist": str(raw.get("artist") or "Bilinmeyen"),
            "duration": int(raw.get("duration") or 0),
            "streamUrl": stream_url,
            "coverUrl": cover_url,
            "lrcText": raw.get("lrcText"),
        }

    def get_store(self) -> dict[str, Any]:
        with self._session() as conn:
            settings_rows = conn.execute("SELECT key, value FROM settings").fetchall()
            store: dict[str, Any] = dict(DEFAULT_SETTINGS)
            for row in settings_rows:
                try:
                    store[row["key"]] = json.loads(row["value"])
                except json.JSONDecodeError:
                    pass

            playlist_rows = conn.execute(
                "SELECT id, name FROM playlists ORDER BY position ASC, created_at ASC"
            ).fetchall()

            playlists: list[dict[str, Any]] = []
            for pl in playlist_rows:
                track_rows = conn.execute(
                    """
                    SELECT source, track_id, title, artist, duration, stream_url, cover_url, lrc_text
                    FROM playlist_tracks
                    WHERE playlist_id = ?
                    ORDER BY position ASC, added_at DESC
                    """,
                    (pl["id"],),
                ).fetchall()
                tracks = []
                for tr in track_rows:
                    item: dict[str, Any] = {
                        "source": tr["source"],
                        "id": tr["track_id"],
                        "title": tr["title"],
                        "artist": tr["artist"],
                        "duration": tr["duration"],
                        "streamUrl": tr["stream_url"],
                        "coverUrl": tr["cover_url"],
                    }
                    if tr["lrc_text"]:
                        item["lrcText"] = tr["lrc_text"]
                    tracks.append(item)
                playlists.append({"id": pl["id"], "name": pl["name"], "tracks": tracks})

            if not any(p["id"] == LIKED_PLAYLIST_ID for p in playlists):
                playlists.insert(0, {"id": LIKED_PLAYLIST_ID, "name": LIKED_PLAYLIST_NAME, "tracks": []})

            store["playlists"] = playlists
            return store

    def save_store(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        with self._session() as conn:
            for key in DEFAULT_SETTINGS:
                if key in payload:
                    conn.execute(
                        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                        (key, json.dumps(payload[key])),
                    )

            playlists = payload.get("playlists")
            if isinstance(playlists, list):
                incoming_ids: set[str] = set()
                has_liked = False
                for idx, pl in enumerate(playlists):
                    if not isinstance(pl, dict):
                        continue
                    pl_id = str(pl.get("id") or "").strip()
                    pl_name = str(pl.get("name") or "").strip()
                    if not pl_id or not pl_name:
                        continue
                    if pl_id == LIKED_PLAYLIST_ID:
                        has_liked = True
                    incoming_ids.add(pl_id)
                    conn.execute(
                        """
                        INSERT INTO playlists (id, name, position, created_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            name = excluded.name,
                            position = excluded.position
                        """,
                        (pl_id, pl_name, idx, now),
                    )
                    conn.execute("DELETE FROM playlist_tracks WHERE playlist_id = ?", (pl_id,))
                    tracks = pl.get("tracks") or []
                    seen_keys: set[str] = set()
                    for t_idx, raw_track in enumerate(tracks):
                        if not isinstance(raw_track, dict):
                            continue
                        tr = self._normalize_track(raw_track)
                        if not tr:
                            continue
                        track_key = f"{tr['source']}:{tr['id']}"
                        if track_key in seen_keys:
                            continue
                        seen_keys.add(track_key)
                        conn.execute(
                            """
                            INSERT INTO playlist_tracks (
                                playlist_id, track_key, source, track_id, title, artist,
                                duration, stream_url, cover_url, lrc_text, position, added_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                pl_id,
                                track_key,
                                tr["source"],
                                tr["id"],
                                tr["title"],
                                tr["artist"],
                                tr["duration"],
                                tr["streamUrl"],
                                tr["coverUrl"],
                                tr["lrcText"],
                                t_idx,
                                now,
                            ),
                        )

                if not has_liked:
                    incoming_ids.add(LIKED_PLAYLIST_ID)
                    conn.execute(
                        "INSERT OR IGNORE INTO playlists (id, name, position, created_at) VALUES (?, ?, 0, ?)",
                        (LIKED_PLAYLIST_ID, LIKED_PLAYLIST_NAME, now),
                    )

                existing_rows = conn.execute("SELECT id FROM playlists").fetchall()
                for row in existing_rows:
                    if row["id"] not in incoming_ids and row["id"] != LIKED_PLAYLIST_ID:
                        conn.execute("DELETE FROM playlists WHERE id = ?", (row["id"],))

        return self.get_store()
