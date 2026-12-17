"""SQLite persistence for campus cricket grounds and captain field observations."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.config import Settings
from app.models import CaptainNote, CaptainNoteCreate, GroundCreate, GroundRecord


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SEED_GROUNDS = [
    GroundRecord(
        ground_id="GRD-NORTH",
        name="North Campus Oval",
        city="New Delhi",
        latitude=28.689,
        longitude=77.211,
        station_name="DU North Gate CAAQMS",
        station_distance_km=0.4,
        staleness_minutes=12,
        created_at="2026-12-17T08:00:00Z",
    ),
    GroundRecord(
        ground_id="GRD-EAST",
        name="Yamuna Sports Turf",
        city="East Delhi",
        latitude=28.661,
        longitude=77.310,
        station_name="Anand Vihar Border Monitor",
        station_distance_km=4.8,
        staleness_minutes=85,
        created_at="2026-12-17T08:00:00Z",
    ),
    GroundRecord(
        ground_id="GRD-RIVER",
        name="Riverside Outer Ground",
        city="Noida",
        latitude=28.535,
        longitude=77.391,
        station_name="Regional Highway Sensor",
        station_distance_km=11.4,
        staleness_minutes=290,
        created_at="2026-12-17T08:00:00Z",
    ),
]


class SQLiteGroundStore:
    """Persistent SQLite database for grounds and captain notes."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS grounds (
                    ground_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    city TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    station_name TEXT NOT NULL,
                    station_distance_km REAL NOT NULL,
                    staleness_minutes INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS captain_notes (
                    note_id TEXT PRIMARY KEY,
                    ground_id TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM grounds").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO grounds (
                        ground_id, name, city, latitude, longitude,
                        station_name, station_distance_km, staleness_minutes, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            g.ground_id, g.name, g.city, g.latitude, g.longitude,
                            g.station_name, g.station_distance_km,
                            g.staleness_minutes, g.created_at,
                        )
                        for g in SEED_GROUNDS
                    ],
                )

    def list_grounds(self) -> list[GroundRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM grounds ORDER BY station_distance_km ASC"
            ).fetchall()
        return [GroundRecord(**dict(r)) for r in rows]

    def create_ground(self, payload: GroundCreate) -> GroundRecord:
        ground = GroundRecord(
            ground_id=f"GRD-{uuid4().hex[:6].upper()}",
            created_at=_utc_now_iso(),
            **payload.model_dump(),
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO grounds (
                    ground_id, name, city, latitude, longitude,
                    station_name, station_distance_km, staleness_minutes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ground.ground_id, ground.name, ground.city,
                    ground.latitude, ground.longitude, ground.station_name,
                    ground.station_distance_km, ground.staleness_minutes,
                    ground.created_at,
                ),
            )
        return ground

    def list_notes(self) -> list[CaptainNote]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM captain_notes ORDER BY created_at DESC LIMIT 20"
            ).fetchall()
        return [CaptainNote(**dict(r)) for r in rows]

    def create_note(self, payload: CaptainNoteCreate) -> CaptainNote:
        note = CaptainNote(
            note_id=f"NOTE-{uuid4().hex[:6].upper()}",
            ground_id=payload.ground_id,
            note=payload.note.strip(),
            created_at=_utc_now_iso(),
        )
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO captain_notes (note_id, ground_id, note, created_at) VALUES (?, ?, ?, ?)",
                (note.note_id, note.ground_id, note.note, note.created_at),
            )
        return note


def get_ground_store(settings: Settings) -> SQLiteGroundStore:
    return SQLiteGroundStore(settings.resolved_db_path)
